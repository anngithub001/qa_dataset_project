# Fix Issues: Low QA Pair Generation

## Problems Identified:
1. **Token length errors** - Still seeing "513 > 512" errors
2. **High answer rejection** - Many answers rejected (similarity < 0.2)
3. **Low generation rate** - Only 61 pairs from 10 contexts (should be ~890)

## Quick Fixes:

### Fix 1: Lower Answer Similarity Threshold

```python
# Lower the answer similarity threshold to accept more answers
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Change MIN_ANSWER_SIMILARITY from 0.2 to 0.1
content = content.replace('MIN_ANSWER_SIMILARITY = 0.2', 'MIN_ANSWER_SIMILARITY = 0.1')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ Answer similarity threshold lowered to 0.1")
```

### Fix 2: Make Token Truncation More Aggressive

```python
# Reduce MAX_CONTEXT_TOKENS to leave more room for prompt
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Change MAX_CONTEXT_TOKENS from 250 to 200
content = content.replace('MAX_CONTEXT_TOKENS = 250', 'MAX_CONTEXT_TOKENS = 200')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ Context token limit reduced to 200 (more room for prompt)")
```

### Fix 3: Reduce Deduplication Strictness (Optional)

```python
# Make deduplication less strict
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Change threshold from 0.85 to 0.90 (less strict)
content = content.replace('DUPLICATE_SIMILARITY_THRESHOLD = 0.85', 'DUPLICATE_SIMILARITY_THRESHOLD = 0.90')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ Deduplication threshold increased to 0.90 (less strict)")
```

### Fix 4: Disable Debug Output (Speed Up)

```python
# Disable debug output to speed up
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Remove or comment out debug prints
content = content.replace('if i <= 3:  # Debug', 'if False:  # Debug disabled')
content = content.replace('[DEBUG] Context', '# [DEBUG] Context')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ Debug output disabled")
```

## Apply All Fixes at Once:

```python
# Apply all fixes
with open('/kaggle/working/src/bonito_qa_improved.py', 'r') as f:
    content = f.read()

# Fix 1: Lower answer similarity
content = content.replace('MIN_ANSWER_SIMILARITY = 0.2', 'MIN_ANSWER_SIMILARITY = 0.1')

# Fix 2: Reduce context tokens
content = content.replace('MAX_CONTEXT_TOKENS = 250', 'MAX_CONTEXT_TOKENS = 200')

# Fix 3: Less strict deduplication
content = content.replace('DUPLICATE_SIMILARITY_THRESHOLD = 0.85', 'DUPLICATE_SIMILARITY_THRESHOLD = 0.90')

# Fix 4: Disable debug
content = content.replace('if i <= 3:  # Debug', 'if False:  # Debug disabled')

with open('/kaggle/working/src/bonito_qa_improved.py', 'w') as f:
    f.write(content)

print("✓ All fixes applied!")
print("  - Answer similarity: 0.2 → 0.1")
print("  - Context tokens: 250 → 200")
print("  - Deduplication: 0.85 → 0.90")
print("  - Debug output: Disabled")
```

## After Fixes, Run Again:

```python
!python /kaggle/working/src/bonito_qa_improved.py --total 10000
```

## Expected Improvement:

**Before:**
- 61 pairs from 10 contexts = 6.1 pairs/context
- Many rejections
- Token errors

**After:**
- Should get ~50-70 pairs from 10 contexts = 5-7 pairs/context
- Fewer rejections
- No token errors

**For 158 contexts:**
- Before: ~963 pairs (61 × 158/10)
- After: ~790-1,106 pairs (5-7 × 158)
