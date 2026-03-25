"""
Example script to run document-level QA generation.
"""

import sys
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# Add the library path to sys.path
lib_path = os.path.join(os.path.dirname(__file__), 'qa_dataset_generator')
if lib_path not in sys.path:
    sys.path.insert(0, lib_path)

# Import the complete pipeline
from qa_dataset_generator import QADatasetPipeline

# ======================
# CONFIGURATION
# ======================

# Groq API key from .env (see .env.example)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

# Paths to your PDF files
PDF_PATHS = [
    "data/pdfs/Module 1 -Part 2.pdf",  # Update with your PDF paths
    # Add more PDF files here
]

# Output file
OUTPUT_FILE = "output/qa_pairs_document_level.json"

# Generation settings
TARGET_TOTAL = 50  # Number of QA pairs to generate
ANSWER_STYLE = "short"  # Options: "short", "long", "list", "paragraph"

# Question type flags
ENABLE_CROSS_CONTEXT = True  # Generate cross-context questions
ENABLE_AGGREGATIVE = True  # Generate aggregative questions
ENABLE_SINGLE_CONTEXT = True  # Generate traditional single-context questions
ORGANIZE_QUESTIONS = True  # Organize questions by type and similarity

# ======================
# RUN GENERATION
# ======================

if __name__ == "__main__":
    print("="*60)
    print("DOCUMENT-LEVEL QA GENERATION")
    print("="*60)
    
    # Check API key
    if not GROQ_API_KEY:
        print("\n[!] ERROR: Set GROQ_API_KEY in .env (copy .env.example to .env).")
        exit(1)
    
    # Check PDF files exist
    existing_pdfs = [pdf for pdf in PDF_PATHS if os.path.exists(pdf)]
    if not existing_pdfs:
        print(f"\n[!] ERROR: No PDF files found!")
        print(f"    Looking for: {PDF_PATHS}")
        print(f"    Please update PDF_PATHS in this script with valid file paths")
        exit(1)
    
    print(f"\n[*] Found {len(existing_pdfs)} PDF file(s)")
    for pdf in existing_pdfs:
        print(f"    - {pdf}")
    
    # Initialize pipeline
    print(f"\n[*] Initializing pipeline...")
    pipeline = QADatasetPipeline(groq_api_key=GROQ_API_KEY)
    
    # Generate QA pairs
    print(f"\n[*] Starting document-level QA generation...")
    print(f"    Target: {TARGET_TOTAL} QA pairs")
    print(f"    Answer style: {ANSWER_STYLE}")
    print(f"    Cross-context: {ENABLE_CROSS_CONTEXT}")
    print(f"    Aggregative: {ENABLE_AGGREGATIVE}")
    print(f"    Single-context: {ENABLE_SINGLE_CONTEXT}")
    
    try:
        # Use enhanced embedding approach
        result = pipeline.generate_qa_enhanced_embedding(
            pdf_paths=existing_pdfs,
            target_total=TARGET_TOTAL,
            output_qa_file=OUTPUT_FILE,
            answer_style=ANSWER_STYLE,
            enable_entity_tracking=True,
            enable_image_questions=False,  # Set to True when image processing is added
            organize_questions=ORGANIZE_QUESTIONS,
            embedding_top_k=3,
            embedding_similarity_threshold=0.7
        )
        
        print("\n" + "="*60)
        print("GENERATION COMPLETE")
        print("="*60)
        print(f"[✓] Generated {result['metadata']['total_pairs']} QA pairs")
        print(f"[✓] Saved to: {OUTPUT_FILE}")
        print(f"\n[✓] Answer style: {result['metadata']['answer_style']}")
        print(f"[✓] Embedding retrieval: {result['metadata']['embedding_retrieval']}")
        print(f"[✓] Entity tracking: {result['metadata']['entity_tracking']}")
        print(f"[✓] Image questions: {result['metadata']['image_questions']}")
        
        # Show sample questions
        if result['data']:
            print(f"\n[*] Sample questions:")
            for i, qa in enumerate(result['data'][:3], 1):
                print(f"\n  {i}. Type: {qa.get('type', 'factual')}")
                print(f"     Q: {qa.get('question', '')[:80]}...")
                print(f"     A: {qa.get('answer', '')[:80]}...")
        
    except Exception as e:
        print(f"\n[!] ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
