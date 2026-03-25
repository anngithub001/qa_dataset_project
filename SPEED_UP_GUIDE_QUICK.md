# ⚡ Quick Speed-Up Guide

## 🎯 **Goal: Reduce 27-30 hours → 8-12 hours**

## **Fast Mode Settings** (Recommended)

Make these changes in `src/bonito_qa_improved.py`:

```python
# Line 36: Reduce QA pairs per context
QA_PAIRS_PER_CONTEXT = 5  # Instead of 9 (or 3 in code, but metadata shows 9)

# Line 42: Disable answer verification (do it later if needed)
USE_ANSWER_VERIFICATION = False  # Instead of True

# Line 47: Disable semantic deduplication (use exact match only)
USE_SEMANTIC_DEDUPLICATION = False  # Instead of True

# Line 30: Use faster model
FALLBACK_MODEL = "google/flan-t5-small"  # Instead of "google/flan-t5-base"

# Line 30: Reduce max tokens
MAX_NEW_TOKENS = 128  # Instead of 256
```

## **Expected Results:**

| Setting | Time | Output | Quality |
|---------|------|--------|--------|
| **Current** | 27-30 hours | 10k pairs | High |
| **Fast Mode** | 8-12 hours | 5.5k pairs | Good |
| **Fast + More PDFs** | 8-12 hours | 10k pairs | Good |

## **To Get 10k Pairs in 8-12 Hours:**

1. Use Fast Mode settings above
2. Add ~38 PDFs (instead of 60)
3. Result: 10k pairs in 8-12 hours! ⚡

---

## **Ultra Fast Mode** (If you need even faster)

```python
QA_PAIRS_PER_CONTEXT = 3
USE_ANSWER_VERIFICATION = False
USE_SEMANTIC_DEDUPLICATION = False
MAX_NEW_TOKENS = 100
FALLBACK_MODEL = "google/flan-t5-small"
```

**Result:** 6-8 hours, ~3.3k pairs (add more PDFs to reach 10k)

---

Want me to apply these changes to your script?
