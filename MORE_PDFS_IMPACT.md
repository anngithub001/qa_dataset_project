# 📚 Impact of Adding More PDFs

## Quick Answer

| Aspect | Impact | Details |
|--------|--------|---------|
| **Number of QA Pairs** | ✅ **YES - Directly Increases** | More PDFs = More contexts = More QA pairs |
| **Speed** | ❌ **NO - Slower** | More PDFs = More processing time |
| **Quality** | ⚠️ **Depends on PDF Quality** | Good PDFs = Better quality, Bad PDFs = Worse quality |

---

## Detailed Breakdown

### 1. ✅ **Number of QA Pairs: DIRECTLY INCREASES**

**How it works:**
```
More PDFs → More text → More contexts → More QA pairs
```

**Current Setup:**
- Your script generates **9 QA pairs per context** (from your latest run)
- Each PDF typically generates **20-50 contexts** (depends on PDF size)
- **Formula:** `Total QA pairs = (Number of PDFs) × (Contexts per PDF) × (QA pairs per context)`

**Example:**
- **3 PDFs** → ~100 contexts → ~900 QA pairs
- **10 PDFs** → ~350 contexts → ~3,150 QA pairs
- **20 PDFs** → ~700 contexts → ~6,300 QA pairs

**To maximize:**
- Add more PDFs ✅
- Use smaller chunk sizes (more contexts per PDF) ✅
- Generate more QA pairs per context (currently 9) ✅

---

### 2. ❌ **Speed: SLOWER (Not Faster)**

**Why it's slower:**
- More PDFs = More text extraction time
- More contexts = More preprocessing time
- More contexts = More QA generation time (this is the bottleneck)

**Time breakdown:**
- **Text extraction:** ~1-2 seconds per PDF
- **Preprocessing:** ~5-10 seconds per PDF
- **QA generation:** ~30-60 seconds per context (with GPU)

**Example:**
- **3 PDFs (100 contexts):** ~1-2 hours
- **10 PDFs (350 contexts):** ~3-5 hours
- **20 PDFs (700 contexts):** ~6-10 hours

**To speed up:**
- Use GPU (already enabled) ✅
- Reduce QA pairs per context (currently 9 → try 5-6)
- Process in batches
- Use faster model (but lower quality)

---

### 3. ⚠️ **Quality: DEPENDS ON PDF QUALITY**

**Good PDFs = Better Quality:**
- Well-structured academic papers
- Clear, factual content
- Good formatting
- Relevant to your domain

**Bad PDFs = Worse Quality:**
- Scanned images (poor OCR)
- Tables/figures without context
- Low-quality content
- Off-topic material

**Quality factors:**
- ✅ **More diverse content** (if PDFs are good)
- ✅ **Better coverage** of topics
- ❌ **More noise** (if PDFs are bad)
- ❌ **Lower average quality** (if you add low-quality PDFs)

**Best practice:**
- **Curate PDFs carefully** - Only add high-quality, relevant PDFs
- **Filter during preprocessing** - Already done (paragraph length, digit ratio, etc.)
- **Filter during QA generation** - Already done (quality score, answer verification)

---

## 📊 Current Statistics

From your latest run:
- **158 contexts** generated (from your PDFs)
- **483 QA pairs** generated (with strict filtering)
- **Success rate: 37.6%** (stricter quality control)

**If you add 5 more PDFs:**
- Estimated: **+50-100 contexts**
- Estimated: **+450-900 QA pairs** (before filtering)
- Estimated: **+170-340 QA pairs** (after filtering, ~37.6% success rate)
- Estimated time: **+2-4 hours** (with GPU)

---

## 🎯 Recommendations

### To Maximize QA Pairs:
1. ✅ **Add more PDFs** (high-quality ones)
2. ✅ **Reduce chunk size** in `preprocess_improved.py`:
   ```python
   MAX_TOKENS = 250  # Reduce from 400 (more contexts)
   MIN_TOKENS = 100  # Reduce from 150
   ```
3. ✅ **Increase QA pairs per context** in `bonito_qa_improved.py`:
   ```python
   QA_PAIRS_PER_CONTEXT = 12  # Increase from 9
   ```

### To Maintain Quality:
1. ✅ **Curate PDFs** - Only add relevant, high-quality PDFs
2. ✅ **Keep current filters** - They're working well (37.6% success rate)
3. ✅ **Review sample outputs** - Check quality before adding more PDFs

### To Balance Speed vs. Quantity:
1. ✅ **Use GPU** (already enabled)
2. ⚠️ **Reduce QA pairs per context** to 6-7 (faster, fewer pairs)
3. ⚠️ **Process in batches** - Run 5 PDFs at a time
4. ⚠️ **Use smaller model** - Faster but lower quality

---

## 📈 Expected Results

### Scenario 1: Add 5 More PDFs (Similar Quality)
- **Contexts:** 158 → ~250 (+92)
- **QA pairs (before filtering):** ~2,250
- **QA pairs (after filtering):** ~850 (+367)
- **Time:** +2-3 hours
- **Quality:** Similar (if PDFs are good)

### Scenario 2: Add 10 More PDFs (Similar Quality)
- **Contexts:** 158 → ~400 (+242)
- **QA pairs (before filtering):** ~3,600
- **QA pairs (after filtering):** ~1,350 (+867)
- **Time:** +4-6 hours
- **Quality:** Similar (if PDFs are good)

### Scenario 3: Add 20 More PDFs (Similar Quality)
- **Contexts:** 158 → ~700 (+542)
- **QA pairs (before filtering):** ~6,300
- **QA pairs (after filtering):** ~2,370 (+1,887)
- **Time:** +8-12 hours
- **Quality:** Similar (if PDFs are good)

---

## ✅ Conclusion

**Yes, adding more PDFs will:**
- ✅ **Increase QA pairs** (directly proportional)
- ❌ **Slow down processing** (more time needed)
- ⚠️ **Maintain or improve quality** (if PDFs are good)

**Best strategy:**
1. Add 5-10 high-quality PDFs at a time
2. Test quality of results
3. Adjust filters if needed
4. Repeat

**Current setup is good!** Your 37.6% success rate with strict filtering means you're getting high-quality pairs. Adding more good PDFs will scale this up proportionally.
