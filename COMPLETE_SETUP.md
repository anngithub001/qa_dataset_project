# 🚀 Complete Setup & Run Guide

## 📦 Step 1: Install All Libraries & Frameworks

### 1.1 Activate Virtual Environment

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 1.2 Install Python Packages

```bash
pip install -r requirements.txt
```

**This installs:**
- `unstructured[pdf]` - PDF extraction
- `transformers` - Hugging Face models
- `torch` - PyTorch backend
- `sentencepiece` - Tokenization
- `spacy` - NLP processing
- `tiktoken` - Token counting
- `tqdm` - Progress bars
- `accelerate` - Model acceleration
- `sentence-transformers` - Embeddings

### 1.3 Install spaCy Language Model

```bash
python -m spacy download en_core_web_sm
```

**This downloads:** English language model (~40MB)

---

## 🏃 Step 2: Run the Pipeline

### Complete Workflow:

```bash
# Step 1: Extract text from PDFs
python src/extract_text.py

# Step 2: Preprocess and create contexts
python src/preprocess.py

# Step 3: Generate instruction-response pairs
python src/bonito_qa_only.py
```

---

## 🔄 Differences: Updated vs Previous

### Previous Version (Few Minutes Ago)

**Model Configuration:**
```python
BONITO_MODEL = "BatsResearch/bonito"  # Single model
FALLBACK_MODEL = "google/flan-t5-base"
```

**Loading Logic:**
- Tried 1 model: `BatsResearch/bonito`
- If failed → immediate fallback
- No progress messages
- Basic error handling

**Output:**
```
[*] Loading model...
[!] Could not load Bonito model
[*] Using fallback
```

---

### Updated Version (Now)

**Model Configuration:**
```python
BONITO_MODELS = [
    "BatsResearch/bonito",
    "BatsResearch/bonito-v1",
    "alexandreteles/bonito-v1-awq",
    "mistralai/Mistral-7B-Instruct-v0.2",
]
FALLBACK_MODEL = "google/flan-t5-base"
```

**Loading Logic:**
- Tries 4 different Bonito models
- Shows progress for each
- Only falls back if ALL fail
- Better error handling
- Supports different architectures

**Output:**
```
[*] Attempting to load Bonito model...
[*] Trying: BatsResearch/bonito
[!] Could not load...
[*] Trying: BatsResearch/bonito-v1
[!] Could not load...
[*] Trying: alexandreteles/bonito-v1-awq
[✓] Successfully loaded Bonito model!
```

---

## 📊 Side-by-Side Comparison

| Aspect | Previous | Updated |
|--------|----------|---------|
| **Models Tried** | 1 | 4 variants |
| **Progress Info** | Minimal | Detailed |
| **Error Messages** | Basic | Comprehensive |
| **Architecture Support** | T5 only | T5 + Mistral |
| **Fallback Timing** | Immediate | After all attempts |
| **User Feedback** | Low | High |
| **Success Rate** | Lower | Higher |

---

## ✅ What's Better Now

1. **Higher Success Rate:** Tries 4 models instead of 1
2. **Better Feedback:** Shows what's happening
3. **More Robust:** Handles different model types
4. **Clearer Messages:** Explains each step
5. **Smarter Fallback:** Only after all attempts fail

---

## 🎯 Quick Reference

### Install:
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Run:
```bash
python src/extract_text.py
python src/preprocess.py
python src/bonito_qa_only.py
```

### Check Output:
- `output/bonito_dataset/bonito_qa_pairs.json`

---

**Everything else stays the same - just better model loading!** 🚀
