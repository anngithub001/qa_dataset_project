# Complete Kaggle Notebook Workflow

## 📋 Step-by-Step Process

### Step 1: Copy Files to Kaggle
Copy these files to your Kaggle notebook:
- `src/preprocess_improved.py`
- `src/bonito_qa_improved.py`
- `src/extract_text.py` (if you need to extract PDFs in Kaggle)

---

### Step 2: Upload Your Data

**Option A: PDFs are already extracted (text files exist)**
- Upload your `.txt` files to Kaggle dataset
- Place them in `/kaggle/input/your-dataset/output/extracted_text/`

**Option B: Need to extract from PDFs**
- Upload PDFs to Kaggle dataset
- Run `extract_text.py` first

---

### Step 3: Run Preprocessing (REQUIRED FIRST!)

**Why?** 
- `bonito_qa_improved.py` needs `output/contexts/contexts.json`
- This file is created by `preprocess_improved.py`

**In Kaggle Notebook:**

```python
# Cell 1: Setup directories
import os
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
os.makedirs('/kaggle/working/output/contexts', exist_ok=True)
os.makedirs('/kaggle/working/output/bonito_dataset', exist_ok=True)

# If you uploaded extracted text files, copy them:
import shutil
# Copy from dataset to working directory
# shutil.copytree('/kaggle/input/your-dataset/output/extracted_text', 
#                 '/kaggle/working/output/extracted_text', dirs_exist_ok=True)
```

```python
# Cell 2: Run preprocessing
!python /kaggle/working/src/preprocess_improved.py
```

**Expected Output:**
```
============================================================
IMPROVED PREPROCESSING WITH SEMANTIC CHUNKING
============================================================
[*] Processing: sample_2.txt
[*] Processing: sample2.txt
[*] Processing: sample3.txt
============================================================
[✓] Contexts generated: 150
[✓] Semantic chunking: Enabled
[✓] Adaptive chunking: Enabled
[✓] Cross-chunk linking: Enabled
[✓] Saved to output/contexts/contexts.json
============================================================
```

**Verify it worked:**
```python
# Cell 3: Verify contexts created
import json
with open('/kaggle/working/output/contexts/contexts.json', 'r') as f:
    contexts = json.load(f)
print(f"✓ Contexts created: {len(contexts)}")
print(f"✓ First context preview: {contexts[0]['context'][:100]}...")
```

---

### Step 4: Enable GPU and Run QA Generation

**Important:** Enable GPU before running!

```python
# Cell 4: Enable GPU in bonito_qa_improved.py
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Change DEVICE = -1 to DEVICE = 0 for GPU
content = content.replace('DEVICE = -1', 'DEVICE = 0')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ GPU enabled!")
```

```python
# Cell 5: Run QA generation
!python /kaggle/working/src/bonito_qa_improved.py --total 1000
```

**Expected Output:**
```
[*] Loading contexts...
[✓] Loaded 150 contexts
[*] Attempting to load Bonito model...
[✓] Loaded fallback model: google/flan-t5-base
[*] Loading embedding model: all-MiniLM-L6-v2
[✓] Embedding model loaded
[ℹ] Using QA model: google/flan-t5-base
[ℹ] Answer verification: Enabled
[ℹ] Semantic deduplication: Enabled
[ℹ] QA pairs per context: 7
[*] Generating QA instruction-response pairs...
[✓] Generated 1000 pairs from 150/150 contexts
[✓] Generated 1000 instruction-response pairs
[✓] Success rate: 71.4%
[✓] Saved to: output/bonito_dataset/bonito_qa_pairs_improved.json
```

---

## 🎯 Complete Kaggle Notebook Template

Copy this entire template into your Kaggle notebook:

```python
# ============================================
# CELL 1: Setup and Copy Files
# ============================================
import os
import shutil

# Create directories
os.makedirs('/kaggle/working/src', exist_ok=True)
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
os.makedirs('/kaggle/working/output/contexts', exist_ok=True)
os.makedirs('/kaggle/working/output/bonito_dataset', exist_ok=True)

# TODO: Copy your Python files here
# Method 1: If uploaded as dataset
# shutil.copy('/kaggle/input/your-dataset/src/preprocess_improved.py', 
#             '/kaggle/working/src/preprocess_improved.py')
# shutil.copy('/kaggle/input/your-dataset/src/bonito_qa_improved.py', 
#             '/kaggle/working/src/bonito_qa_improved.py')

# Method 2: Or paste code directly (see next cells)

print("✓ Setup complete!")
```

```python
# ============================================
# CELL 2: Copy Extracted Text Files (if needed)
# ============================================
# If you have extracted text files in your dataset:
# shutil.copytree('/kaggle/input/your-dataset/output/extracted_text',
#                 '/kaggle/working/output/extracted_text', dirs_exist_ok=True)

# Or if you need to extract from PDFs first:
# !python /kaggle/working/src/extract_text.py

print("✓ Text files ready!")
```

```python
# ============================================
# CELL 3: Run Preprocessing (REQUIRED!)
# ============================================
!python /kaggle/working/src/preprocess_improved.py

# Verify
import json
with open('/kaggle/working/output/contexts/contexts.json', 'r') as f:
    contexts = json.load(f)
print(f"\n✓ Contexts created: {len(contexts)}")
```

```python
# ============================================
# CELL 4: Enable GPU
# ============================================
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

content = content.replace('DEVICE = -1', 'DEVICE = 0')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ GPU enabled!")
```

```python
# ============================================
# CELL 5: Run QA Generation
# ============================================
!python /kaggle/working/src/bonito_qa_improved.py --total 1000
```

```python
# ============================================
# CELL 6: Check Results
# ============================================
import json

with open('/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json', 'r') as f:
    data = json.load(f)

print(f"✓ Total QA pairs: {data['metadata']['total_pairs']}")
print(f"✓ Stats: {data['metadata']['stats']}")
print(f"\n✓ First QA pair:")
print(f"  Question: {data['data'][0]['instruction']}")
print(f"  Answer: {data['data'][0]['response']}")
```

---

## ⚠️ Important Notes

### 1. **Preprocessing MUST run first**
- `bonito_qa_improved.py` reads from `output/contexts/contexts.json`
- This file is created by `preprocess_improved.py`
- **Without preprocessing, QA generation will fail!**

### 2. **Order matters:**
```
1. Extract text (if needed) → extract_text.py
2. Preprocess → preprocess_improved.py  ← REQUIRED!
3. Generate QA → bonito_qa_improved.py
```

### 3. **Enable GPU before QA generation**
- Change `DEVICE = -1` to `DEVICE = 0`
- Much faster with GPU!

### 4. **Check if contexts exist:**
```python
import os
if os.path.exists('/kaggle/working/output/contexts/contexts.json'):
    print("✓ Contexts file exists - ready for QA generation!")
else:
    print("✗ Run preprocessing first!")
```

---

## 🔄 Quick Workflow Summary

```python
# 1. Setup
os.makedirs('/kaggle/working/src', exist_ok=True)
# Copy files...

# 2. Preprocess (REQUIRED!)
!python /kaggle/working/src/preprocess_improved.py

# 3. Enable GPU
# (Edit bonito_qa_improved.py: DEVICE = 0)

# 4. Generate QA
!python /kaggle/working/src/bonito_qa_improved.py --total 1000

# 5. Check results
# (Read output file)
```

---

## ✅ Verification Checklist

Before running QA generation, verify:

- [ ] `preprocess_improved.py` is copied to `/kaggle/working/src/`
- [ ] `bonito_qa_improved.py` is copied to `/kaggle/working/src/`
- [ ] Extracted text files are in `/kaggle/working/output/extracted_text/`
- [ ] Preprocessing has run successfully
- [ ] `output/contexts/contexts.json` exists and has contexts
- [ ] GPU is enabled (`DEVICE = 0`)
- [ ] Kaggle notebook has GPU accelerator enabled

---

## 🚨 Common Issues

### Issue: "FileNotFoundError: contexts.json"
**Solution:** Run preprocessing first!

### Issue: "No contexts found!"
**Solution:** Check that extracted text files exist and preprocessing ran successfully.

### Issue: "Still running on CPU"
**Solution:** Make sure you changed `DEVICE = -1` to `DEVICE = 0` AND Kaggle notebook has GPU enabled.

### Issue: "Module not found"
**Solution:** Install dependencies:
```python
!pip install sentence-transformers scikit-learn transformers
```
