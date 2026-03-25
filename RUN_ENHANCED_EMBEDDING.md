# How to Run Enhanced Embedding Approach

## Terminal Commands

### Option 1: Run Example Script

```bash
# Activate virtual environment (if using)
venv\Scripts\activate

# Run the example script
python run_document_level_example.py
```

### Option 2: Run Flask Server (for Frontend)

```bash
# Activate virtual environment (if using)
venv\Scripts\activate

# Start Flask server
python app.py
```

Then open browser: `http://localhost:5000`

## Configuration

Before running, make sure:

1. **Groq API Key**: Set in script or environment variable
   ```bash
   # Windows PowerShell
   $env:GROQ_API_KEY="your-api-key-here"
   
   # Or edit run_document_level_example.py directly
   ```

2. **PDF Files**: Update `PDF_PATHS` in `run_document_level_example.py`
   ```python
   PDF_PATHS = [
       "data/pdfs/Module 1 -Part 2.pdf",
       # Add more PDFs here
   ]
   ```

3. **Dependencies**: Make sure all packages are installed
   ```bash
   pip install -r requirements.txt
   ```

## What to Expect

When you run the script, you'll see:

```
============================================================
DOCUMENT-LEVEL QA GENERATION
============================================================

[*] Found 1 PDF file(s)
    - data/pdfs/Module 1 -Part 2.pdf

[*] Initializing pipeline...
[*] Loading NLP tools...
[✓] Embedding model loaded: all-MiniLM-L6-v2
[✓] Groq API configured: llama-3.1-8b-instant

[*] Starting document-level QA generation...
    Target: 50 QA pairs
    Answer style: short
    Cross-context: True
    Aggregative: True
    Single-context: True

[*] Processing documents into contexts...
[*] Indexing 50 chunks in vector database...
[✓] Indexed 50 chunks in vector database
[*] Generating QA pairs with embedding-based context retrieval...
...
[✓] Generated 50 QA pairs
[✓] Saved to: output/qa_pairs_document_level.json
```

## Output

The script will create:
- `output/qa_pairs_document_level.json` - Generated QA pairs

## Troubleshooting

### Error: "sentence-transformers not found"
```bash
pip install sentence-transformers
```

### Error: "spaCy model not found"
```bash
python -m spacy download en_core_web_sm
```

### Error: "No PDF files found"
- Check that PDF paths in script are correct
- Make sure PDF files exist in `data/pdfs/` folder

### Error: "Groq API key required"
- Set API key in script or environment variable
- Get API key from: https://console.groq.com/
