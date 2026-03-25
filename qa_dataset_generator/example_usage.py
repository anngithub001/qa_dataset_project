"""
Example script showing how to use qa_dataset_generator library.
"""

import json
import os
from dotenv import load_dotenv

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

from qa_dataset_generator import GroqGenerator

# ======================
# CONFIGURATION
# ======================
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

# Path to your contexts file
CONTEXT_FILE = "../output/contexts/contexts.json"  # Adjust path as needed

# Output file
OUTPUT_FILE = "../output/bonito_dataset/qa_pairs_from_library.json"

# ======================
# MAIN CODE
# ======================
def main():
    if not GROQ_API_KEY:
        print("[!] Set GROQ_API_KEY in project root .env (see .env.example)")
        return

    # Initialize the generator
    print("[*] Initializing Groq Generator...")
    generator = GroqGenerator(
        api_key=GROQ_API_KEY,
        model="llama-3.1-8b-instant"
    )
    
    # Load contexts
    print(f"[*] Loading contexts from {CONTEXT_FILE}...")
    try:
        with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
            contexts = json.load(f)
        print(f"[✓] Loaded {len(contexts)} contexts")
    except FileNotFoundError:
        print(f"[!] Error: Could not find {CONTEXT_FILE}")
        print(f"[!] Please update CONTEXT_FILE path in this script")
        return
    
    # Generate QA pairs
    print("\n[*] Starting QA generation...")
    result = generator.generate(
        contexts=contexts,
        qa_pairs_per_context=2,
        target_total=None,  # Set to 100 if you want only 100 pairs
        output_file=OUTPUT_FILE
    )
    
    print(f"\n[✓] Generation complete!")
    print(f"[✓] Generated {result['metadata']['total_pairs']} QA pairs")
    print(f"[✓] Saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
