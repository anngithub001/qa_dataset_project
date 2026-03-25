# ⚡ Speed Optimizations for QA Generation

## Current Bottlenecks (27-30 hours for 10k pairs)

1. **9 QA pairs per context** - Most time-consuming
2. **Answer verification** - Semantic similarity check for each answer
3. **Semantic duplicate detection** - Checking against all previous questions
4. **Model inference** - Each generation takes ~2-3 seconds

---

## 🚀 Speed Optimization Strategies

### **Option 1: Reduce QA Pairs Per Context** ⚡ FASTEST

**Current:** 9 pairs per context  
**Optimized:** 5-6 pairs per context

**Impact:**
- **Speed:** 40-50% faster (15-18 hours instead of 27-30 hours)
- **Output:** Still get 5,500-6,600 pairs from same contexts
- **Quality:** Similar quality, just fewer pairs per context

**Change in `bonito_qa_improved.py`:**
```python
QA_PAIRS_PER_CONTEXT = 5  # Instead of 9
```

---

### **Option 2: Disable Answer Verification** ⚡ VERY FAST

**Current:** Semantic similarity check for every answer  
**Optimized:** Skip verification (or do it post-processing)

**Impact:**
- **Speed:** 30-40% faster (18-21 hours instead of 27-30 hours)
- **Quality:** Slightly lower (some bad answers might pass)
- **Trade-off:** Can filter bad answers later

**Change in `bonito_qa_improved.py`:**
```python
USE_ANSWER_VERIFICATION = False  # Disable verification
```

---

### **Option 3: Optimize Duplicate Detection** ⚡ FAST

**Current:** Check against ALL previous questions (O(n²) complexity)  
**Optimized:** Check only recent questions or use exact match only

**Impact:**
- **Speed:** 20-30% faster (19-22 hours instead of 27-30 hours)
- **Quality:** Slightly more duplicates, but still good

**Change in `bonito_qa_improved.py`:**
```python
USE_SEMANTIC_DEDUPLICATION = False  # Use only exact match
# OR limit check to last 100 questions
```

---

### **Option 4: Use Faster Model** ⚡ FAST

**Current:** `google/flan-t5-base` (fallback)  
**Optimized:** `google/flan-t5-small` (smaller, faster)

**Impact:**
- **Speed:** 30-40% faster (16-19 hours instead of 27-30 hours)
- **Quality:** Slightly lower (smaller model = less capable)
- **Trade-off:** Acceptable for speed

**Change in `bonito_qa_improved.py`:**
```python
FALLBACK_MODEL = "google/flan-t5-small"  # Faster model
```

---

### **Option 5: Batch Processing** ⚡ MODERATE

**Current:** Process one context at a time  
**Optimized:** Process multiple contexts in parallel

**Impact:**
- **Speed:** 2-3x faster with good GPU (9-12 hours instead of 27-30 hours)
- **Complexity:** Requires code changes
- **Best for:** GPU with good memory

---

### **Option 6: Reduce MAX_NEW_TOKENS** ⚡ FAST

**Current:** 256 tokens per generation  
**Optimized:** 128-150 tokens (answers are usually shorter)

**Impact:**
- **Speed:** 15-20% faster (22-25 hours instead of 27-30 hours)
- **Quality:** Minimal impact (most answers are short anyway)

**Change in `bonito_qa_improved.py`:**
```python
MAX_NEW_TOKENS = 128  # Instead of 256
```

---

## 🎯 **RECOMMENDED: Combined Optimizations**

### **Fast Mode (Best Speed/Quality Balance)**

```python
# In bonito_qa_improved.py
QA_PAIRS_PER_CONTEXT = 5  # Reduced from 9
USE_ANSWER_VERIFICATION = False  # Disable (filter later)
USE_SEMANTIC_DEDUPLICATION = False  # Use exact match only
MAX_NEW_TOKENS = 128  # Reduced from 256
```

**Results:**
- **Speed:** ~10-12 hours (60% faster!)
- **Output:** ~5,500 pairs (still good)
- **Quality:** Slightly lower, but acceptable

---

### **Ultra Fast Mode (Maximum Speed)**

```python
# In bonito_qa_improved.py
QA_PAIRS_PER_CONTEXT = 3  # Minimal
USE_ANSWER_VERIFICATION = False  # Disable
USE_SEMANTIC_DEDUPLICATION = False  # Disable
MAX_NEW_TOKENS = 100  # Minimal
FALLBACK_MODEL = "google/flan-t5-small"  # Faster model
```

**Results:**
- **Speed:** ~6-8 hours (75% faster!)
- **Output:** ~3,300 pairs
- **Quality:** Lower, but still usable

---

## 📊 Speed Comparison

| Configuration | Time (10k pairs) | Output | Quality |
|---------------|------------------|--------|---------|
| **Current** | 27-30 hours | 10k pairs | High |
| **Fast Mode** | 10-12 hours | 5.5k pairs | Good |
| **Ultra Fast** | 6-8 hours | 3.3k pairs | Acceptable |
| **Optimized + More PDFs** | 10-12 hours | 10k pairs | Good |

---

## 💡 **Best Strategy: Fast Mode + More PDFs**

1. **Use Fast Mode settings** (10-12 hours)
2. **Add more PDFs** to compensate for fewer pairs per context
3. **Result:** 10k pairs in 10-12 hours instead of 27-30 hours!

**Example:**
- Fast Mode: 5 pairs/context → Need ~2,000 contexts
- Current: ~52 contexts per PDF
- PDFs needed: ~38 PDFs (instead of 60)
- Time: 10-12 hours (instead of 27-30 hours)

---

## 🔧 Implementation

I can help you implement these optimizations. Which mode do you prefer?

1. **Fast Mode** (recommended) - 10-12 hours, good quality
2. **Ultra Fast Mode** - 6-8 hours, acceptable quality
3. **Custom** - Tell me your priorities
