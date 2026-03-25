# How to View Output in Kaggle

## Method 1: View in Notebook (Recommended)

Add a new code cell and run:

```python
import json

# Load and display the output
with open('/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"Total QA pairs: {data['metadata']['total_pairs']}")
print(f"Success rate: {data['metadata']['success_rate']:.1f}%")
print(f"\nFirst 5 QA pairs:\n")
print("=" * 80)

for i, pair in enumerate(data['qa_pairs'][:5], 1):
    print(f"\n[{i}] Question: {pair['question']}")
    print(f"    Answer: {pair['answer']}")
    print(f"    Quality Score: {pair['quality_score']:.3f}")
    print("-" * 80)
```

## Method 2: Download the File

1. In the right sidebar, find the **"Output"** section
2. Click on `/kaggle/working` to expand it
3. Navigate to: `output/bonito_dataset/`
4. Find `bonito_qa_pairs_improved.json`
5. Click the **download icon** (down arrow) next to the file

## Method 3: View Full File Structure

```python
import os
import json

# Check if file exists
file_path = '/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json'

if os.path.exists(file_path):
    print(f"✓ File exists: {file_path}")
    print(f"✓ File size: {os.path.getsize(file_path):,} bytes")
    
    # Load and show summary
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"\n✓ Total QA pairs: {data['metadata']['total_pairs']}")
    print(f"✓ Quality scores: Min={data['metadata']['min_quality']:.3f}, Max={data['metadata']['max_quality']:.3f}, Avg={data['metadata']['avg_quality']:.3f}")
    print(f"✓ Success rate: {data['metadata']['success_rate']:.1f}%")
    print(f"✓ Verified: {data['metadata']['stats']['verified']}")
    print(f"✓ Rejected: {data['metadata']['stats']['rejected']}")
    print(f"✓ Duplicates: {data['metadata']['stats']['duplicates']}")
else:
    print(f"✗ File not found: {file_path}")
    print("\nChecking output directory...")
    if os.path.exists('/kaggle/working/output/bonito_dataset'):
        files = os.listdir('/kaggle/working/output/bonito_dataset')
        print(f"Files in directory: {files}")
    else:
        print("Output directory doesn't exist!")
```

## Method 4: Export to CSV (for Excel/Google Sheets)

```python
import json
import pandas as pd

# Load JSON
with open('/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Convert to DataFrame
df = pd.DataFrame(data['qa_pairs'])

# Save as CSV
df.to_csv('/kaggle/working/output/bonito_dataset/qa_pairs.csv', index=False)
print(f"✓ Exported {len(df)} QA pairs to CSV")
print(f"✓ Saved to: /kaggle/working/output/bonito_dataset/qa_pairs.csv")
```

## Troubleshooting

If you can't see the file:

1. **Check if the file was actually created:**
   ```python
   import os
   print(os.path.exists('/kaggle/working/output/bonito_dataset/bonito_qa_pairs_improved.json'))
   ```

2. **List all files in output directory:**
   ```python
   import os
   for root, dirs, files in os.walk('/kaggle/working/output'):
       for file in files:
           print(os.path.join(root, file))
   ```

3. **Check if the notebook session is still active:**
   - Kaggle notebooks save output files, but you need to download them before the session ends
   - If the session ended, you may need to re-run the generation script
