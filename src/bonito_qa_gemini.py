"""
QA Generation using Gemini API with Answer Verification and Enhanced Diversity
- Multiple diverse QA pairs per context
- Answer verification using semantic similarity
- Better question diversity through prompt variations
- Quality scoring for QA pairs
- Rate limiting for free tier
"""

import json
import os
import argparse
from dotenv import load_dotenv

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))
import time
import google.generativeai as genai
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# ======================
# CONFIG
# ======================
CONTEXT_FILE = "output/contexts/contexts.json"
OUTPUT_DIR = "output/bonito_dataset"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bonito_qa_pairs_gemini.json")

# Gemini API Configuration (GEMINI_API_KEY in project root .env)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = "gemini-2.5-flash"  # Fast and free tier friendly

# Rate limiting for free tier
RATE_LIMIT_REQUESTS = 50  # Conservative: 50 requests per minute (to avoid hitting limit)
RATE_LIMIT_WINDOW = 60  # 60 seconds
RATE_LIMIT_DAILY = 1500  # Free tier: 1500 requests per day

# QA Generation Configuration
QA_PAIRS_PER_CONTEXT = 3  # Number of QA pairs per context
TEMPERATURE = 0.9  # For diversity
MAX_OUTPUT_TOKENS = 256

# Answer verification
USE_ANSWER_VERIFICATION = True
MIN_ANSWER_SIMILARITY = 0.35
VERIFICATION_MODEL = 'all-MiniLM-L6-v2'

# Duplicate detection
USE_SEMANTIC_DEDUPLICATION = True
DUPLICATE_SIMILARITY_THRESHOLD = 0.88

# Question diversity prompts
QUESTION_ASPECTS = [
    "focus on a specific fact or detail",
    "ask about a process or mechanism",
    "inquire about a comparison or relationship",
    "request an example or case study",
    "ask about a cause or reason",
    "inquire about a definition or explanation"
]

# Rate limiting tracking
request_times = []
daily_request_count = 0

# ======================
# RATE LIMITING
# ======================
def wait_for_rate_limit():
    """Wait if rate limit is approaching."""
    global request_times
    
    current_time = time.time()
    
    # Remove requests older than 1 minute
    request_times = [t for t in request_times if current_time - t < RATE_LIMIT_WINDOW]
    
    # If we're at the limit, wait until we can make another request
    if len(request_times) >= RATE_LIMIT_REQUESTS:
        # Wait until the oldest request is more than 1 minute old
        oldest_request = request_times[0]
        wait_time = RATE_LIMIT_WINDOW - (current_time - oldest_request) + 2  # Add 2 seconds buffer
        if wait_time > 0:
            print(f"[*] Approaching rate limit ({len(request_times)}/{RATE_LIMIT_REQUESTS}). Waiting {wait_time:.1f} seconds...")
            time.sleep(wait_time)
            # Clean up again after waiting
            current_time = time.time()
            request_times = [t for t in request_times if current_time - t < RATE_LIMIT_WINDOW]
    
    # Add small delay between requests to avoid hitting limit
    if len(request_times) > 0:
        time_since_last = current_time - request_times[-1] if request_times else 0
        min_delay = 1.0  # Minimum 1 second between requests
        if time_since_last < min_delay:
            time.sleep(min_delay - time_since_last)
    
    # Track this request
    request_times.append(time.time())

def check_daily_limit():
    """Check if daily limit is reached."""
    global daily_request_count
    if daily_request_count >= RATE_LIMIT_DAILY:
        print(f"[!] Daily limit reached ({RATE_LIMIT_DAILY} requests). Please wait until tomorrow or use paid tier.")
        return True
    return False

# ======================
# LOAD MODELS
# ======================
def setup_gemini():
    """Setup Gemini API client."""
    try:
        if not GEMINI_API_KEY:
            raise ValueError("Set GEMINI_API_KEY in project root .env (see .env.example)")
        genai.configure(api_key=GEMINI_API_KEY)
        
        # Try to list available models first (for debugging)
        try:
            models = genai.list_models()
            available_models = [m.name for m in models if 'generateContent' in m.supported_generation_methods]
            print(f"[*] Available models: {available_models[:5]}...")  # Show first 5
        except:
            pass
        
        model = genai.GenerativeModel(GEMINI_MODEL)
        print(f"[✓] Gemini API configured: {GEMINI_MODEL}")
        return model
    except Exception as e:
        print(f"[✗] Failed to setup Gemini API: {e}")
        print(f"[!] Trying alternative model names...")
        # Try alternative model names (from available models list)
        alternative_models = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-pro-latest", "gemini-2.5-pro"]
        for alt_model in alternative_models:
            try:
                model = genai.GenerativeModel(alt_model)
                print(f"[✓] Successfully using: {alt_model}")
                return model
            except:
                continue
        raise

def load_verification_model():
    """Load model for answer verification and duplicate detection."""
    if not USE_ANSWER_VERIFICATION and not USE_SEMANTIC_DEDUPLICATION:
        return None
    
    try:
        print(f"[*] Loading embedding model: {VERIFICATION_MODEL}")
        model = SentenceTransformer(VERIFICATION_MODEL)
        print(f"[✓] Embedding model loaded")
        return model
    except Exception as e:
        print(f"[!] Could not load embedding model: {e}")
        return None

# ======================
# GEMINI API CALLS
# ======================
def call_gemini(model, prompt, max_retries=3):
    """Call Gemini API with retry logic."""
    global daily_request_count
    
    if check_daily_limit():
        return None
    
    wait_for_rate_limit()
    
    for attempt in range(max_retries):
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature": TEMPERATURE,
                    "max_output_tokens": MAX_OUTPUT_TOKENS,
                }
            )
            daily_request_count += 1
            return response.text.strip()
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "quota" in error_str.lower() or "rate limit" in error_str.lower():
                # Clear request tracking and wait longer
                global request_times
                request_times = []  # Clear tracking
                wait_time = 65  # Wait 65 seconds to be safe
                print(f"[!] Rate limit error. Clearing tracking and waiting {wait_time} seconds...")
                time.sleep(wait_time)
                continue
            elif attempt < max_retries - 1:
                print(f"[!] API error (attempt {attempt + 1}/{max_retries}): {e}")
                time.sleep(2)
                continue
            else:
                print(f"[✗] Failed after {max_retries} attempts: {e}")
                return None
    
    return None

# ======================
# ANSWER VERIFICATION
# ======================
def verify_answer(question, answer, context, verification_model):
    """Verify that the answer is semantically related to the context."""
    if not verification_model:
        return True, 1.0
    
    try:
        context_emb = verification_model.encode([context], show_progress_bar=False)[0]
        answer_emb = verification_model.encode([answer], show_progress_bar=False)[0]
        similarity = cosine_similarity([context_emb], [answer_emb])[0][0]
        is_valid = similarity >= MIN_ANSWER_SIMILARITY
        return is_valid, float(similarity)
    except Exception as e:
        print(f"[!] Verification error: {e}")
        return True, 0.5

# ======================
# QUALITY SCORING
# ======================
def score_qa_pair(question, answer, context, verification_score, embedding_model=None):
    """Score QA pair quality (0-1)."""
    score = 0.0
    
    # Question quality (30%)
    if len(question) >= 15 and "?" in question:
        score += 0.15
    if len(question.split()) >= 5:
        score += 0.15
    
    # Answer quality (30%)
    if len(answer) >= 10:
        score += 0.15
    if len(answer.split()) >= 3:
        score += 0.15
    
    # Verification score (30%)
    score += verification_score * 0.3
    
    # Semantic quality check (10%)
    if embedding_model:
        try:
            question_emb = embedding_model.encode([question], show_progress_bar=False)[0]
            answer_emb = embedding_model.encode([answer], show_progress_bar=False)[0]
            qa_similarity = cosine_similarity([question_emb], [answer_emb])[0][0]
            if 0.3 <= qa_similarity <= 0.9:
                score += 0.1
        except Exception:
            pass
    
    return min(1.0, score)

# ======================
# QA GENERATION
# ======================
def generate_diverse_question(context, model, aspect_index, pair_num, previous_questions=None):
    """Generate a question using Gemini API."""
    aspect = QUESTION_ASPECTS[aspect_index % len(QUESTION_ASPECTS)]
    
    if pair_num == 0:
        variation_prompt = f"Generate a specific question that {aspect}. "
    else:
        question_words = ["What", "How", "Why", "When", "Where", "Which"]
        suggested_word = question_words[pair_num % len(question_words)]
        variation_prompt = f"Generate a DIFFERENT question using '{suggested_word}' that {aspect}. Focus on different details. "
    
    prompt = f"""Text: {context}

{variation_prompt}Generate a question answerable from the text. The answer must be a specific fact from the text.

Question:"""
    
    question = call_gemini(model, prompt)
    
    if question and len(question) >= 10 and "?" in question:
        return question
    return None

def generate_answer(context, question, model, is_list_question=False):
    """Generate answer using Gemini API."""
    question_lower = question.lower()
    
    question_type_hint = ""
    if "example" in question_lower or "instance" in question_lower:
        question_type_hint = "The question asks for an EXAMPLE. Extract a concrete example, NOT a general definition. "
    elif "how" in question_lower:
        question_type_hint = "The question asks HOW. Extract the process or method. "
    elif "why" in question_lower:
        question_type_hint = "The question asks WHY. Extract the reason or cause. "
    
    list_hint = ""
    if is_list_question:
        list_hint = "CRITICAL: Extract ALL items/components mentioned. Do not stop early. "
    
    prompt = f"""Answer using the text below. Extract the answer directly from the text.
If exact answer not found, provide a related answer.
Answer must be a complete phrase or sentence with actual information.
{question_type_hint}{list_hint}
Text:
{context}

Question:
{question}

Answer:"""
    
    answer = call_gemini(model, prompt)
    
    if answer and len(answer) >= 3:
        return answer
    return None

# ======================
# DUPLICATE DETECTION
# ======================
def is_duplicate_question(new_question, previous_questions, embedding_model=None):
    """Check if a question is a duplicate."""
    if not previous_questions:
        return False
    
    new_question_lower = new_question.lower().strip()
    if new_question_lower in previous_questions:
        return True
    
    if USE_SEMANTIC_DEDUPLICATION and embedding_model:
        try:
            new_emb = embedding_model.encode([new_question], show_progress_bar=False)[0]
            prev_questions_list = list(previous_questions)
            prev_embs = embedding_model.encode(prev_questions_list, show_progress_bar=False)
            similarities = cosine_similarity([new_emb], prev_embs)[0]
            if np.max(similarities) > DUPLICATE_SIMILARITY_THRESHOLD:
                return True
        except Exception:
            pass
    
    return False

# ======================
# MAIN PIPELINE
# ======================
def main(qa_pairs_per_context=None):
    """Main function to generate QA pairs using Gemini API."""
    global daily_request_count
    
    if qa_pairs_per_context is None:
        qa_pairs_per_context = QA_PAIRS_PER_CONTEXT
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load contexts
    print("[*] Loading contexts...")
    with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
        contexts = json.load(f)
    
    print(f"[✓] Loaded {len(contexts)} contexts")
    
    # Setup models
    gemini_model = setup_gemini()
    verification_model = load_verification_model()
    
    print(f"\n[ℹ] Using Gemini API: {GEMINI_MODEL}")
    print(f"[ℹ] Answer verification: {'Enabled' if verification_model else 'Disabled'}")
    print(f"[ℹ] Semantic deduplication: {'Enabled' if USE_SEMANTIC_DEDUPLICATION and verification_model else 'Disabled'}")
    print(f"[ℹ] QA pairs per context: {qa_pairs_per_context}")
    print(f"[ℹ] Expected total QA pairs: ~{len(contexts) * qa_pairs_per_context} (before filtering)")
    print(f"[ℹ] Rate limit: {RATE_LIMIT_REQUESTS} requests/minute, {RATE_LIMIT_DAILY} requests/day")
    
    print("\n[*] Generating QA instruction-response pairs...")
    print("="*60)
    
    qa_pairs = []
    stats = {
        "total_attempted": 0,
        "verified": 0,
        "rejected": 0,
        "duplicates": 0,
        "api_errors": 0
    }
    
    all_previous_questions = set()
    
    for i, item in enumerate(contexts, 1):
        try:
            context = item["context"]
            context_pairs = []
            generated_questions = set()
            
            for pair_num in range(qa_pairs_per_context):
                stats["total_attempted"] += 1
                
                # Generate question
                aspect_index = (i * qa_pairs_per_context + pair_num) % len(QUESTION_ASPECTS)
                question = generate_diverse_question(
                    context, 
                    gemini_model, 
                    aspect_index, 
                    pair_num,
                    previous_questions=list(generated_questions)
                )
                
                if not question or len(question) < 10 or "?" not in question:
                    stats["api_errors"] += 1
                    continue
                
                question_lower = question.lower().strip()
                
                # Check duplicates
                if is_duplicate_question(question, generated_questions, verification_model):
                    stats["duplicates"] += 1
                    continue
                
                if is_duplicate_question(question, all_previous_questions, verification_model):
                    stats["duplicates"] += 1
                    continue
                
                generated_questions.add(question_lower)
                all_previous_questions.add(question_lower)
                
                # Detect list question
                list_indicators = ["three", "two", "four", "five", "multiple", "several", "list", "components"]
                is_list_question = any(ind in question.lower() for ind in list_indicators)
                
                # Generate answer
                answer = generate_answer(context, question, gemini_model, is_list_question)
                
                if not answer or len(answer) < 3:
                    stats["api_errors"] += 1
                    continue
                
                # Verify answer
                is_valid, similarity = verify_answer(question, answer, context, verification_model)
                
                if not is_valid:
                    stats["rejected"] += 1
                    continue
                
                stats["verified"] += 1
                
                # Score quality
                quality_score = score_qa_pair(question, answer, context, similarity, verification_model)
                
                MIN_QUALITY_SCORE = 0.6
                if quality_score < MIN_QUALITY_SCORE:
                    stats["rejected"] += 1
                    continue
                
                # Reject answers that are mostly numbers/titles
                answer_words = answer.split()
                if len(answer_words) > 0:
                    number_ratio = sum(1 for w in answer_words if w.replace('.', '').replace('-', '').isdigit()) / len(answer_words)
                    if number_ratio > 0.5:
                        stats["rejected"] += 1
                        continue
                
                # Create pair
                pair = {
                    "id": f"{item['id']}_{pair_num}" if qa_pairs_per_context > 1 else item["id"],
                    "source_pdf": item.get("source_pdf"),
                    "input": context,
                    "instruction": question,
                    "response": answer,
                    "task_type": "extractive_qa",
                    "quality_score": round(quality_score, 3),
                    "verification_similarity": round(similarity, 3),
                    "is_list_question": is_list_question
                }
                
                context_pairs.append(pair)
            
            qa_pairs.extend(context_pairs)
            
            if i % 10 == 0:
                print(f"[✓] Generated {len(qa_pairs)} pairs from {i}/{len(contexts)} contexts (API calls: {daily_request_count})")
        
        except Exception as e:
            print(f"[!] Skipped context {i}: {e}")
            continue
    
    # Save results
    print("\n[*] Saving results...")
    output_data = {
        "metadata": {
            "model_used": f"Gemini API ({GEMINI_MODEL})",
            "qa_pairs_per_context": qa_pairs_per_context,
            "answer_verification": USE_ANSWER_VERIFICATION and verification_model is not None,
            "total_pairs": len(qa_pairs),
            "total_api_calls": daily_request_count,
            "stats": stats
        },
        "data": qa_pairs
    }
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "="*60)
    print("GEMINI API QA GENERATION COMPLETE")
    print("="*60)
    print(f"[✓] Model used: Gemini API ({GEMINI_MODEL})")
    print(f"[✓] QA pairs per context: {qa_pairs_per_context}")
    print(f"[✓] Generated {len(qa_pairs)} instruction-response pairs")
    print(f"[✓] Total API calls: {daily_request_count}")
    print(f"[✓] Stats: {stats['verified']} verified, {stats['rejected']} rejected, {stats['duplicates']} duplicates, {stats['api_errors']} API errors")
    if stats['total_attempted'] > 0:
        print(f"[✓] Success rate: {(stats['verified']/stats['total_attempted']*100):.1f}%")
    print(f"[✓] Saved to: {OUTPUT_FILE}")
    print("="*60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate QA pairs using Gemini API")
    parser.add_argument('--total', type=int, default=None, help='TOTAL number of QA pairs you want to generate')
    parser.add_argument('--pairs', type=int, default=None, help='Number of QA pairs per context')
    
    args = parser.parse_args()
    
    if args.total is not None:
        try:
            with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
                contexts = json.load(f)
            num_contexts = len(contexts)
            
            if num_contexts == 0:
                print("[!] No contexts found!")
                exit(1)
            
            pairs_per_context = int((args.total * 1.4) / num_contexts) + 1
            
            print(f"\n{'='*60}")
            print(f"TARGET: Generate {args.total} total QA pairs")
            print(f"Contexts available: {num_contexts}")
            print(f"Calculated: {pairs_per_context} QA pairs per context")
            print(f"{'='*60}\n")
            
            main(qa_pairs_per_context=pairs_per_context)
        except FileNotFoundError:
            print(f"[!] Error: Could not find {CONTEXT_FILE}")
            exit(1)
    else:
        main(qa_pairs_per_context=args.pairs)
