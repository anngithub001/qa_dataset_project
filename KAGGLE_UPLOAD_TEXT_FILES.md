# How to Upload Text Files to Kaggle

## Current Status
✗ No text files found in `/kaggle/working/output/extracted_text/`

---

## Option 1: Upload Text Files as Dataset (Recommended)

### Step 1: Create a Dataset with Text Files

1. Go to **Kaggle → Datasets → New Dataset**
2. Upload your `.txt` files from your local `output/extracted_text/` folder:
   - `sample_2.txt`
   - `sample2.txt`
   - `sample3.txt`
   - (or whatever text files you have)
3. Create the dataset

### Step 2: Add Dataset to Your Notebook

1. In your Kaggle notebook, click **"+ Add data"**
2. Search for your dataset and add it
3. Files will be in `/kaggle/input/your-dataset-name/`

### Step 3: Copy Files to Working Directory

```python
# Copy text files from dataset to working directory
import os
import shutil

# Create directory
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)

# Copy files (replace 'your-dataset-name' with your actual dataset name)
dataset_path = '/kaggle/input/your-dataset-name'  # Change this!

# If files are directly in dataset root
if os.path.exists(dataset_path):
    for file in os.listdir(dataset_path):
        if file.endswith('.txt'):
            shutil.copy(
                os.path.join(dataset_path, file),
                '/kaggle/working/output/extracted_text/'
            )
            print(f"✓ Copied {file}")

# Or if files are in a subdirectory
# dataset_text_dir = '/kaggle/input/your-dataset-name/output/extracted_text'
# if os.path.exists(dataset_text_dir):
#     shutil.copytree(dataset_text_dir, 
#                     '/kaggle/working/output/extracted_text', 
#                     dirs_exist_ok=True)
#     print("✓ Copied all text files")

# Verify
files = os.listdir('/kaggle/working/output/extracted_text')
txt_files = [f for f in files if f.endswith('.txt')]
print(f"\n✓ Found {len(txt_files)} text files: {txt_files}")
```

---

## Option 2: Upload Text Files Directly in Notebook

### Step 1: Create Directory

```python
import os
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
print("✓ Directory created")
```

### Step 2: Upload Files Using Kaggle's Upload Feature

1. In Kaggle notebook, click **"Output"** tab on the right
2. Navigate to `/kaggle/working/output/extracted_text/`
3. Click **"Upload"** button
4. Select your `.txt` files from your local computer
5. Wait for upload to complete

### Step 3: Verify Files

```python
# Verify files uploaded
import os
files = os.listdir('/kaggle/working/output/extracted_text')
txt_files = [f for f in files if f.endswith('.txt')]
print(f"✓ Found {len(txt_files)} text files: {txt_files}")
```

---

## Option 3: Copy from Local Project (If You Have Access)

If you can access your local files, you can copy them directly:

```python
# If you have the text files in your local project
# You can read them and write to Kaggle

# Example: Read from local and write to Kaggle
# (This requires you to paste the file content)

# For each file, create it:
with open('/kaggle/working/output/extracted_text/sample_2.txt', 'w', encoding='utf-8') as f:
    f.write('''[PASTE CONTENT OF sample_2.txt HERE]''')

with open('/kaggle/working/output/extracted_text/sample2.txt', 'w', encoding='utf-8') as f:
    f.write('''[PASTE CONTENT OF sample2.txt HERE]''')

with open('/kaggle/working/output/extracted_text/sample3.txt', 'w', encoding='utf-8') as f:
    f.write('''[PASTE CONTENT OF sample3.txt HERE]''')

print("✓ Text files created")
```

---

## Option 4: Extract from PDFs (If You Have PDFs Instead)

If you have PDFs instead of text files:

### Step 1: Upload PDFs as Dataset

1. Create a Kaggle dataset with your PDFs
2. Add dataset to notebook

### Step 2: Copy extract_text.py to Kaggle

```python
# Create extract_text.py (copy from your local project)
with open('/kaggle/working/src/extract_text.py', 'w', encoding='utf-8') as f:
    f.write('''[PASTE COMPLETE extract_text.py CODE HERE]''')
```

### Step 3: Run Extraction

```python
# Extract text from PDFs
!python /kaggle/working/src/extract_text.py
```

---

## ✅ Quick Setup Script

Here's a complete script to set up everything:

```python
# Complete setup: Create directory and check
import os
import shutil

# 1. Create directory
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
print("✓ Directory created")

# 2. Check if files exist in dataset (if you uploaded as dataset)
# Replace 'your-dataset-name' with your actual dataset name
dataset_name = 'your-dataset-name'  # CHANGE THIS!
dataset_path = f'/kaggle/input/{dataset_name}'

if os.path.exists(dataset_path):
    print(f"\n[*] Found dataset: {dataset_name}")
    
    # Look for text files in dataset
    txt_files_found = []
    for root, dirs, files in os.walk(dataset_path):
        for file in files:
            if file.endswith('.txt'):
                src = os.path.join(root, file)
                dst = '/kaggle/working/output/extracted_text/' + file
                shutil.copy(src, dst)
                txt_files_found.append(file)
                print(f"  ✓ Copied {file}")
    
    if txt_files_found:
        print(f"\n✓ Successfully copied {len(txt_files_found)} text files")
    else:
        print("\n⚠️  No .txt files found in dataset")
        print("   Please upload .txt files to your dataset")
else:
    print(f"\n⚠️  Dataset '{dataset_name}' not found")
    print("   Please:")
    print("   1. Upload .txt files as a dataset, OR")
    print("   2. Use Kaggle's upload feature in Output tab")

# 3. Verify final result
print("\n[*] Checking working directory...")
files = os.listdir('/kaggle/working/output/extracted_text')
txt_files = [f for f in files if f.endswith('.txt')]
if txt_files:
    print(f"✓ Ready! Found {len(txt_files)} text files:")
    for f in txt_files:
        size = os.path.getsize(f'/kaggle/working/output/extracted_text/{f}')
        print(f"  - {f} ({size/1024:.1f} KB)")
else:
    print("✗ No text files found!")
    print("   You need to upload .txt files first")
```

---

## 🎯 Recommended Workflow

1. **Easiest:** Upload text files as a Kaggle dataset
2. Add dataset to your notebook
3. Copy files to working directory using the script above
4. Run preprocessing

---

## 📝 Next Steps After Uploading

Once text files are uploaded:

```python
# 1. Verify files
import os
files = os.listdir('/kaggle/working/output/extracted_text')
txt_files = [f for f in files if f.endswith('.txt')]
print(f"✓ Found {len(txt_files)} text files")

# 2. Run preprocessing
!python /kaggle/working/src/preprocess_improved.py

# 3. Enable GPU and generate QA
# (Continue with previous steps)
```
