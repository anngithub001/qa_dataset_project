# How to Use Updated Code in Kaggle Notebook

## Method 1: Copy Code Directly into Kaggle Notebook (Easiest)

### Step 1: Create a new code cell in Kaggle
- Click "+ Code" in your Kaggle notebook

### Step 2: Copy the entire updated file
- Open `src/bonito_qa_improved.py` from your local project
- Copy ALL the code (Ctrl+A, Ctrl+C)

### Step 3: Paste and save in Kaggle
- Paste into a new cell in Kaggle
- Save the file:
```python
# In Kaggle notebook, create the file
with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write('''[PASTE ENTIRE CODE HERE]''')
```

### Step 4: Do the same for preprocess_improved.py
- Copy `src/preprocess_improved.py` 
- Save it the same way

---

## Method 2: Upload as Dataset (Recommended for Multiple Files)

### Step 1: Prepare files locally
- Make sure `src/bonito_qa_improved.py` and `src/preprocess_improved.py` are updated

### Step 2: Create/Update Kaggle Dataset
1. Go to Kaggle → Datasets → New Dataset
2. Upload both Python files
3. Create new version or update existing dataset

### Step 3: Add dataset to your notebook
- In your notebook, click "+ Add data"
- Select your dataset
- Files will be in `/kaggle/input/your-dataset-name/`

### Step 4: Copy files to working directory
```python
import os
import shutil

# Create src directory
os.makedirs('/kaggle/working/src', exist_ok=True)

# Copy files from dataset to working directory
shutil.copy('/kaggle/input/your-dataset-name/src/bonito_qa_improved.py', 
            '/kaggle/working/src/bonito_qa_improved.py')
shutil.copy('/kaggle/input/your-dataset-name/src/preprocess_improved.py', 
            '/kaggle/working/src/preprocess_improved.py')

print("Files copied successfully!")
```

---

## Method 3: Use Git/GitHub (If you have repo)

### Step 1: Push changes to GitHub
```bash
git add src/bonito_qa_improved.py src/preprocess_improved.py
git commit -m "Improved QA generation with semantic deduplication"
git push
```

### Step 2: Clone in Kaggle
```python
# In Kaggle notebook
!git clone https://github.com/your-username/qa_dataset_project.git
!cp -r qa_dataset_project/src /kaggle/working/
```

---

## Quick Setup Cell for Kaggle Notebook

Copy this entire cell to your Kaggle notebook:

```python
# ============================================
# SETUP: Copy updated files to working directory
# ============================================
import os
import shutil

# Create directories
os.makedirs('/kaggle/working/src', exist_ok=True)
os.makedirs('/kaggle/working/output/contexts', exist_ok=True)
os.makedirs('/kaggle/working/output/bonito_dataset', exist_ok=True)

# If you uploaded files as dataset, copy them:
# DATASET_NAME = "your-dataset-name"  # Change this!
# shutil.copy(f'/kaggle/input/{DATASET_NAME}/src/bonito_qa_improved.py', 
#             '/kaggle/working/src/bonito_qa_improved.py')
# shutil.copy(f'/kaggle/input/{DATASET_NAME}/src/preprocess_improved.py', 
#             '/kaggle/working/src/preprocess_improved.py')

print("Setup complete!")
print("Next: Copy the updated Python files manually or via dataset")
```

---

## Important: Enable GPU in Kaggle

**CRITICAL:** Make sure GPU is enabled and DEVICE is set correctly!

In your Kaggle notebook, add this cell BEFORE running the script:

```python
# Enable GPU acceleration
# In bonito_qa_improved.py, change DEVICE = -1 to DEVICE = 0

# Quick fix: Edit the file directly
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Replace CPU with GPU
content = content.replace('DEVICE = -1', 'DEVICE = 0')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("GPU enabled!")
```

---

## Complete Kaggle Notebook Setup

Here's a complete setup cell you can use:

```python
# ============================================
# COMPLETE KAGGLE SETUP
# ============================================
import os
import shutil

print("[*] Setting up directories...")
os.makedirs('/kaggle/working/src', exist_ok=True)
os.makedirs('/kaggle/working/output/contexts', exist_ok=True)
os.makedirs('/kaggle/working/output/bonito_dataset', exist_ok=True)
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)

print("[*] Setup complete!")
print("\n[!] IMPORTANT: Next steps:")
print("1. Copy bonito_qa_improved.py to /kaggle/working/src/")
print("2. Copy preprocess_improved.py to /kaggle/working/src/")
print("3. Enable GPU: Change DEVICE = -1 to DEVICE = 0")
print("4. Run: python /kaggle/working/src/bonito_qa_improved.py --total 1000")
```

---

## Verification Steps

After copying files, verify they're correct:

```python
# Verify files exist
import os
files = [
    '/kaggle/working/src/bonito_qa_improved.py',
    '/kaggle/working/src/preprocess_improved.py'
]

for f in files:
    if os.path.exists(f):
        size = os.path.getsize(f)
        print(f"✓ {f} ({size} bytes)")
    else:
        print(f"✗ {f} NOT FOUND!")

# Check for key improvements
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()
    
checks = {
    'AutoTokenizer': 'T5 tokenizer' in content,
    'USE_SEMANTIC_DEDUPLICATION': 'USE_SEMANTIC_DEDUPLICATION' in content,
    'is_duplicate_question': 'def is_duplicate_question' in content,
    'question_patterns': 'question_patterns = [' in content,
}

print("\nImprovements check:")
for check, result in checks.items():
    status = "✓" if result else "✗"
    print(f"{status} {check}")
```

---

## Recommended Workflow

1. **Method 1 (Easiest)**: Copy-paste code directly into Kaggle cells
2. **Method 2 (Best for updates)**: Upload as dataset, copy to working directory
3. **Always**: Enable GPU (DEVICE = 0) before running
4. **Verify**: Check that improvements are present

---

## Key Changes to Verify

Make sure these are in your Kaggle version:

1. ✅ `from transformers import pipeline, AutoTokenizer` (not tiktoken)
2. ✅ `USE_SEMANTIC_DEDUPLICATION = True`
3. ✅ `DUPLICATE_SIMILARITY_THRESHOLD = 0.85`
4. ✅ `def is_duplicate_question()` function
5. ✅ Improved prompts with examples and constraints
6. ✅ Enhanced quality scoring with semantic checks
7. ✅ `DEVICE = 0` for GPU (change from -1)

---

## Running in Kaggle

After setup, run:

```bash
# In Kaggle notebook cell
!python /kaggle/working/src/bonito_qa_improved.py --total 1000
```

Or if files are in current directory:

```bash
!python src/bonito_qa_improved.py --total 1000
```
