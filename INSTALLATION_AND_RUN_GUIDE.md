# 📦 Installation & Run Guide - Updated Bonito Implementation

## 🔧 Libraries & Frameworks to Install

### Step 1: Install Python Dependencies

```bash
# Activate virtual environment first
venv\Scripts\activate

# Install all required packages
pip install -r requirements.txt
```

### Required Libraries (from requirements.txt):

1. **unstructured[pdf]** - PDF text extraction
2. **transformers>=4.30.0** - Hugging Face transformers (for models)
3. **torch>=2.0.0** - PyTorch (model backend)
4. **sentencepiece** - Tokenization
5. **spacy** - NLP (sentence segmentation, POS tagging)
6. **tiktoken** - Token counting (GPT-4 tokenizer)
7. **tqdm** - Progress bars
8. **accelerate** - Model acceleration
9. **sentence-transformers** - Embeddings (if using semantic features)

### Step 2: Install spaCy Model

```bash
python -m spacy download en_core_web_sm
```

**This downloads the English language model (~40MB)**

---

## 🚀 How to Run

### Complete Pipeline (3 Steps)

#### Step 1: Extract Text from PDFs
```bash
python src/extract_text.py
```
**Output:** `output/extracted_text/*.txt`

#### Step 2: Preprocess and Create Contexts
```bash
python src/preprocess.py
```
**Output:** `output/contexts/contexts.json`

#### Step 3: Generate Instruction-Response Pairs

**Option A: QA-Only (Recommended)**
```bash
python src/bonito_qa_only.py
```
**Output:** `output/bonito_dataset/bonito_qa_pairs.json`

**Option B: Full Bonito (All Task Types)**
```bash
python src/bonito_framework.py
```
**Output:** `output/bonito_dataset/bonito_instruction_pairs.json`

---

## 📊 Differences: Updated vs Previous Version

### Previous Version (What You Used Before)

**Model Loading:**
- Tried only: `BatsResearch/bonito`
- Single attempt
- Immediate fallback to `google/flan-t5-base`
- No progress messages

**Features:**
- Basic error handling
- Simple fallback
- Limited model options

---

### Updated Version (Current)

**Model Loading:**
- Tries **4 different Bonito model variants**:
  1. `BatsResearch/bonito` (Official)
  2. `BatsResearch/bonito-v1` (Version 1)
  3. `alexandreteles/bonito-v1-awq` (Quantized)
  4. `mistralai/Mistral-7B-Instruct-v0.2` (Base architecture)
- Shows progress for each attempt
- Detailed error messages
- Only falls back if ALL Bonito models fail

**Features:**
- ✅ Multiple model variants
- ✅ Better error handling
- ✅ Progress messages
- ✅ Support for different architectures (T5 and Mistral)
- ✅ Graceful fallback system
- ✅ Clear status messages

---

## 🔍 Detailed Comparison

| Feature | Previous Version | Updated Version |
|---------|-----------------|----------------|
| **Model Attempts** | 1 (BatsResearch/bonito) | 4 (Multiple variants) |
| **Progress Messages** | Basic | Detailed for each attempt |
| **Error Handling** | Simple | Comprehensive |
| **Architecture Support** | T5 only | T5 + Mistral |
| **Fallback Strategy** | Immediate | After all attempts |
| **User Feedback** | Minimal | Clear status messages |
| **Model Detection** | Single try | Sequential attempts |

---

## 📝 What You'll See When Running

### Previous Version Output:
```
[*] Loading model...
[!] Could not load Bonito model: ...
[*] Using fallback: google/flan-t5-base
[✓] Loaded fallback model
```

### Updated Version Output:
```
[*] Attempting to load Bonito model...
[*] Trying: BatsResearch/bonito
[!] Could not load BatsResearch/bonito: Model not found
[*] Trying: BatsResearch/bonito-v1
[!] Could not load BatsResearch/bonito-v1: Model not found
[*] Trying: alexandreteles/bonito-v1-awq
[✓] Successfully loaded Bonito model: alexandreteles/bonito-v1-awq
```

**OR if all fail:**
```
[*] Trying: [all 4 models]
[!] Could not load any Bonito model
[*] Using fallback model: google/flan-t5-base
[*] Note: Fallback uses Bonito methodology but not the official Bonito model
[✓] Loaded fallback model: google/flan-t5-base
```

---

## 🎯 Key Improvements

### 1. Better Model Detection
- Tries multiple Bonito variants
- Higher chance of finding a working Bonito model
- More options if one fails

### 2. Better User Experience
- Clear progress messages
- Shows which models are being tried
- Explains what's happening at each step

### 3. Better Error Handling
- Catches errors for each model
- Continues trying other options
- Only gives up after all attempts

### 4. Architecture Flexibility
- Supports T5-based models (Seq2Seq)
- Supports Mistral-based models (CausalLM)
- Handles different model types automatically

---

## ⚡ Quick Start

### First Time Setup:
```bash
# 1. Activate environment
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install spaCy model
python -m spacy download en_core_web_sm
```

### Run Pipeline:
```bash
# Extract text
python src/extract_text.py

# Preprocess
python src/preprocess.py

# Generate (Updated version)
python src/bonito_qa_only.py
```

---

## 🔄 Migration from Previous Version

**No changes needed to your workflow!**

The updated version:
- ✅ Uses same input files
- ✅ Produces same output format
- ✅ Same command to run
- ✅ Just better model loading

**You can run it the same way, but now it will:**
- Try harder to find Bonito model
- Show you what's happening
- Give you better feedback

---

## 📋 Summary

### Libraries to Install:
- All listed in `requirements.txt`
- Plus spaCy English model

### How to Run:
- Same 3-step process
- Same commands
- Better model detection

### What's Different:
- **Previous:** Tried 1 Bonito model → immediate fallback
- **Updated:** Tries 4 Bonito variants → fallback only if all fail
- **Better:** Progress messages, error handling, architecture support

**The updated version is more robust and gives you better chances of using the actual Bonito model!** 🚀
