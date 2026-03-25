# How to Run Document-Level QA Generation

## Quick Start

### 1. Start the Flask Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

### 2. Open the Web Interface

Open your browser and go to: `http://localhost:5000`

### 3. Using the Web Interface

1. **Upload Documents**: Click "Choose Files" and select your PDF files
2. **Enter Groq API Key**: Enter your Groq API key
3. **Set Target Total**: Enter the number of QA pairs you want (e.g., 50)
4. **Enable Document-Level Mode**: 
   - Open browser developer console (F12)
   - The frontend will be updated soon, but for now you can use the API directly (see below)
5. **Click "Generate QA Pairs"**

## Using the API Directly

### Option 1: Using Python Script

Create a file `run_document_level.py`:

```python
from qa_dataset_generator import QADatasetPipeline
import os

# Your Groq API key
GROQ_API_KEY = "your-groq-api-key-here"

# Initialize pipeline
pipeline = QADatasetPipeline(groq_api_key=GROQ_API_KEY)

# Paths to your PDF files
pdf_paths = [
    "data/pdfs/document1.pdf",
    "data/pdfs/document2.pdf"
]

# Generate QA pairs using document-level approach
result = pipeline.generate_qa_document_level(
    pdf_paths=pdf_paths,
    target_total=100,  # Target number of QA pairs
    output_qa_file="output/qa_pairs_document_level.json",
    answer_style="short",  # Options: "short", "long", "list", "paragraph"
    enable_cross_context=True,  # Generate cross-context questions
    enable_aggregative=True,  # Generate aggregative questions
    enable_single_context=True,  # Generate traditional single-context questions
    organize_questions=True  # Organize questions by type and similarity
)

print(f"\n[✓] Generated {result['metadata']['total_pairs']} QA pairs")
print(f"[✓] Saved to output/qa_pairs_document_level.json")
```

Run it:
```bash
python run_document_level.py
```

### Option 2: Using cURL (API Request)

```bash
curl -X POST http://localhost:5000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "groq_api_key": "your-groq-api-key",
    "target_total": 100,
    "output_format": "json",
    "uploaded_files": ["document1.pdf", "document2.pdf"],
    "use_document_level": true,
    "answer_style": "short",
    "enable_cross_context": true,
    "enable_aggregative": true,
    "enable_single_context": true,
    "organize_questions": true
  }'
```

### Option 3: Using Python requests

```python
import requests
import json

url = "http://localhost:5000/api/generate"

payload = {
    "groq_api_key": "your-groq-api-key",
    "target_total": 100,
    "output_format": "json",
    "uploaded_files": ["document1.pdf", "document2.pdf"],
    "use_document_level": True,
    "answer_style": "short",
    "enable_cross_context": True,
    "enable_aggregative": True,
    "enable_single_context": True,
    "organize_questions": True
}

response = requests.post(url, json=payload)
print(response.json())
```

## Configuration Options

### Answer Styles

- **`"short"`**: Brief, concise answers (default)
- **`"long"`**: Detailed answers with explanations
- **`"list"`**: List format answers
- **`"paragraph"`**: Full paragraph explanations

### Question Types

- **`enable_cross_context`**: Generate questions requiring multiple contexts (inferential, comparative)
- **`enable_aggregative`**: Generate questions that aggregate entities (e.g., "Who are the three kings?")
- **`enable_single_context`**: Generate traditional single-context questions

### Organization

- **`organize_questions`**: Organize questions by type, complexity, and similarity

## What Happens During Generation

1. **Document Processing**: PDFs are extracted and split into contexts
2. **Entity Tracking**: System tracks all entities (people, places, concepts) across the document
3. **Relationship Mapping**: Identifies relationships and connections between contexts
4. **Concept Aggregation**: Groups similar concepts and identifies patterns
5. **Question Generation**:
   - Single-context questions (factual)
   - Cross-context questions (inferential, comparative)
   - Aggregative questions (entity aggregation)
6. **Organization**: Questions are categorized and sorted by similarity

## Output Format

The output JSON file contains:

```json
{
  "metadata": {
    "total_pairs": 100,
    "answer_style": "short",
    "cross_context_enabled": true,
    "aggregative_enabled": true,
    "single_context_enabled": true
  },
  "data": [
    {
      "id": 1,
      "question": "What is...?",
      "answer": "...",
      "context": "...",
      "type": "factual",  // or "inferential", "aggregative", "comparative"
      "answer_style": "short",
      "source_pdf": "document1.pdf",
      "quality_score": 0.95
    }
  ]
}
```

## Troubleshooting

### Error: "spaCy model not found"
```bash
python -m spacy download en_core_web_sm
```

### Error: "No contexts generated"
- Check that PDF files are valid and contain extractable text
- Ensure files are uploaded correctly

### Error: "Groq API key is required"
- Make sure you've entered a valid Groq API key
- Get your API key from: https://console.groq.com/

## Next Steps

- The frontend will be updated to include UI controls for document-level options
- For now, use the API directly or modify the frontend JavaScript to include the new parameters
