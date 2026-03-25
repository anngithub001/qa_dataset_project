# QA Dataset Generator

A Python library for generating high-quality Question-Answer datasets from PDF documents using LLM APIs (Groq, Gemini, etc.).

## Features

- 📄 **PDF Extraction**: Extract text from PDF documents automatically
- 🔧 **Text Preprocessing**: Clean, chunk, and process text into contexts
- 🚀 **Fast QA Generation**: Generate QA pairs using Groq API with single API call per pair
- ✅ **Answer Verification**: Semantic similarity verification to ensure answers are contextually relevant
- 🔍 **Quality Scoring**: Automatic quality scoring for QA pairs
- 🔄 **Duplicate Detection**: Semantic deduplication to avoid repetitive questions
- ⚡ **Rate Limiting**: Built-in rate limiting for API calls
- 🎯 **Configurable**: Highly configurable generation parameters
- 🔄 **Complete Pipeline**: End-to-end solution from PDFs to QA pairs

## Installation

```bash
pip install -e .
```

## Quick Start

### Complete Pipeline (PDFs → QA Pairs)

The easiest way to use the library - just provide PDFs and get QA pairs:

```python
from qa_dataset_generator import QADatasetPipeline

# Initialize pipeline
pipeline = QADatasetPipeline(
    groq_api_key="your-groq-api-key"
)

# Process PDFs and generate QA pairs in one go
result = pipeline.generate_qa_from_pdf_directory(
    pdf_dir="data/pdfs",  # Directory with PDF files
    qa_pairs_per_context=2,
    target_total=100,
    output_qa_file="qa_pairs.json"
)

print(f"Generated {result['metadata']['total_pairs']} QA pairs!")
```

### Step-by-Step Usage

If you already have contexts, use the generator directly:

```python
from qa_dataset_generator import GroqGenerator
import json

# Initialize generator
generator = GroqGenerator(
    api_key="your-groq-api-key",
    model="llama-3.1-8b-instant"
)

# Load contexts (from your PDF extraction)
with open("contexts.json", "r") as f:
    contexts = json.load(f)

# Generate QA pairs
result = generator.generate(
    contexts=contexts,
    qa_pairs_per_context=2,
    output_file="qa_pairs.json"
)

print(f"Generated {result['metadata']['total_pairs']} QA pairs!")
```

### Advanced Configuration

```python
generator = GroqGenerator(
    api_key="your-groq-api-key",
    model="llama-3.1-8b-instant",
    fallback_models=["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    temperature=0.9,
    max_output_tokens=400,
    use_answer_verification=True,
    use_semantic_deduplication=True,
    min_quality_score=0.6,
    rate_limit_requests=50,
    rate_limit_daily=14400
)

# Generate with target total
result = generator.generate(
    contexts=contexts,
    qa_pairs_per_context=2,
    target_total=100,  # Stop when 100 pairs are generated
    output_file="qa_pairs.json"
)
```

## Configuration Options

### GroqGenerator Parameters

- `api_key` (str, required): Your Groq API key
- `model` (str, optional): Primary model to use (default: "llama-3.1-8b-instant")
- `fallback_models` (List[str], optional): Fallback models if primary fails
- `temperature` (float, optional): Model temperature (default: 0.9)
- `max_output_tokens` (int, optional): Max tokens in response (default: 400)
- `use_answer_verification` (bool, optional): Enable answer verification (default: True)
- `use_semantic_deduplication` (bool, optional): Enable semantic deduplication (default: True)
- `min_quality_score` (float, optional): Minimum quality score (default: 0.6)
- `rate_limit_requests` (int, optional): Max requests per minute (default: 50)
- `rate_limit_daily` (int, optional): Daily request limit (default: 14400)

### Generate Method Parameters

- `contexts` (List[Dict], required): List of context dictionaries with 'context', 'id', and optionally 'source_pdf'
- `qa_pairs_per_context` (int, optional): Number of QA pairs per context (default: 2)
- `target_total` (int, optional): Target total number of QA pairs (stops when reached)
- `output_file` (str, optional): File path to save results (JSON format)

## Output Format

The generated output is a JSON file with the following structure:

```json
{
  "metadata": {
    "model_used": "Groq API (llama-3.1-8b-instant)",
    "qa_pairs_per_context": 2,
    "answer_verification": true,
    "total_pairs": 100,
    "total_api_calls": 150,
    "stats": {
      "total_attempted": 200,
      "verified": 100,
      "rejected": 50,
      "duplicates": 30,
      "api_errors": 20
    }
  },
  "data": [
    {
      "id": "0_0",
      "source_pdf": "document.pdf",
      "input": "Context text...",
      "instruction": "What is...?",
      "response": "Answer text...",
      "task_type": "extractive_qa",
      "quality_score": 0.85,
      "verification_similarity": 0.72,
      "is_list_question": false
    }
  ]
}
```

## Complete Pipeline Components

### QADatasetPipeline

The complete end-to-end pipeline that handles everything:

```python
from qa_dataset_generator import QADatasetPipeline

pipeline = QADatasetPipeline(groq_api_key="your-key")

# Option 1: From PDF directory
result = pipeline.generate_qa_from_pdf_directory(
    pdf_dir="data/pdfs",
    output_qa_file="qa_pairs.json"
)

# Option 2: From specific PDF files
result = pipeline.generate_qa_from_pdfs(
    pdf_paths=["doc1.pdf", "doc2.pdf"],
    output_qa_file="qa_pairs.json"
)
```

### PDFExtractor

Extract text from PDF files:

```python
from qa_dataset_generator import PDFExtractor

extractor = PDFExtractor()
texts = extractor.extract_from_directory("data/pdfs")
```

### TextPreprocessor

Process text into contexts:

```python
from qa_dataset_generator import TextPreprocessor

preprocessor = TextPreprocessor()
contexts = preprocessor.process_multiple_texts(texts)
```

## Requirements

- Python >= 3.8
- groq >= 1.0.0
- sentence-transformers >= 2.2.0
- scikit-learn >= 1.0.0
- numpy >= 1.21.0
- unstructured[pdf] >= 0.10.0
- spacy >= 3.4.0
- tiktoken >= 0.5.0

**Note:** You may need to download spaCy model:
```bash
python -m spacy download en_core_web_sm
```

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
