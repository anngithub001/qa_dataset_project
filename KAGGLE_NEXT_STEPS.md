# Next Steps in Kaggle - Files Are Ready!

## ✅ Current Status
Both files exist:
- ✓ `preprocess_improved.py` 
- ✓ `bonito_qa_improved.py`

---

## 📋 Step-by-Step: What to Do Next

### Step 1: Make Sure You Have Extracted Text Files

**Check if you have text files:**
```python
# Check if extracted text files exist
import os
text_dir = '/kaggle/working/output/extracted_text'
if os.path.exists(text_dir):
    files = os.listdir(text_dir)
    txt_files = [f for f in files if f.endswith('.txt')]
    print(f"✓ Found {len(txt_files)} text files: {txt_files}")
else:
    print("✗ No extracted_text directory found!")
    print("  You need to either:")
    print("  1. Upload .txt files to /kaggle/working/output/extracted_text/")
    print("  2. Or run extract_text.py first if you have PDFs")
```

**If you don't have text files:**
- Upload your `.txt` files to `/kaggle/working/output/extracted_text/`
- Or if you have PDFs, upload them and run `extract_text.py` first

---

### Step 2: Run Preprocessing

```python
# Run preprocessing to create contexts
!python /kaggle/working/src/preprocess_improved.py
```

**Expected output:**
```
[*] Loading NLP tools...
[*] Loading semantic model for chunking...
[✓] Semantic model loaded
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

---

### Step 3: Verify Contexts Were Created

```python
# Verify contexts file exists
import json
import os

contexts_file = '/kaggle/working/output/contexts/contexts.json'
if os.path.exists(contexts_file):
    with open(contexts_file, 'r') as f:
        contexts = json.load(f)
    print(f"✓ Contexts file exists!")
    print(f"✓ Number of contexts: {len(contexts)}")
    if len(contexts) > 0:
        print(f"✓ First context preview: {contexts[0]['context'][:100]}...")
else:
    print("✗ Contexts file not found! Run preprocessing first.")
```

---

### Step 4: Enable GPU (Important!)

```python
# Enable GPU in bonito_qa_improved.py
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Check current device setting
if 'DEVICE = -1' in content:
    print("⚠️  GPU is disabled (DEVICE = -1)")
    print("   Changing to GPU (DEVICE = 0)...")
    content = content.replace('DEVICE = -1', 'DEVICE = 0')
    
    with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
        f.write(content)
    print("✓ GPU enabled!")
elif 'DEVICE = 0' in content:
    print("✓ GPU is already enabled!")
else:
    print("⚠️  Could not find DEVICE setting")
```

**Important:** Make sure your Kaggle notebook has GPU accelerator enabled:
- Go to Settings → Accelerator → Select "GPU P100" or "GPU T4 x2"

---

### Step 5: Run QA Generation

```python
# Generate QA pairs
!python /kaggle/working/src/bonito_qa_improved.py --total 1000
```

**Expected output:**
```
[*] Loading contexts...
[✓] Loaded 150 contexts
[*] Attempting to load Bonito model...
[✓] Loaded fallback model: google/flan-t5-base
[*] Loading embedding model: all-MiniLM-L6-v2
[✓] Embedding model loaded (for verification and deduplication)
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

### Step 6: Check Results

```python
# Check generated QA pairs
import json

output_file = '/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json'
if os.path.exists(output_file):
    with open(output_file, 'r') as f:
        data = json.load(f)
    
    print("="*60)
    print("QA GENERATION RESULTS")
    print("="*60)
    print(f"✓ Total QA pairs: {data['metadata']['total_pairs']}")
    print(f"✓ Model used: {data['metadata']['model_used']}")
    print(f"✓ Stats:")
    stats = data['metadata']['stats']
    print(f"  - Total attempted: {stats['total_attempted']}")
    print(f"  - Verified: {stats['verified']}")
    print(f"  - Rejected: {stats['rejected']}")
    print(f"  - Duplicates: {stats['duplicates']}")
    print(f"  - Success rate: {(stats['verified']/stats['total_attempted']*100):.1f}%")
    
    if len(data['data']) > 0:
        print(f"\n✓ Sample QA pair:")
        sample = data['data'][0]
        print(f"  Question: {sample['instruction']}")
        print(f"  Answer: {sample['response']}")
        print(f"  Quality score: {sample['quality_score']}")
else:
    print("✗ Output file not found!")
```

---

## 🚨 Troubleshooting

### Issue: "No such file or directory: 'output/extracted_text'"
**Solution:**
```python
import os
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
# Then upload your .txt files there
```

### Issue: "No contexts found!"
**Solution:** Run preprocessing first (Step 2)

### Issue: "ModuleNotFoundError: No module named 'spacy'"
**Solution:**
```python
!pip install spacy sentence-transformers scikit-learn transformers
!python -m spacy download en_core_web_sm
```

### Issue: Still running on CPU
**Solution:** 
1. Enable GPU in code (Step 4)
2. Make sure Kaggle notebook has GPU accelerator enabled in Settings

---

## ✅ Complete Workflow Summary

```python
# 1. Setup (if needed)
import os
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
# Upload .txt files here

# 2. Preprocess
!python /kaggle/working/src/preprocess_improved.py

# 3. Enable GPU
# (Run Step 4 code above)

# 4. Generate QA
!python /kaggle/working/src/bonito_qa_improved.py --total 1000

# 5. Check results
# (Run Step 6 code above)
```

---

## 🎯 Quick Start (All in One)

If you already have text files uploaded, run this:

```python
# Complete workflow
import os
import json

# 1. Create directories
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
os.makedirs('/kaggle/working/output/contexts', exist_ok=True)
os.makedirs('/kaggle/working/output/bonito_dataset', exist_ok=True)

# 2. Enable GPU
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()
content = content.replace('DEVICE = -1', 'DEVICE = 0')
with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)
print("✓ GPU enabled")

# 3. Run preprocessing
print("\n[*] Running preprocessing...")
!python /kaggle/working/src/preprocess_improved.py

# 4. Verify contexts
if os.path.exists('/kaggle/working/output/contexts/contexts.json'):
    with open('/kaggle/working/output/contexts/contexts.json', 'r') as f:
        contexts = json.load(f)
    print(f"\n✓ Contexts ready: {len(contexts)}")
    
    # 5. Generate QA
    print("\n[*] Generating QA pairs...")
    !python /kaggle/working/src/bonito_qa_improved.py --total 1000
    
    # 6. Check results
    if os.path.exists('/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json'):
        with open('/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json', 'r') as f:
            data = json.load(f)
        print(f"\n✓ QA pairs generated: {data['metadata']['total_pairs']}")
else:
    print("✗ No contexts found! Check extracted text files.")
```
