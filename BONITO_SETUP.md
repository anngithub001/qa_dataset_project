# 🚀 Bonito Framework Setup & Usage

## 📦 Installation

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Install spaCy Model
```bash
python -m spacy download en_core_web_sm
```

### Step 3: Verify Bonito Model Access
The script will automatically try to load the official Bonito model from Hugging Face:
- Primary: `BatsResearch/bonito`
- Fallback: `google/flan-t5-base` (if Bonito model not available)

**Note:** If the official Bonito model is not publicly available, the script will automatically use the fallback model which follows Bonito methodology.

---

## 🔄 Usage

### Option 1: Full Bonito Framework (All Task Types)

Generates instruction-response pairs for multiple task types:
- Extractive Question Answering
- Yes-No Question Answering
- Natural Language Inference

```bash
python src/bonito_framework.py
```

**Output:** `output/bonito_dataset/bonito_instruction_pairs.json`

### Option 2: QA-Only Bonito Framework

Generates only extractive QA pairs (faster, simpler):

```bash
python src/bonito_qa_only.py
```

**Output:** `output/bonito_dataset/bonito_qa_pairs.json`

---

## 📊 Complete Pipeline

```bash
# Step 1: Extract text from PDFs
python src/extract_text.py

# Step 2: Preprocess and create contexts
python src/preprocess.py

# Step 3: Generate using Bonito framework
python src/bonito_framework.py
# OR
python src/bonito_qa_only.py
```

---

## 📝 Output Format

### Bonito Framework Output:
```json
[
  {
    "id": "0_exqa",
    "source_pdf": "sample.pdf",
    "task_type": "exqa",
    "task_name": "extractive question answering",
    "input": "Context text from PDF...",
    "instruction": "What is digital phenotyping?",
    "response": "Digital phenotyping involves using data...",
    "metadata": {
      "original_context_id": 0,
      "task_category": "exqa"
    }
  }
]
```

### Key Features:
- ✅ Instruction-tuning ready format
- ✅ Multiple task types
- ✅ Bonito meta-template methodology
- ✅ Standard format compatible with fine-tuning frameworks

---

## 🔧 Configuration

Edit `src/bonito_framework.py` or `src/bonito_qa_only.py` to adjust:

```python
# Model selection
BONITO_MODEL = "BatsResearch/bonito"  # Official model
FALLBACK_MODEL = "google/flan-t5-base"  # Fallback

# Generation parameters
MAX_NEW_TOKENS = 128  # Max tokens per generation
DEVICE = -1  # CPU: -1, GPU: 0
```

---

## 🐛 Troubleshooting

### Issue: "Could not load Bonito model"
**Solution:** The script will automatically use the fallback model (`google/flan-t5-base`) which follows Bonito methodology.

### Issue: "Out of memory"
**Solutions:**
- Use CPU: `DEVICE = -1`
- Reduce `MAX_NEW_TOKENS` to 64
- Process fewer contexts at a time

### Issue: "Model not found"
**Solution:** The script includes automatic fallback. If both models fail, check your internet connection for model downloads.

---

## 📈 Performance

- **CPU Mode:** ~1-3 seconds per context
- **GPU Mode:** ~0.1-0.5 seconds per context
- **Full Bonito (3 task types):** ~3x more pairs than QA-only

---

## 🎯 What Makes This "Bonito Framework"?

1. **Meta-Templates:** Uses Bonito's structured template approach
2. **Conditional Task Generation:** Generates tasks based on text + task attributes
3. **Multiple Task Types:** Supports QA, Yes-No, and NLI
4. **Instruction-Response Format:** Standard format for instruction-tuning
5. **Official Model Support:** Attempts to use official Bonito model

---

## 📚 References

- Bonito Paper: [arXiv:2402.18334](https://arxiv.org/abs/2402.18334)
- Bonito Repository: [BatsResearch/bonito](https://github.com/BatsResearch/bonito)
- Hugging Face: [BatsResearch/bonito](https://huggingface.co/BatsResearch/bonito)

---

**Ready to generate instruction-tuning datasets! 🚀**
