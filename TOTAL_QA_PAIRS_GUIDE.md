# Generate Total Number of QA Pairs

You can now specify the **TOTAL** number of QA pairs you want (like 1000, 2000, 5000, etc.) and the script will automatically calculate how many pairs per context are needed!

## 🎯 Set Total QA Pairs

### Generate 1000 Total QA Pairs:
```bash
python src/bonito_qa_improved.py --total 1000
```

### Generate 2000 Total QA Pairs:
```bash
python src/bonito_qa_improved.py --total 2000
```

### Generate 5000 Total QA Pairs:
```bash
python src/bonito_qa_improved.py --total 5000
```

### Generate 10000 Total QA Pairs:
```bash
python src/bonito_qa_improved.py --total 10000
```

## 📊 How It Works

1. **You specify total**: `--total 1000`
2. **Script calculates**: How many pairs per context are needed
3. **Script generates**: Multiple QA pairs per context to reach your target
4. **Result**: Approximately your target number (after filtering)

### Example:
```
You have: 189 contexts
You want: 1000 total QA pairs

Calculation:
- Pairs per context needed: (1000 × 1.4) / 189 = ~7-8 pairs per context
- Script generates: 7-8 QA pairs for each context
- Expected result: ~1000 QA pairs (after filtering)
```

## 🔢 Examples

### Small Dataset (500 pairs):
```bash
python src/bonito_qa_improved.py --total 500
```

### Medium Dataset (2000 pairs):
```bash
python src/bonito_qa_improved.py --total 2000
```

### Large Dataset (5000 pairs):
```bash
python src/bonito_qa_improved.py --total 5000
```

### Very Large Dataset (10000 pairs):
```bash
python src/bonito_qa_improved.py --total 10000
```

## ⚙️ How Many Pairs Per Context?

The script automatically calculates this based on:
- Your target total
- Number of contexts available
- Expected rejection rate (~30%)

**Formula:**
```
Pairs per context = (Target total × 1.4) / Number of contexts
```

The `1.4` multiplier accounts for:
- Answer verification filtering
- Duplicate removal
- Quality validation

## 📈 Expected Results

| Total Target | Contexts | Pairs/Context | Expected Result |
|--------------|----------|---------------|-----------------|
| 500 | 189 | ~4 | ~500 pairs |
| 1000 | 189 | ~7-8 | ~1000 pairs |
| 2000 | 189 | ~15 | ~2000 pairs |
| 5000 | 189 | ~37 | ~5000 pairs |
| 10000 | 189 | ~74 | ~10000 pairs |

**Note:** Actual results may vary slightly due to filtering.

## 🚀 Quick Start

Want 1000 QA pairs? Just run:
```bash
python src/bonito_qa_improved.py --total 1000
```

The script will:
1. Load your contexts
2. Calculate pairs per context needed
3. Generate diverse QA pairs
4. Filter for quality
5. Save ~1000 QA pairs to the output file

## 💡 Tips

- **Start with 1000-2000**: Good balance for most use cases
- **Higher numbers (5000+)**: Takes longer but gives you massive datasets
- **Check output**: The script shows how many were generated vs. your target
- **Adjust if needed**: If you get fewer than target, increase the number slightly

## 📝 Output Example

```
============================================================
TARGET: Generate 1000 total QA pairs
Contexts available: 189
Calculated: 8 QA pairs per context
Expected result: ~1512 pairs (before filtering)
============================================================

[*] Loading contexts...
[✓] Loaded 189 contexts
[ℹ] QA pairs per context: 8
[ℹ] Expected total QA pairs: ~1512 (before filtering)
[ℹ] Target after filtering: ~1058 (estimated)

[*] Generating QA instruction-response pairs...
[✓] Generated 1000 pairs from 189 contexts

============================================================
IMPROVED BONITO QA GENERATION COMPLETE
============================================================
[✓] Generated 1000 instruction-response pairs
[✓] Success rate: 72.5%
[✓] Saved to: output/bonito_dataset/bonito_qa_pairs_improved.json
============================================================
```

## 🎉 You're Done!

Now you can generate exactly the number of QA pairs you need - whether it's 500, 1000, 5000, or even 10000!
