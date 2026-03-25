# 📈 How to Increase QA Pairs Generation

## Current Setup
- **1 QA pair per context** (default)
- Total QA pairs = Number of contexts

---

## 🎯 Two Methods to Increase QA Pairs

### **Method 1: Generate Multiple QA Pairs Per Context** ✅ IMPLEMENTED

**How it works:**
- Generate 2-3 QA pairs from the same context
- Uses sampling (temperature) to create diverse questions
- Filters duplicates automatically

**Configuration in `src/bonito_qa_only.py`:**
```python
QA_PAIRS_PER_CONTEXT = 1  # Change to 2 or 3 for more pairs
USE_SAMPLING_FOR_MULTIPLE = True  # Use sampling to avoid repetition
TEMPERATURE = 0.7  # Higher = more diverse, Lower = more deterministic
```

**Pros:**
- ✅ More QA pairs from same content
- ✅ Covers different aspects of same context
- ✅ No need to regenerate contexts

**Cons:**
- ⚠️ Some repetition possible (but filtered)
- ⚠️ Slower (2-3x generation time)
- ⚠️ Questions might be similar

**Example:**
- Context: "Digital phenotyping uses smartphone data..."
- Pair 1: "What does digital phenotyping use?" → "smartphone data"
- Pair 2: "How does digital phenotyping work?" → "uses smartphone data"
- Pair 3: "What is digital phenotyping?" → "using smartphone data to assess mental health"

---

### **Method 2: Smaller Chunking (More Contexts)** ✅ RECOMMENDED

**How it works:**
- Reduce chunk size → More contexts → More QA pairs
- Each context is smaller but more focused

**Configuration in `src/preprocess.py`:**
```python
MAX_TOKENS = 300      # Reduce to 150-200 for smaller chunks
MAX_SENTENCES = 8     # Reduce to 4-5 for fewer sentences per chunk
OVERLAP_SENTENCES = 1 # Increase to 2 for more overlap (more contexts)
```

**Pros:**
- ✅ More diverse contexts
- ✅ Less repetition (different contexts)
- ✅ Better coverage of document
- ✅ More focused QA pairs

**Cons:**
- ⚠️ May lose some context (smaller chunks)
- ⚠️ Need to regenerate contexts

**Example:**
- Before: 100 contexts → 100 QA pairs
- After: 200 contexts → 200 QA pairs (with smaller chunks)

---

## 🔧 How to Use

### **Option A: Multiple Pairs Per Context**

1. **Edit `src/bonito_qa_only.py`:**
```python
QA_PAIRS_PER_CONTEXT = 2  # Generate 2 pairs per context
USE_SAMPLING_FOR_MULTIPLE = True
TEMPERATURE = 0.7
```

2. **Run:**
```bash
python src/bonito_qa_only.py
```

**Result:** If you have 100 contexts, you'll get ~200 QA pairs (2 per context)

---

### **Option B: Smaller Chunking**

1. **Edit `src/preprocess.py`:**
```python
MAX_TOKENS = 200          # Reduced from 300
MAX_SENTENCES = 5         # Reduced from 8
OVERLAP_SENTENCES = 2     # Increased from 1 (more overlap = more contexts)
```

2. **Regenerate contexts:**
```bash
python src/preprocess.py
```

3. **Generate QA pairs:**
```bash
python src/bonito_qa_only.py
```

**Result:** More contexts → More QA pairs

---

### **Option C: Combine Both Methods** 🚀 BEST

1. **Smaller chunking** (more contexts)
2. **Multiple pairs per context** (more pairs per context)

**Example:**
- 200 contexts (from smaller chunking)
- 2 pairs per context
- **Total: ~400 QA pairs**

---

## 📊 Comparison

| Method | QA Pairs | Repetition | Quality | Speed |
|--------|----------|------------|---------|-------|
| **Current (1 per context)** | 100 | Low | High | Fast |
| **Multiple per context (2x)** | 200 | Medium | High | 2x slower |
| **Smaller chunking** | 200 | Low | High | Same speed |
| **Both combined** | 400 | Medium | High | 2x slower |

---

## 🎯 Recommendations

### **For Maximum Quality:**
- Use **smaller chunking** (Method 2)
- Keep `QA_PAIRS_PER_CONTEXT = 1`
- Increase `OVERLAP_SENTENCES = 2`

### **For Maximum Quantity:**
- Use **both methods** (Method 1 + Method 2)
- `QA_PAIRS_PER_CONTEXT = 2`
- Smaller chunking settings

### **For Balanced Approach:**
- Use **smaller chunking** with slight overlap
- `MAX_TOKENS = 200`
- `OVERLAP_SENTENCES = 2`
- `QA_PAIRS_PER_CONTEXT = 1`

---

## ⚙️ Configuration Examples

### **Example 1: Double QA Pairs (2x)**
```python
# bonito_qa_only.py
QA_PAIRS_PER_CONTEXT = 2
USE_SAMPLING_FOR_MULTIPLE = True
TEMPERATURE = 0.7
```

### **Example 2: Smaller Chunks (2x contexts)**
```python
# preprocess.py
MAX_TOKENS = 150
MAX_SENTENCES = 4
OVERLAP_SENTENCES = 2
```

### **Example 3: Maximum QA Pairs (4x)**
```python
# preprocess.py
MAX_TOKENS = 150
MAX_SENTENCES = 4
OVERLAP_SENTENCES = 2

# bonito_qa_only.py
QA_PAIRS_PER_CONTEXT = 2
```

---

## 🔍 Does Multiple Pairs Cause Repetition?

**Short answer:** Some, but filtered automatically.

**How it's prevented:**
1. **Sampling (temperature):** Creates diverse questions
2. **Duplicate detection:** Filters exact duplicate questions
3. **Variation prompt:** Asks for "DIFFERENT question from different aspect"

**What you might see:**
- Similar questions (but not exact duplicates)
- Different aspects of same context
- Some variation in wording

**If you see too much repetition:**
- Increase `TEMPERATURE` to 0.8-0.9
- Reduce `QA_PAIRS_PER_CONTEXT` to 2
- Use smaller chunking instead

---

## 📝 Summary

**To increase QA pairs:**

1. **Quick way:** Set `QA_PAIRS_PER_CONTEXT = 2` in `bonito_qa_only.py`
2. **Better way:** Reduce chunk size in `preprocess.py` (smaller `MAX_TOKENS`)
3. **Best way:** Combine both methods

**Repetition:**
- Multiple pairs per context: Some repetition (filtered)
- Smaller chunking: Less repetition (different contexts)

**Recommendation:** Use **smaller chunking** for better quality and less repetition.
