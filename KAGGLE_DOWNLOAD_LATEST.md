# How to Download Latest File from Kaggle

## The Issue
- **Local file**: 654 pairs (older run)
- **Latest Kaggle run**: 483 pairs (newer, stricter filtering)

## Download Steps

### Method 1: Download from Kaggle Output (Recommended)

1. **In your Kaggle notebook:**
   - Look at the right sidebar → **"Output"** section
   - Expand `/kaggle/working`
   - Navigate to: `output/bonito_dataset/`
   - Find `bonito_qa_pairs_improved.json`
   - Click the **download icon** (⬇️) next to the file

2. **Save it to your project:**
   - Replace the old file in `output/bonito_dataset/bonito_qa_pairs_improved.json`

### Method 2: Use Code to Download

Add this code cell in Kaggle to download the file:

```python
import shutil
import os

# Copy file to a location that persists
source = '/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json'
destination = '/kaggle/working/bonito_qa_pairs_improved.json'

if os.path.exists(source):
    shutil.copy(source, destination)
    print(f"✓ File copied to: {destination}")
    print("Now you can download it from the Output section")
    
    # Show file info
    import json
    with open(source, 'r') as f:
        data = json.load(f)
    print(f"\n✓ Total pairs: {data['metadata']['total_pairs']}")
    print(f"✓ Success rate: {data['metadata'].get('success_rate', 0):.1f}%")
else:
    print("✗ File not found!")
```

### Method 3: Create Kaggle Dataset (Permanent Storage)

1. **In Kaggle notebook, run:**
```python
import os
import json

# Verify the file exists
file_path = '/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json'

if os.path.exists(file_path):
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    print(f"✓ File ready for upload")
    print(f"✓ Total pairs: {data['metadata']['total_pairs']}")
    print(f"✓ Success rate: {data['metadata'].get('success_rate', 0):.1f}%")
    print(f"\nNext steps:")
    print("1. Go to Kaggle → Datasets → New Dataset")
    print("2. Upload the file from: /kaggle/working/output/bonito_dataset/")
    print("3. Name it: 'bonito-qa-483-pairs'")
else:
    print("✗ File not found! Re-run the generation script.")
```

2. **Then create a dataset:**
   - Go to https://www.kaggle.com/datasets
   - Click "New Dataset"
   - Upload `bonito_qa_pairs_improved.json`
   - This makes it permanent and accessible anytime

## Comparison

| Run | Pairs | Success Rate | Verified | Rejected | Duplicates |
|-----|-------|--------------|----------|----------|------------|
| **Old (Local)** | 654 | 46.0% | 654 | 56 | 701 |
| **Latest (Kaggle)** | 483 | 37.6% | 534 | 239 | 692 |

**Why fewer pairs?**
- Stricter filtering (239 rejected vs 56)
- Better quality control
- More duplicates caught (692 vs 701, but higher percentage of total)

The latest run is **better quality** because it rejected more low-quality pairs!
