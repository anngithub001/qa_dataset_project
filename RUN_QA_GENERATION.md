# How to Run QA Generation

Complete step-by-step guide to generate QA pairs.

## 📋 Prerequisites

### Step 1: Activate Virtual Environment
```bash
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt.

### Step 2: Install Dependencies (if not already installed)
```bash
pip install scikit-learn numpy sentence-transformers
```

---

## 🚀 Running QA Generation

### Option A: Generate Total Number of QA Pairs (Recommended)

#### Generate 1000 QA Pairs:
```bash
python src/bonito_qa_improved.py --total 1000
```

#### Generate 2000 QA Pairs:
```bash
python src/bonito_qa_improved.py --total 2000
```

#### Generate 5000 QA Pairs:
```bash
python src/bonito_qa_improved.py --total 5000
```

### Option B: Generate Pairs Per Context

#### Generate 5 QA Pairs Per Context:
```bash
python src/bonito_qa_improved.py --pairs 5
```

#### Generate 10 QA Pairs Per Context:
```bash
python src/bonito_qa_improved.py --pairs 10
```

### Option C: Use Default (3 pairs per context)
```bash
python src/bonito_qa_improved.py
```

---

## 📝 Complete Example Workflow

### 1. Make sure you have contexts:
```bash
# Check if contexts exist
python -c "import json; ctx = json.load(open('output/contexts/contexts.json', encoding='utf-8')); print(f'Contexts: {len(ctx)}')"
```

If you don't have contexts, run preprocessing first:
```bash
python src/preprocess_improved.py
```

### 2. Run QA Generation:
```bash
# Example: Generate 1000 QA pairs
python src/bonito_qa_improved.py --total 1000
```

### 3. Wait for completion:
The script will:
- Load contexts
- Load models
- Generate QA pairs
- Verify answers
- Save results

### 4. Check output:
Results saved to: `output/bonito_dataset/bonito_qa_pairs_improved.json`

---

## 🎯 Quick Start Commands

### For 1000 QA Pairs:
```bash
venv\Scripts\activate
python src/bonito_qa_improved.py --total 1000
```

### For 2000 QA Pairs:
```bash
venv\Scripts\activate
python src/bonito_qa_improved.py --total 2000
```

### For 5000 QA Pairs:
```bash
venv\Scripts\activate
python src/bonito_qa_improved.py --total 5000
```

---

## 📊 What You'll See

```
[*] Loading contexts...
[✓] Loaded 189 contexts

============================================================
TARGET: Generate 1000 total QA pairs
Contexts available: 189
Calculated: 8 QA pairs per context
Expected result: ~1512 pairs (before filtering)
============================================================

[*] Attempting to load Bonito model...
[✓] Loaded fallback model: google/flan-t5-base
[*] Loading verification model: all-MiniLM-L6-v2
[✓] Verification model loaded

[ℹ] Using QA model: google/flan-t5-base
[ℹ] Answer verification: Enabled
[ℹ] QA pairs per context: 8
[ℹ] Total contexts: 189
[ℹ] Expected total QA pairs: ~1512 (before filtering)
[ℹ] Target after filtering: ~1058 (estimated)

[*] Generating QA instruction-response pairs...
============================================================
[✓] Generated 50 pairs from 10/189 contexts
[✓] Generated 100 pairs from 20/189 contexts
...
[✓] Generated 1000 pairs from 189/189 contexts

[*] Saving results...

============================================================
IMPROVED BONITO QA GENERATION COMPLETE
============================================================
[✓] Model used: google/flan-t5-base
[✓] QA pairs per context: 8
[✓] Answer verification: Enabled
[✓] Generated 1000 instruction-response pairs
[✓] Quality scores: Min=0.650, Max=0.950, Avg=0.823
[✓] Stats: 1000 verified, 400 rejected, 112 duplicates
[✓] Success rate: 72.5%
[✓] Saved to: output/bonito_dataset/bonito_qa_pairs_improved.json
============================================================
```

---

## ⚠️ Troubleshooting

### Error: "No contexts found"
**Solution:** Run preprocessing first:
```bash
python src/preprocess_improved.py
```

### Error: "ModuleNotFoundError"
**Solution:** Install dependencies:
```bash
pip install scikit-learn numpy sentence-transformers
```

### Error: "Could not load semantic model"
**Solution:** The script will fall back to non-semantic chunking. This is OK!

### Takes too long?
**Solution:** 
- Use smaller number: `--total 500` instead of `--total 5000`
- Or use `--pairs 3` instead of `--pairs 10`

---

## 📁 Output Location

Results are saved to:
```
output/bonito_dataset/bonito_qa_pairs_improved.json
```

You can check the file:
```bash
python -c "import json; data = json.load(open('output/bonito_dataset/bonito_qa_pairs_improved.json', encoding='utf-8')); print(f'Total QA pairs: {data[\"metadata\"][\"total_pairs\"]}')"
```

---

## ✅ That's It!

You're done! Your QA pairs are ready to use! 🎉
