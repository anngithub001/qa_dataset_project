"""
Simple script to use qa_dataset_generator library - Complete Pipeline
This script uses the complete pipeline: PDFs → Contexts → QA Pairs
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
# Groq API key: set GROQ_API_KEY in .env (see .env.example)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

# Path to your PDF folder (or specific PDF files)
PDF_DIR = "data/pdfs"  # Change this to your PDF folder path
# OR use specific PDF files:
# PDF_PATHS = ["data/pdfs/doc1.pdf", "data/pdfs/doc2.pdf"]

# Output file for QA pairs
OUTPUT_QA_FILE = "output/bonito_dataset/qa_pairs_from_library.json"

# Optional: Save contexts file (set to None to not save)
CONTEXTS_FILE = "output/contexts/contexts_from_pipeline.json"  # Set to None to not save

# Optional: Save extracted text to .txt files (so you can see/view the extracted text)
SAVE_EXTRACTED_TEXT = True  # Set to True to save extracted text as .txt files
OUTPUT_TEXT_DIR = "output/extracted_text"  # Where to save .txt files

# Number of QA pairs per context
QA_PAIRS_PER_CONTEXT = 2

# Optional: Target total number of pairs (set to None to generate all)
TARGET_TOTAL = 100  # Will stop when 100 pairs are generated

# ======================
# MAIN CODE
# ======================
def main():
    print("="*60)
    print("QA Dataset Generator - Complete Pipeline")
    print("="*60)

    if not GROQ_API_KEY:
        print("\n[!] Set GROQ_API_KEY in .env (copy .env.example to .env).")
        return

    # Initialize the complete pipeline
    print("\n[*] Initializing QA Dataset Pipeline...")
    pipeline = QADatasetPipeline(
        groq_api_key=GROQ_API_KEY,
        groq_model="llama-3.1-8b-instant"
    )
    
    # Option 1: Process all PDFs in a directory
    print(f"\n[*] Processing PDFs from directory: {PDF_DIR}")
    print(f"[*] QA pairs per context: {QA_PAIRS_PER_CONTEXT}")
    if TARGET_TOTAL:
        print(f"[*] Target total: {TARGET_TOTAL} pairs")
    print("="*60)
    
    result = pipeline.generate_qa_from_pdf_directory(
        pdf_dir=PDF_DIR,
        qa_pairs_per_context=QA_PAIRS_PER_CONTEXT,
        target_total=TARGET_TOTAL,
        output_qa_file=OUTPUT_QA_FILE,
        save_contexts=(CONTEXTS_FILE is not None),
        contexts_file=CONTEXTS_FILE,
        save_extracted_text=SAVE_EXTRACTED_TEXT,
        output_text_dir=OUTPUT_TEXT_DIR if SAVE_EXTRACTED_TEXT else None
    )
    
    # Option 2: Process specific PDF files (uncomment to use)
    # result = pipeline.generate_qa_from_pdfs(
    #     pdf_paths=PDF_PATHS,
    #     qa_pairs_per_context=QA_PAIRS_PER_CONTEXT,
    #     target_total=TARGET_TOTAL,
    #     output_qa_file=OUTPUT_QA_FILE,
    #     save_contexts=(CONTEXTS_FILE is not None),
    #     contexts_file=CONTEXTS_FILE
    # )
    
    print(f"\n[✓] Pipeline complete!")
    print(f"[✓] Generated {result['metadata']['total_pairs']} QA pairs")
    print(f"[✓] Saved to: {OUTPUT_QA_FILE}")
    if CONTEXTS_FILE:
        print(f"[✓] Contexts saved to: {CONTEXTS_FILE}")
    if SAVE_EXTRACTED_TEXT:
        print(f"[✓] Extracted text saved to: {OUTPUT_TEXT_DIR}")
    print("="*60)

if __name__ == "__main__":
    main()
