# How to Configure Number of QA Pairs Per Context

You can now easily control how many QA pairs are generated for each context!

## 🎯 Three Ways to Set QA Pairs Per Context

### Method 1: Command-Line Argument (Easiest!)
```bash
# Generate 5 QA pairs per context
python src/bonito_qa_improved.py --pairs 5

# Generate 10 QA pairs per context
python src/bonito_qa_improved.py --pairs 10

# Generate 1 QA pair per context
python src/bonito_qa_improved.py --pairs 1
```

### Method 2: Edit Config in Script
Open `src/bonito_qa_improved.py` and change line 37:
```python
QA_PAIRS_PER_CONTEXT = 5  # Change this number to your desired value
```

Then run:
```bash
python src/bonito_qa_improved.py
```

### Method 3: Default Value
If you don't specify `--pairs`, it uses the default value (currently set to 3).

## 📊 Expected Results

| QA Pairs Per Context | Total Contexts | Expected Total QA Pairs |
|---------------------|----------------|-------------------------|
| 1 | 189 | ~137 (after filtering) |
| 3 | 189 | ~411 (after filtering) |
| 5 | 189 | ~685 (after filtering) |
| 10 | 189 | ~1,370 (after filtering) |

**Note:** Actual numbers may be lower due to:
- Answer verification filtering
- Duplicate question removal
- Quality validation

## 🔥 Examples

### Generate 5 QA pairs per context:
```bash
python src/bonito_qa_improved.py --pairs 5
```

### Generate 10 QA pairs per context:
```bash
python src/bonito_qa_improved.py --pairs 10
```

### Generate 1 QA pair per context (minimal):
```bash
python src/bonito_qa_improved.py --pairs 1
```

## ⚙️ How It Works

1. **Question Diversity**: Each QA pair uses a different question aspect:
   - Specific fact or detail
   - Process or mechanism
   - Comparison or relationship
   - Example or case study
   - Cause or reason
   - Definition or explanation

2. **Sampling**: For multiple pairs, uses temperature sampling to ensure diversity

3. **Deduplication**: Automatically skips duplicate questions

4. **Verification**: All answers are verified for semantic similarity

## 💡 Tips

- **Start with 3-5 pairs**: Good balance between diversity and quality
- **Higher numbers (10+)**: More pairs but may have more repetition
- **Lower numbers (1-2)**: Fewer pairs but higher quality per pair
- **Check stats**: The output shows how many were verified vs rejected

## 📝 Output

The script will show:
```
[ℹ] QA pairs per context: 5
[ℹ] Expected total QA pairs: ~945 (before filtering)
[✓] Generated 687 instruction-response pairs
[✓] Stats: 687 verified, 200 rejected, 58 duplicates
```

Enjoy generating as many QA pairs as you need! 🚀
