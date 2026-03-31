"""
Backend API Server for QA Dataset Generator
Flask server that uses the qa_dataset_generator library
"""

import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

import json
import pandas as pd
from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import sys
import logging

# Add library path
lib_path = os.path.join(os.path.dirname(__file__), 'qa_dataset_generator')
if lib_path not in sys.path:
    sys.path.insert(0, lib_path)

from qa_dataset_generator import QADatasetPipeline
from qa_dataset_generator.sql_generator import SQLDatasetPipeline

app = Flask(__name__)
# Allow browser calls when the UI is served from another dev port (e.g. Live Server) hitting Flask :5000
CORS(app, resources={r"/api/*": {"origins": "*", "allow_headers": ["Content-Type"]}})


@app.before_request
def _log_incoming_api_request():
    if request.path.startswith("/api"):
        print(f"[api] {request.method} {request.path}", flush=True)

# Configuration
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'output'
ALLOWED_EXTENSIONS = {
    'pdf', 'docx', 'doc', 'txt', 'html', 'htm', 
    'xlsx', 'xls', 'pptx', 'ppt', 'rtf', 'xml'
}

ALLOWED_SQL_EXTENSIONS = {'sql', 'ddl'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'schemas'), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_FOLDER, 'sql_datasets'), exist_ok=True)


def _qa_data_preview(pairs, limit=12, max_q=420, max_a=520):
    """Trimmed QA rows for the Results page (keeps JSON responses small)."""
    out = []
    for p in (pairs or [])[:limit]:
        if not isinstance(p, dict):
            continue
        q = str(p.get("question") or p.get("instruction") or "")
        a = str(p.get("answer") or p.get("response") or "")
        out.append({
            "id": p.get("id"),
            "question": (q[:max_q] + "…") if len(q) > max_q else q,
            "answer": (a[:max_a] + "…") if len(a) > max_a else a,
        })
    return out


def _minimal_dashboard_from_pairs(result):
    """If full enrichment fails, still fill evaluation_metrics (+ stub coverage) for the UI."""
    qa_pairs = result.get("data") or []
    if not qa_pairs:
        return
    md = result.setdefault("metadata", {})
    scores = [
        p.get("quality_score")
        for p in qa_pairs
        if isinstance(p.get("quality_score"), (int, float))
    ]
    n = len(qa_pairs)
    if scores:
        md["evaluation_metrics"] = {
            "quality_score": {
                "min": round(min(scores), 3),
                "max": round(max(scores), 3),
                "avg": round(sum(scores) / len(scores), 3),
                "median": round(sorted(scores)[len(scores) // 2], 3),
                "distribution": {
                    "excellent": sum(1 for s in scores if s >= 0.8),
                    "good": sum(1 for s in scores if 0.6 <= s < 0.8),
                    "fair": sum(1 for s in scores if 0.4 <= s < 0.6),
                    "poor": sum(1 for s in scores if s < 0.4),
                },
            },
            "generation_methods": {"single_context": n},
            "cross_context_usage": {
                "total_questions": n,
                "single_context": n,
                "cross_context": 0,
                "aggregative": 0,
                "document_level_percentage": 0.0,
            },
        }
    if not md.get("coverage"):
        md["coverage"] = {
            "topics_identified": 0,
            "topics_covered": 0,
            "coverage_percentage": 0.0,
            "topic_distribution": {},
            "missing_topics": [],
            "total_questions": n,
            "avg_questions_per_topic": 0.0,
        }
    if not md.get("evaluation"):
        md["evaluation"] = {
            "coverage_status": "unknown",
            "coverage_percentage": md["coverage"].get("coverage_percentage", 0.0),
            "meets_threshold": False,
            "threshold": 80.0,
            "warnings": ["Full topic analysis was skipped (see server logs)."],
            "recommendations": [],
            "quality_score": 0.0,
        }
    if not md.get("categorization"):
        by_type = {}
        low = med = high = 0
        for p in qa_pairs:
            t = (p.get("type") or "factual").strip() or "factual"
            by_type[t] = by_type.get(t, 0) + 1
            q = str(p.get("question") or p.get("instruction") or "")
            wc = len(q.split())
            if wc < 8:
                low += 1
            elif wc < 15:
                med += 1
            else:
                high += 1
        md["categorization"] = {
            "by_type": by_type,
            "by_complexity": {"low": low, "medium": med, "high": high},
            "similarity_groups": 0,
        }


def _ensure_traditional_dashboard_metadata(pipeline, pdf_paths, result, target_total):
    """
    Traditional Groq path must expose coverage + evaluation_metrics for Results/Coverage/Metrics.
    Runs here as a safety net if the library build in use skipped pipeline enrichment
    (stale install) or enrichment failed mid-run.
    """
    if not result.get("data"):
        return
    md = result.get("metadata") or {}
    if md.get("coverage") and md.get("evaluation_metrics"):
        return
    enrich = getattr(pipeline, "_enrich_result_with_dashboard_metadata", None)
    if not callable(enrich):
        print("[!] Pipeline has no _enrich_result_with_dashboard_metadata; using minimal dashboard.", flush=True)
        _minimal_dashboard_from_pairs(result)
        return
    try:
        print("[*] Ensuring dashboard metadata (topic coverage + evaluation metrics)...", flush=True)
        contexts = pipeline.process_pdfs(pdf_paths)
        if not contexts:
            _minimal_dashboard_from_pairs(result)
            return
        enrich(pdf_paths, contexts, result, target_total)
    except Exception as exc:
        print(f"[!] Dashboard enrichment failed: {exc}", flush=True)
        import traceback
        traceback.print_exc()
        _minimal_dashboard_from_pairs(result)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size


def allowed_file(filename):
    """Check if file extension is allowed."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def collect_upload_document_paths(uploaded_files, upload_folder):
    """
    Only process files explicitly listed (web UI checkboxes / uploaded_files).
    Does not scan the whole uploads folder — avoids slow runs on old files.
    """
    paths = []
    if not uploaded_files:
        return paths
    seen = set()
    for filename in uploaded_files:
        if not filename:
            continue
        safe = secure_filename(str(filename))
        if not safe or not allowed_file(safe):
            continue
        path = os.path.join(upload_folder, safe)
        if os.path.isfile(path) and path not in seen:
            seen.add(path)
            paths.append(path)
    return paths


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "ok", "message": "QA Dataset Generator API is running"})


@app.route('/api/upload', methods=['POST'])
def upload_files():
    """Upload document files (PDF, DOCX, TXT, etc.)"""
    if 'files' not in request.files:
        return jsonify({"error": "No files provided"}), 400
    
    files = request.files.getlist('files')
    uploaded_files = []
    
    for file in files:
        if file.filename == '':
            continue
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            uploaded_files.append(filename)
    
    if not uploaded_files:
        return jsonify({"error": "No valid document files uploaded"}), 400
    
    return jsonify({
        "message": f"Successfully uploaded {len(uploaded_files)} files",
        "files": uploaded_files
    })


@app.route('/api/clear-uploads', methods=['POST'])
def clear_all_uploads():
    """Delete every file in the upload folder root (not subfolders like schemas/)."""
    try:
        data = request.json or {}
        if not data.get('confirm'):
            return jsonify({"error": 'Send JSON body {"confirm": true} to delete all uploads.'}), 400
        upload_folder = app.config['UPLOAD_FOLDER']
        removed = []
        errors = []
        if not os.path.isdir(upload_folder):
            return jsonify({"message": "Upload folder missing", "removed": [], "errors": []})
        for name in os.listdir(upload_folder):
            path = os.path.join(upload_folder, name)
            if not os.path.isfile(path):
                continue
            try:
                os.remove(path)
                removed.append(name)
            except OSError as e:
                errors.append({"file": name, "error": str(e)})
        return jsonify({
            "message": f"Removed {len(removed)} file(s) from uploads folder",
            "removed": removed,
            "errors": errors
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/delete', methods=['POST'])
def delete_file():
    """Delete an uploaded file"""
    try:
        data = request.json
        filename = data.get('filename')
        
        if not filename:
            return jsonify({"error": "Filename is required"}), 400
        
        # Security: ensure filename is safe
        filename = secure_filename(filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Check if file exists
        if not os.path.exists(filepath):
            return jsonify({"error": "File not found"}), 404
        
        # Delete the file
        os.remove(filepath)
        
        return jsonify({
            "message": f"Successfully deleted {filename}",
            "filename": filename
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/list', methods=['GET'])
def list_files():
    """List all uploaded files"""
    try:
        upload_folder = app.config['UPLOAD_FOLDER']
        files = []
        
        if os.path.exists(upload_folder):
            for filename in os.listdir(upload_folder):
                filepath = os.path.join(upload_folder, filename)
                if os.path.isfile(filepath):
                    file_size = os.path.getsize(filepath)
                    files.append({
                        "filename": filename,
                        "size": file_size,
                        "size_kb": round(file_size / 1024, 2)
                    })
        
        return jsonify({
            "files": files,
            "count": len(files)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/generate', methods=['POST'])
def generate_qa():
    """Generate QA pairs from uploaded documents"""
    try:
        # Force flush to ensure logs appear immediately
        sys.stdout.flush()
        sys.stderr.flush()
        
        print("\n" + "="*60)
        print("QA GENERATION REQUEST RECEIVED")
        print("="*60)
        sys.stdout.flush()
        
        data = request.json or {}

        provider, api_key = _resolve_llm_key(
            data.get("llm_provider") or data.get("provider") or "groq",
            data.get("api_key") or data.get("groq_api_key") or "",
        )
        if not api_key:
            hint = {
                "groq": "Set GROQ_API_KEY in the server .env file.",
                "openai": "Set OPENAI_API_KEY in the server .env file.",
                "gemini": "Set GEMINI_API_KEY or GOOGLE_API_KEY in the server .env file.",
            }.get(provider, "Set the matching API key in the server .env file.")
            return jsonify({"error": f"No API key for provider '{provider}'. {hint}"}), 400
        
        # Dynamic QA count is now enabled by default (no need for qa_pairs_per_context)
        target_total = data.get('target_total', None)
        output_format = data.get('output_format', 'json')  # json, csv, excel
        save_extracted_text = False  # Always False - user doesn't need this
        save_contexts = False  # Always False - user doesn't need this
        
        # Document-level approach configuration
        use_document_level = data.get('use_document_level', False)  # Document-level approach
        use_enhanced_embedding = data.get('use_enhanced_embedding', False)  # Enhanced embedding approach
        answer_style = data.get('answer_style', 'short')  # short, long, list, paragraph
        persona = data.get('persona', 'default')  # default, teacher, student, examiner, researcher
        genre = data.get('genre', 'general')  # academic, technical, general
        audience = data.get('audience', 'intermediate')  # beginner, intermediate, advanced, expert
        enable_cross_context = data.get('enable_cross_context', True)
        enable_aggregative = data.get('enable_aggregative', True)
        enable_single_context = data.get('enable_single_context', True)
        organize_questions = data.get('organize_questions', True)
        enable_entity_tracking = data.get('enable_entity_tracking', True)
        embedding_top_k = data.get('embedding_top_k', 3)
        embedding_similarity_threshold = data.get('embedding_similarity_threshold', 0.7)
        
        # Get list of files to process (from frontend)
        uploaded_files = data.get('uploaded_files', [])
        
        llm_model = (
            data.get("llm_model")
            or data.get("groq_model")
            or "llama-3.1-8b-instant"
        )
        pipeline = QADatasetPipeline(
            groq_api_key=api_key,
            groq_model=llm_model,
            llm_provider=provider,
        )
        
        # Output file paths - always save as JSON first, then convert if needed
        output_qa_file = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.json')
        contexts_file = None  # Not saving contexts
        output_text_dir = None  # Not saving extracted text

        pdf_paths = collect_upload_document_paths(
            uploaded_files or [],
            app.config['UPLOAD_FOLDER']
        )
        if not pdf_paths:
            return jsonify({
                "error": (
                    "No documents selected for processing. In the web UI, check one or more files "
                    "in the list, then click Generate. (The server no longer processes the entire uploads folder.)"
                )
            }), 400

        print(
            f"\n[*] Processing {len(pdf_paths)} document(s): "
            f"{[os.path.basename(p) for p in pdf_paths]}"
        )
        sys.stdout.flush()

        # Same pipelines whether files came from selection or whole-folder scan
        if use_enhanced_embedding and use_document_level:
            print("\n[*] Using COMBINED approach (Enhanced Embedding + Document-Level)...")
            sys.stdout.flush()
            result = pipeline.generate_qa_combined(
                pdf_paths=pdf_paths,
                target_total=target_total,
                output_qa_file=output_qa_file,
                answer_style=answer_style,
                persona=persona,
                genre=genre,
                audience=audience,
                enable_entity_tracking=enable_entity_tracking,
                enable_cross_context=enable_cross_context,
                enable_aggregative=enable_aggregative,
                enable_single_context=enable_single_context,
                organize_questions=organize_questions,
                embedding_top_k=embedding_top_k,
                embedding_similarity_threshold=embedding_similarity_threshold
            )
        elif use_enhanced_embedding:
            print("\n[*] Using enhanced embedding-based QA generation approach...")
            sys.stdout.flush()
            result = pipeline.generate_qa_enhanced_embedding(
                pdf_paths=pdf_paths,
                target_total=target_total,
                output_qa_file=output_qa_file,
                answer_style=answer_style,
                persona=persona,
                genre=genre,
                audience=audience,
                enable_entity_tracking=enable_entity_tracking,
                enable_image_questions=False,  # Not implemented yet
                organize_questions=organize_questions,
                embedding_top_k=embedding_top_k,
                embedding_similarity_threshold=embedding_similarity_threshold
            )
        elif use_document_level:
            print("\n[*] Using document-level QA generation approach...")
            sys.stdout.flush()
            result = pipeline.generate_qa_document_level(
                pdf_paths=pdf_paths,
                target_total=target_total,
                output_qa_file=output_qa_file,
                answer_style=answer_style,
                persona=persona,
                genre=genre,
                audience=audience,
                enable_cross_context=enable_cross_context,
                enable_aggregative=enable_aggregative,
                enable_single_context=enable_single_context,
                organize_questions=organize_questions
            )
        else:
            print("\n[*] Using traditional QA generation approach...")
            sys.stdout.flush()
            result = pipeline.generate_qa_from_pdfs(
                pdf_paths=pdf_paths,
                target_total=target_total,
                output_qa_file=output_qa_file,
                save_contexts=False,
                contexts_file=None,
                use_dynamic_qa_count=True
            )
            _ensure_traditional_dashboard_metadata(
                pipeline, pdf_paths, result, target_total
            )
        
        # Post-process: Reassign sequential IDs and preserve categorization fields
        final_output_file = output_qa_file
        if 'data' in result and result['data']:
            qa_pairs = result['data']
            
            # Preserve important fields including categorization fields
            cleaned_pairs = []
            for idx, pair in enumerate(qa_pairs, start=1):
                cleaned_pair = {
                    'id': idx,  # Sequential ID: 1, 2, 3, ...
                    'question': pair.get('instruction', pair.get('question', '')),
                    'answer': pair.get('response', pair.get('answer', '')),
                    'context': pair.get('input', pair.get('context', '')),
                    'source_pdf': pair.get('source_pdf', ''),
                    'quality_score': pair.get('quality_score', '')
                }
                # Preserve categorization fields if they exist
                if 'type' in pair:
                    cleaned_pair['type'] = pair['type']
                if 'complexity' in pair:
                    cleaned_pair['complexity'] = pair['complexity']
                if 'similarity_group' in pair:
                    cleaned_pair['similarity_group'] = pair['similarity_group']
                if 'generation_method' in pair:
                    cleaned_pair['generation_method'] = pair['generation_method']
                cleaned_pairs.append(cleaned_pair)
            
            result['data'] = cleaned_pairs
            result['metadata']['total_pairs'] = len(cleaned_pairs)
            
            print(f"\n[✓] Post-processing complete: {len(cleaned_pairs)} QA pairs ready")
            sys.stdout.flush()
            
            # Save cleaned data back to JSON
            with open(output_qa_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            print(f"[✓] Saved QA pairs to {output_qa_file}")
            sys.stdout.flush()
            
            # Convert to requested format if not JSON
            if output_format == 'csv':
                df = pd.DataFrame(cleaned_pairs)
                final_output_file = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.csv')
                df.to_csv(final_output_file, index=False, encoding='utf-8')
            elif output_format == 'excel':
                # Sanitize data BEFORE creating DataFrame to prevent Excel errors
                sanitized_pairs = []
                for pair in cleaned_pairs:
                    sanitized_pair = {}
                    for key, value in pair.items():
                        if key == 'id' or key == 'quality_score':
                            # Keep numeric values as-is
                            sanitized_pair[key] = value
                        else:
                            # Convert to string and sanitize
                            if value is None:
                                sanitized_pair[key] = ''
                            else:
                                # Convert to string
                                str_value = str(value)
                                # Replace problematic characters that Excel might interpret
                                # Remove or replace characters that cause issues
                                str_value = str_value.replace('\x00', '')  # Remove null bytes
                                # Truncate if too long (Excel limit is 32,767 characters)
                                if len(str_value) > 32700:
                                    str_value = str_value[:32700]
                                sanitized_pair[key] = str_value
                    sanitized_pairs.append(sanitized_pair)
                
                df = pd.DataFrame(sanitized_pairs)
                final_output_file = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.xlsx')
                
                # Write to Excel with error handling
                try:
                    with pd.ExcelWriter(final_output_file, engine='openpyxl') as writer:
                        df.to_excel(writer, index=False, sheet_name='QA Pairs')
                        # Set all text columns to text format to prevent auto-formatting
                        worksheet = writer.sheets['QA Pairs']
                        
                        # Set text format for all text columns (skip ID column which is column A)
                        for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                            for cell in row:
                                # Skip column A (ID column)
                                if cell.column > 1:  # Column A is 1, so skip it
                                    cell.number_format = '@'  # Text format
                                    # Ensure value is string
                                    if cell.value is not None:
                                        cell.value = str(cell.value)
                                    else:
                                        cell.value = ''
                except Exception as excel_error:
                    # If Excel write fails, fall back to CSV
                    print(f"[!] Excel export failed: {excel_error}")
                    print("[*] Falling back to CSV format...")
                    final_output_file = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.csv')
                    df.to_csv(final_output_file, index=False, encoding='utf-8')
                    output_format = 'csv'  # Update format for response
        
        print("\n" + "="*60)
        print(f"GENERATION COMPLETE: {result['metadata']['total_pairs']} QA pairs generated")
        print("="*60 + "\n")
        sys.stdout.flush()
        
        # Prepare response with full metadata including coverage
        _meta = result.get('metadata') or {}
        data_preview = _qa_data_preview(result.get("data"))
        response_data = {
            "message": "QA pairs generated successfully",
            "total_pairs": result['metadata']['total_pairs'],
            "output_file": final_output_file,
            "format": output_format,
            "metadata": _meta,
            "data_preview": data_preview,
            "dashboard": {
                "topic_coverage": bool(_meta.get('coverage')),
                "evaluation_metrics": bool(_meta.get('evaluation_metrics')),
            },
        }

        return jsonify(response_data)
    
    except Exception as e:
        print(f"\n[!] ERROR during generation: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        return jsonify({"error": str(e)}), 500


@app.route('/api/download/<file_type>', methods=['GET'])
def download_file(file_type):
    """Download generated files"""
    format_type = request.args.get('format', 'json')
    
    if file_type == 'qa':
        # Check for file in requested format first
        if format_type == 'csv':
            file_path = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.csv')
            if os.path.exists(file_path):
                return send_file(file_path, as_attachment=True, download_name='qa_pairs.csv')
        elif format_type == 'excel':
            file_path = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.xlsx')
            if os.path.exists(file_path):
                return send_file(file_path, as_attachment=True, download_name='qa_pairs.xlsx')
        else:  # json
            file_path = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.json')
            if os.path.exists(file_path):
                return send_file(file_path, as_attachment=True, download_name='qa_pairs.json')
        
        return jsonify({"error": "QA pairs file not found"}), 404
    
    elif file_type == 'sql':
        # Download SQL dataset files
        from urllib.parse import unquote
        filename = request.args.get('file')
        if not filename:
            return jsonify({"error": "Filename parameter is required"}), 400
        
        # URL decode filename
        filename = unquote(filename)
        
        # Security: ensure filename doesn't contain path traversal
        filename = secure_filename(filename)
        file_path = os.path.join(OUTPUT_FOLDER, 'sql_datasets', filename)
        
        # Additional security check: ensure file is within output directory
        file_path = os.path.abspath(file_path)
        output_dir = os.path.abspath(os.path.join(OUTPUT_FOLDER, 'sql_datasets'))
        if not file_path.startswith(output_dir):
            return jsonify({"error": "Invalid file path"}), 403
        
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True, download_name=filename)
        else:
            return jsonify({"error": f"File not found: {filename}"}), 404
    
    return jsonify({"error": "File not found"}), 404


@app.route('/api/status', methods=['GET'])
def get_status():
    """QA file on disk + count of QA-ready documents in uploads/ (for status UI)."""
    qa_file = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.json')
    has_output = os.path.exists(qa_file)

    if has_output:
        with open(qa_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            total_pairs = data.get('metadata', {}).get('total_pairs', 0)
    else:
        total_pairs = 0

    upload_folder = app.config['UPLOAD_FOLDER']
    qa_ready_count = 0
    if os.path.isdir(upload_folder):
        for name in os.listdir(upload_folder):
            path = os.path.join(upload_folder, name)
            if os.path.isfile(path) and allowed_file(name):
                qa_ready_count += 1

    return jsonify({
        "has_output": has_output,
        "total_pairs": total_pairs,
        "upload_qa_ready_count": qa_ready_count,
    })


@app.route('/api/qa-latest-results', methods=['GET'])
def get_qa_latest_results():
    """
    Same JSON shape as a successful POST /api/generate response, built from
    output/qa_pairs_generated.json. Lets Results / Coverage / Metrics work
    after a page refresh, a new tab, or direct navigation (sessionStorage alone
    is only kept for that one tab session).
    """
    qa_file = os.path.join(OUTPUT_FOLDER, 'qa_pairs_generated.json')
    if not os.path.exists(qa_file):
        return jsonify({
            "error": "No qa_pairs_generated.json found. Generate a dataset from the home page first."
        }), 404
    try:
        with open(qa_file, 'r', encoding='utf-8') as f:
            disk = json.load(f)
    except Exception as e:
        return jsonify({"error": f"Could not read QA output: {e}"}), 500

    meta = disk.get('metadata', {})
    total_pairs = meta.get('total_pairs', len(disk.get('data', [])))
    return jsonify({
        "message": "Loaded from server",
        "total_pairs": total_pairs,
        "output_file": qa_file,
        "format": "json",
        "metadata": meta,
        "data_preview": _qa_data_preview(disk.get("data")),
        "dashboard": {
            "topic_coverage": bool(meta.get('coverage')),
            "evaluation_metrics": bool(meta.get('evaluation_metrics')),
        },
    })


@app.route('/')
def index():
    """Serve the frontend"""
    return send_from_directory('static', 'index.html')


@app.route('/results.html')
def results():
    """Serve the results page"""
    return send_from_directory('static', 'results.html')

@app.route('/coverage.html')
def coverage():
    """Serve the topic coverage page"""
    return send_from_directory('static', 'coverage.html')

@app.route('/metrics.html')
def metrics():
    """Serve the evaluation metrics page"""
    return send_from_directory('static', 'metrics.html')


@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('static', filename)


# ============================================
# SQL GENERATOR API ENDPOINTS
# ============================================

@app.route('/api/sql/schema/upload', methods=['POST'])
def upload_sql_schema():
    """Upload SQL schema file"""
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if file and file.filename.rsplit('.', 1)[1].lower() in ALLOWED_SQL_EXTENSIONS:
        filename = secure_filename(file.filename)
        schema_folder = os.path.join(app.config['UPLOAD_FOLDER'], 'schemas')
        filepath = os.path.join(schema_folder, filename)
        file.save(filepath)
        
        # Parse schema
        try:
            pipeline = SQLDatasetPipeline(groq_api_key="dummy")  # API key not needed for parsing
            schema = pipeline.parse_schema_file(filepath)
            
            return jsonify({
                "success": True,
                "message": f"Successfully uploaded and parsed schema file",
                "filename": filename,
                "schema": schema
            })
        except Exception as e:
            return jsonify({
                "error": f"Failed to parse schema: {str(e)}"
            }), 400
    
    return jsonify({"error": "Invalid file type. Only .sql and .ddl files are allowed"}), 400


@app.route('/api/sql/schema/parse', methods=['POST'])
def parse_sql_schema():
    """Parse SQL schema from text"""
    try:
        data = request.json
        schema_text = data.get('schema_text')
        
        if not schema_text:
            return jsonify({"error": "schema_text is required"}), 400
        
        # Save to temporary file
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sql', delete=False, encoding='utf-8') as f:
            f.write(schema_text)
            temp_path = f.name
        
        try:
            pipeline = SQLDatasetPipeline(groq_api_key="dummy")
            schema = pipeline.parse_schema_file(temp_path)
            
            return jsonify({
                "success": True,
                "schema": schema
            })
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
                
    except Exception as e:
        return jsonify({"error": f"Failed to parse schema: {str(e)}"}), 400


@app.route('/api/sql/database/test', methods=['POST'])
def test_database_connection():
    """Test database connection"""
    try:
        data = request.json
        
        db_type = data.get('db_type')
        if not db_type:
            return jsonify({"error": "db_type is required"}), 400
        
        connection_params = {
            'db_type': db_type,
            'host': data.get('host'),
            'port': data.get('port'),
            'username': data.get('username') or data.get('user'),
            'password': data.get('password'),
            'database': data.get('database') or data.get('dbname')
        }
        
        # Create connector
        from qa_dataset_generator.sql_generator.schema.connector_factory import ConnectorFactory
        connector = ConnectorFactory.create(db_type)
        
        try:
            # Test connection
            connector.connect(connection_params)
            is_valid = connector.test_connection()
            
            if is_valid:
                return jsonify({
                    "success": True,
                    "message": "Connection successful"
                })
            else:
                return jsonify({
                    "success": False,
                    "error": "Connection test failed"
                }), 400
                
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 400
        finally:
            connector.close()
            
    except Exception as e:
        return jsonify({"error": f"Failed to test connection: {str(e)}"}), 400


@app.route('/api/sql/database/extract', methods=['POST'])
def extract_database_schema():
    """Extract schema from database"""
    try:
        data = request.json
        
        db_type = data.get('db_type')
        if not db_type:
            return jsonify({"error": "db_type is required"}), 400
        
        connection_params = {
            'db_type': db_type,
            'host': data.get('host'),
            'port': data.get('port'),
            'username': data.get('username') or data.get('user'),
            'password': data.get('password'),
            'database': data.get('database') or data.get('dbname')
        }
        
        # Use pipeline to extract schema
        pipeline = SQLDatasetPipeline(groq_api_key="dummy")
        schema = pipeline.extract_schema_from_database(connection_params)
        
        return jsonify({
            "success": True,
            "schema": schema
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to extract schema: {str(e)}"}), 400


def _resolve_llm_key(provider: str, body_override: str) -> tuple:
    """
    Returns (provider_normalized, api_key_or_empty).
    Keys are read from .env unless body_override is non-empty (optional API use).
    """
    p = (provider or "groq").lower().strip()
    if p in ("google",):
        p = "gemini"
    override = (body_override or "").strip()
    if override:
        return p, override
    if p == "groq":
        return p, os.getenv("GROQ_API_KEY", "").strip()
    if p == "openai":
        return p, os.getenv("OPENAI_API_KEY", "").strip()
    if p == "gemini":
        return p, (
            os.getenv("GEMINI_API_KEY", "").strip()
            or os.getenv("GOOGLE_API_KEY", "").strip()
        )
    return p, ""


@app.route('/api/sql/generate', methods=['POST'])
def generate_sql_dataset():
    """Generate SQL training dataset"""
    try:
        data = request.json or {}

        provider, api_key = _resolve_llm_key(
            data.get("llm_provider") or data.get("provider") or "groq",
            data.get("api_key") or data.get("groq_api_key") or "",
        )
        if not api_key:
            hint = {
                "groq": "Set GROQ_API_KEY in the server .env file.",
                "openai": "Set OPENAI_API_KEY in the server .env file.",
                "gemini": "Set GEMINI_API_KEY or GOOGLE_API_KEY in the server .env file.",
            }.get(provider, "Set the matching API key in the server .env file.")
            return jsonify(
                {
                    "error": f"No API key for provider '{provider}'. {hint}",
                }
            ), 400

        schema = data.get("schema")
        schema_source = (data.get("schema_source") or "database").lower()

        if schema_source == "database":
            connection_params = data.get("connection_params") or {}
            if not connection_params.get("db_type"):
                return jsonify({"error": "connection_params.db_type is required"}), 400
            try:
                pipeline = SQLDatasetPipeline(groq_api_key="dummy")
                schema = pipeline.extract_schema_from_database(connection_params)
            except Exception as e:
                return jsonify({"error": f"Failed to extract schema from database: {str(e)}"}), 400
        elif not schema:
            return jsonify(
                {
                    "error": "Schema is required (use schema_source=database with connection_params, or pass schema for manual API use).",
                }
            ), 400

        training_format = data.get("training_format", "conversation")
        num_questions = data.get("num_questions", 50)
        output_formats = data.get("output_formats", ["json", "jsonl"])
        validate_sql = data.get("validate_sql", True)
        strict_validation = data.get("strict_validation", False)

        sql_settings = data.get("sql_generation_settings", {})
        model = sql_settings.get("model", "llama-3.1-8b-instant")
        enable_reasoning = sql_settings.get("enable_reasoning", True)

        pipeline = SQLDatasetPipeline(
            groq_api_key=api_key,
            llm_provider=provider,
            model=model,
            enable_reasoning=enable_reasoning,
        )
        
        # Generate dataset
        sql_output_dir = os.path.join(OUTPUT_FOLDER, 'sql_datasets')
        result = pipeline.generate_dataset(
            schema=schema,
            training_format=training_format,
            num_questions=num_questions,
            output_formats=output_formats,
            output_dir=sql_output_dir,
            validate_sql=validate_sql,
            strict_validation=strict_validation
        )
        
        if result.get('success'):
            # Convert absolute file paths to relative download URLs
            output_files = result.get('output_files', [])
            download_urls = []
            for file_path in output_files:
                # Extract filename from path (handle both absolute and relative paths)
                if os.path.isabs(file_path):
                    filename = os.path.basename(file_path)
                else:
                    # If relative path, extract just the filename
                    filename = os.path.basename(file_path)
                
                # URL encode filename to handle special characters
                from urllib.parse import quote
                encoded_filename = quote(filename, safe='')
                
                # Create download URL
                download_url = f"/api/download/sql?file={encoded_filename}"
                download_urls.append(download_url)
            
            # Update result with download URLs
            result['output_files'] = download_urls
            result['file_paths'] = output_files  # Keep original paths for reference
            
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        return jsonify({
            "error": f"Error generating SQL dataset: {error_msg}",
            "traceback": traceback.format_exc() if app.debug else None
        }), 500


if __name__ == '__main__':
    # Ensure unbuffered output for real-time logs
    import sys
    
    # Configure logging to show in console
    logging.basicConfig(
        level=logging.INFO,
        format='%(message)s',
        stream=sys.stdout,
        force=True
    )
    
    # Set Python to unbuffered mode
    os.environ['PYTHONUNBUFFERED'] = '1'
    
    print("="*60)
    print("QA Dataset Generator Server Starting...")
    print("Server will be available at http://127.0.0.1:5000")
    print("="*60)
    sys.stdout.flush()
    
    # Disable reloader to prevent interruption during generation
    # Set use_reloader=False to avoid "Failed to fetch" errors when files change
    app.run(debug=True, port=5000, use_reloader=False)
