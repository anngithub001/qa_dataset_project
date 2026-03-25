# Where to Set Number of QA Pairs

There are **3 ways** to set how many QA pairs you want to generate:

## 🎯 Method 1: Command-Line Argument (EASIEST - RECOMMENDED)

### Set TOTAL Number of QA Pairs:
```bash
# Generate 1000 total QA pairs
python src/bonito_qa_improved.py --total 1000

# Generate 2000 total QA pairs
python src/bonito_qa_improved.py --total 2000

# Generate 5000 total QA pairs
python src/bonito_qa_improved.py --total 5000
```

### Set Pairs Per Context (Alternative):
```bash
# Generate 5 QA pairs per context
python src/bonito_qa_improved.py --pairs 5

# Generate 10 QA pairs per context
python src/bonito_qa_improved.py --pairs 10
```

**✅ This is the easiest way - just change the number in the command!**

---

## 📝 Method 2: Edit Config in Script

Open `src/bonito_qa_improved.py` and find **line 37**:

```python
# 🔥 QA GENERATION CONFIGURATION - YOU CAN CHANGE THIS!
# Default value (can be overridden by command-line argument)
QA_PAIRS_PER_CONTEXT = 3  # 🔥 CHANGE THIS NUMBER: 1, 2, 3, 4, 5, etc.
```

**Change the number:**
```python
QA_PAIRS_PER_CONTEXT = 10  # Now generates 10 pairs per context
```

Then run:
```bash
python src/bonito_qa_improved.py
```

**Note:** This sets pairs per context, not total. For total, use `--total` argument.

---

## 🔧 Method 3: Both (Command-Line Overrides Config)

1. Set default in config (line 37): `QA_PAIRS_PER_CONTEXT = 3`
2. Override with command-line: `python src/bonito_qa_improved.py --total 1000`

**Command-line always wins!**

---

## 📍 Exact Locations

### Location 1: Command-Line (Best for Total)
```bash
python src/bonito_qa_improved.py --total 1000
                                    ^^^^^^^^
                                    Change this number
```

### Location 2: Config File (Line 37)
File: `src/bonito_qa_improved.py`
Line: 37
```python
QA_PAIRS_PER_CONTEXT = 3  # ← Change this number
```

---

## 🎯 Quick Reference

| What You Want | How to Set It |
|---------------|---------------|
| **1000 total QA pairs** | `python src/bonito_qa_improved.py --total 1000` |
| **2000 total QA pairs** | `python src/bonito_qa_improved.py --total 2000` |
| **5000 total QA pairs** | `python src/bonito_qa_improved.py --total 5000` |
| **5 pairs per context** | `python src/bonito_qa_improved.py --pairs 5` |
| **10 pairs per context** | `python src/bonito_qa_improved.py --pairs 10` |
| **Default (3 per context)** | `python src/bonito_qa_improved.py` |

---

## 💡 Recommended Approach

**For Total Number (1000, 2000, etc.):**
```bash
python src/bonito_qa_improved.py --total 1000
```

**For Pairs Per Context (5, 10, etc.):**
```bash
python src/bonito_qa_improved.py --pairs 5
```

**No need to edit the file!** Just change the number in the command.

---

## 📝 Example Workflow

1. **Decide how many QA pairs you want**: 1000
2. **Run the command**:
   ```bash
   python src/bonito_qa_improved.py --total 1000
   ```
3. **Done!** The script calculates everything automatically.

That's it! No file editing needed! 🎉
