# 📄 QA Dataset Creation from PDF using Bonito-style Pipeline + Hugging Face

## 📌 Project Overview

This project implements an end-to-end automated pipeline to generate a high-quality Question–Answer (QA) dataset from PDF documents.  
The system converts raw PDF files into structured text, preprocesses and chunks the content, generates context-grounded questions and answers using Hugging Face models, applies quality filtering, and produces a fine-tuning-ready QA dataset.

The project follows a **Bonito-style synthetic QA generation methodology** implemented using the Hugging Face ecosystem.

---

## 🏗️ Architecture Overview

The pipeline consists of the following layers:

1. Document Parsing Layer  
2. Text Preprocessing Layer  
3. Context Chunking Layer  
4. QA Dataset Generation Layer (Bonito-style)  
5. Quality Control & Validation Layer  
6. Dataset Storage Layer  
7. Fine-Tuning Ready Dataset  

---

## 📂 Folder Structure



---

## 🔧 Technologies & Libraries Used

### Libraries
- Python 3.10
- Unstructured
- Tesseract OCR
- spaCy
- Hugging Face Transformers
- Hugging Face Hub
- SentencePiece
- PyTorch

### Models Used
- Question Generation: `valhalla/t5-base-qg-hl`
- Answer Generation: Hugging Face extractive QA model
- Tokenization: T5 SentencePiece tokenizer

---

## ⚙️ Installation & Setup

### Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate


Install Dependencies
pip install -r requirements.txt

Install spaCy Model
python -m spacy download en_core_web_sm

Install Tesseract OCR (Windows)

Download from: https://github.com/UB-Mannheim/tesseract/wiki

Add Tesseract to system PATH

Verify:

tesseract --version

Pipeline Execution
Step 1: Extract Text from PDF
python src/extract_text.py


Output: output/extracted_text/sample.txt

Step 2: Preprocess Text & Create Context Chunks
python src/preprocess.py


Output: output/contexts/contexts.json

Step 3: Question Generation (Bonito-style)
python src/qa_generate.py


Output:

output/qa_pairs.json

output/qa_with_answers.json

Step 4: Quality Filtering
python src/filter_qa.py


Final Output:

output/final_qa_dataset.json

{
  "context": "Text passage from PDF",
  "question": "Generated question",
  "answer": "Context-grounded answer"
}


Author

Ann Maria Thomas
MCA | AI Intern
Project: Automated QA Dataset Generation