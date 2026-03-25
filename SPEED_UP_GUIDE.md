# How to Speed Up QA Generation

## 🐌 Why It's Slow

1. **Too many pairs per context**: 8 pairs × 189 contexts = 1,512 pairs
2. **Answer verification**: Adds embedding calculation for each answer
3. **CPU processing**: Running on CPU is much slower than GPU
4. **Rejected answers**: Wasting time on answers that get filtered out

## ⚡ Quick Fixes

### Option 1: Disable Answer Verification (FASTEST)

Edit `src/bonito_qa_improved.py` line 43:
```python
USE_ANSWER_VERIFICATION = False  # Disable to speed up
```

**Speed improvement**: ~30-40% faster

### Option 2: Lower Verification Threshold

Edit `src/bonito_qa_improved.py` line 44:
```python
MIN_ANSWER_SIMILARITY = 0.2  # Lower from 0.3 to 0.2 (more lenient, fewer rejections)
```

**Speed improvement**: ~20% faster (fewer retries)

### Option 3: Reduce QA Pairs Per Context

Instead of 8 pairs per context, use fewer:
```bash
# Generate 3 pairs per context (instead of 8)
python src/bonito_qa_improved.py --total 1000 --pairs 3
```

Or set total to smaller number:
```bash
# Generate 500 pairs total (instead of 1000)
python src/bonito_qa_improved.py --total 500
```

**Speed improvement**: Proportional (half the pairs = half the time)

### Option 4: Use GPU (If Available)

Edit `src/bonito_qa_improved.py` line 32:
```python
DEVICE = 0  # Change from -1 (CPU) to 0 (GPU)
```

**Speed improvement**: 5-10x faster (if you have GPU)

### Option 5: Reduce Max Tokens

Edit `src/bonito_qa_improved.py` line 31:
```python
MAX_NEW_TOKENS = 128  # Reduce from 256 to 128 (shorter answers = faster)
```

**Speed improvement**: ~20% faster

## 🎯 Recommended Settings for Speed

### Fast Generation (Lower Quality):
```python
USE_ANSWER_VERIFICATION = False  # Disable verification
QA_PAIRS_PER_CONTEXT = 3         # Fewer pairs
MAX_NEW_TOKENS = 128             # Shorter answers
```

### Balanced (Speed + Quality):
```python
USE_ANSWER_VERIFICATION = True   # Keep verification
MIN_ANSWER_SIMILARITY = 0.2      # More lenient
QA_PAIRS_PER_CONTEXT = 5         # Moderate pairs
```

### Best Quality (Slower):
```python
USE_ANSWER_VERIFICATION = True   # Full verification
MIN_ANSWER_SIMILARITY = 0.3      # Strict threshold
QA_PAIRS_PER_CONTEXT = 8         # Many pairs
```

## 📊 Time Estimates

| Configuration | Pairs | Estimated Time |
|---------------|-------|----------------|
| Fast (no verification, 3 pairs) | 500 | ~10-15 min |
| Balanced (verification, 5 pairs) | 1000 | ~30-45 min |
| Quality (verification, 8 pairs) | 1512 | ~60-90 min |

*Times are for CPU. GPU would be 5-10x faster.*

## 🚀 Quick Speed Boost

**Easiest fix - disable verification:**
1. Open `src/bonito_qa_improved.py`
2. Change line 43: `USE_ANSWER_VERIFICATION = False`
3. Run again

This will make it ~30-40% faster immediately!
