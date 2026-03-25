# Quick Start Guide - Enhanced Embedding Approach

## Terminal Commands

### 1. Run Example Script (Terminal)

```bash
# Activate virtual environment (if using)
venv\Scripts\activate

# Run the example script
python run_document_level_example.py
```

**What it does:**
- Uses enhanced embedding approach
- Processes PDFs from `data/pdfs/`
- Generates QA pairs with embedding-based context retrieval
- Saves to `output/qa_pairs_document_level.json`

### 2. Run Flask Server (Frontend)

```bash
# Activate virtual environment (if using)
venv\Scripts\activate

# Start Flask server
python app.py
```

**Then:**
- Open browser: `http://localhost:5000`
- Upload PDFs
- Enable "Enhanced Embedding Approach"
- Configure settings
- Generate QA pairs

## Configuration

### Before Running Script

1. **Set Groq API Key** (in `run_document_level_example.py`):
   ```python
   GROQ_API_KEY = "your-api-key-here"
   ```

2. **Update PDF Paths**:
   ```python
   PDF_PATHS = [
       "data/pdfs/Module 1 -Part 2.pdf",
       # Add more PDFs
   ]
   ```

3. **Install Dependencies** (if needed):
   ```bash
   pip install sentence-transformers numpy
   ```

## Frontend Usage

### Steps:

1. **Start Server**: `python app.py`
2. **Open Browser**: `http://localhost:5000`
3. **Upload Files**: Click "Choose Files" → Select PDFs → "Upload Files"
4. **Configure**:
   - Enter Groq API key
   - Set target total (e.g., 50)
   - Choose output format (JSON/Excel)
   - ✅ **Enable "Enhanced Embedding Approach"** (Recommended)
5. **Advanced Options** (if Enhanced Embedding enabled):
   - Answer Style: Short/Long/List/Paragraph
   - Similar Chunks: 3 (default)
   - Similarity Threshold: 0.7 (default)
   - ✅ Enable Entity Tracking
   - ✅ Organize Questions
6. **Generate**: Click "Generate QA Dataset"
7. **Download**: Click "Download Dataset" when ready

## What You'll See

### Terminal Output:
```
============================================================
DOCUMENT-LEVEL QA GENERATION
============================================================

[*] Found 1 PDF file(s)
[*] Initializing pipeline...
[✓] Embedding model loaded: all-MiniLM-L6-v2
[✓] Groq API configured: llama-3.1-8b-instant
[*] Processing documents into contexts...
[*] Indexing 50 chunks in vector database...
[✓] Indexed 50 chunks in vector database
[*] Generating QA pairs with embedding-based context retrieval...
[*] Enhanced context 1 with 3 similar chunks (embedding-based)
...
[✓] Generated 50 QA pairs
[✓] Saved to: output/qa_pairs_document_level.json
```

### Frontend:
- Progress bar showing generation progress
- Status messages
- Download button when complete

## Output Files

- **JSON**: `output/qa_pairs_document_level.json`
- **Excel**: `output/qa_pairs_generated.xlsx` (if selected)

## Troubleshooting

### "sentence-transformers not found"
```bash
pip install sentence-transformers
```

### "spaCy model not found"
```bash
python -m spacy download en_core_web_sm
```

### "No PDF files found"
- Check PDF paths in script
- Make sure files exist in `data/pdfs/`

### "Groq API key required"
- Set in script or environment variable
- Get from: https://console.groq.com/

### "Cannot connect to API server" (Frontend)
- Make sure `python app.py` is running
- Check port 5000 is available

## Features

✅ **Enhanced Embedding Approach**:
- Dynamic context retrieval using embeddings
- Automatic similar chunk finding
- Cross-context question generation
- Entity tracking
- Configurable answer styles

## Next Steps

- Try different similarity thresholds
- Adjust number of similar chunks
- Test with different documents
- Compare results with traditional approach
