# Fix Kaggle Setup - Step by Step

## Problem Identified:
1. You're pasting `preprocess_improved.py` code but saving as `bonito_qa_improved.py` ❌
2. Directory `/kaggle/working/src/` might not exist
3. Need to create BOTH files with correct code

---

## ✅ Solution: Complete Setup in Kaggle

### Step 1: Create Directory First

```python
# Cell 1: Create directories
import os
os.makedirs('/kaggle/working/src', exist_ok=True)
os.makedirs('/kaggle/working/output/extracted_text', exist_ok=True)
os.makedirs('/kaggle/working/output/contexts', exist_ok=True)
os.makedirs('/kaggle/working/output/bonito_dataset', exist_ok=True)
print("✓ Directories created!")
```

---

### Step 2: Create preprocess_improved.py

**IMPORTANT:** Copy the ENTIRE content of `src/preprocess_improved.py` from your local project.

```python
# Cell 2: Create preprocess_improved.py
# Copy the ENTIRE content from your local src/preprocess_improved.py file

with open('/kaggle/working/src/preprocess_improved.py', 'w', encoding='utf-8') as f:
    f.write('''"""
Improved Preprocessing with Semantic Chunking and Adaptive Sizing
- Semantic chunking using embeddings to find natural topic boundaries
- Adaptive chunking that adjusts size based on content complexity
- Cross-chunk linking to track relationships
"""

import os
import json
import re
import spacy
import tiktoken
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# =========================
# CONFIG
# =========================
INPUT_DIR = "output/extracted_text"
OUTPUT_DIR = "output/contexts"
OUTPUT_FILE = "contexts.json"

# Chunking configuration
MIN_TOKENS = 150          # Minimum chunk size
MAX_TOKENS = 400          # Maximum chunk size (adaptive)
MAX_SENTENCES = 10        # Maximum sentences per chunk
OVERLAP_SENTENCES = 1      # Overlap between chunks
PARAGRAPH_FIRST = True    # Keep paragraphs whole when possible

# Semantic chunking configuration
USE_SEMANTIC_CHUNKING = True  # Enable semantic boundary detection
SEMANTIC_SIMILARITY_THRESHOLD = 0.7  # Threshold for semantic similarity (lower = more splits)
MIN_SENTENCES_FOR_SEMANTIC = 3  # Minimum sentences needed for semantic analysis

# =========================
# LOAD NLP TOOLS
# =========================
print("[*] Loading NLP tools...")
nlp = spacy.load("en_core_web_sm")
tokenizer = tiktoken.get_encoding("cl100k_base")

# Load semantic model (lightweight for efficiency)
if USE_SEMANTIC_CHUNKING:
    print("[*] Loading semantic model for chunking...")
    try:
        semantic_model = SentenceTransformer('all-MiniLM-L6-v2')  # Fast, lightweight model
        print("[✓] Semantic model loaded")
    except Exception as e:
        print(f"[!] Could not load semantic model: {e}")
        print("[!] Falling back to non-semantic chunking")
        USE_SEMANTIC_CHUNKING = False
        semantic_model = None
else:
    semantic_model = None

os.makedirs(OUTPUT_DIR, exist_ok=True)

# =========================
# CLEANING
# =========================
def clean_text(text):
    text = re.sub(r"\\n{2,}", "\\n", text)
    text = re.sub(r"\\[[0-9,\\-\\s]+\\]", "", text)   # remove citations
    text = re.sub(r"References.*", "", text, flags=re.I | re.S)
    return text.strip()

# =========================
# PARAGRAPH FILTER
# =========================
def is_reasonable_paragraph(p):
    # Relaxed thresholds to include more content
    if len(p) < 30:  # Reduced from 60 to 30
        return False
    digit_ratio = sum(c.isdigit() for c in p) / max(len(p), 1)
    if digit_ratio > 0.50:  # Increased from 0.35 to 0.50 (allow more numbers)
        return False
    return True

# =========================
# SENTENCE FILTER
# =========================
def is_valid_sentence(sent):
    doc = nlp(sent)
    return any(tok.pos_ == "VERB" for tok in doc)

# =========================
# TOKEN UTILS
# =========================
def token_len(text):
    return len(tokenizer.encode(text))

# =========================
# ADAPTIVE CHUNK SIZE
# =========================
def calculate_adaptive_chunk_size(paragraph_text, sentences):
    """
    Calculate adaptive chunk size based on content complexity.
    
    Returns:
        int: Adaptive max tokens for this content
    """
    base_max = MAX_TOKENS
    
    # Analyze complexity
    avg_sentence_length = np.mean([len(s.split()) for s in sentences]) if sentences else 0
    total_sentences = len(sentences)
    paragraph_length = len(paragraph_text.split())
    
    # Adjust based on complexity
    if avg_sentence_length > 25:  # Complex sentences
        base_max = int(base_max * 1.2)  # Allow larger chunks
    elif avg_sentence_length < 10:  # Simple sentences
        base_max = int(base_max * 0.9)  # Smaller chunks OK
    
    if total_sentences > 15:  # Long paragraph
        base_max = min(base_max, 500)  # Cap at 500
    
    # Ensure within bounds
    return max(MIN_TOKENS, min(base_max, 500))

# =========================
# SEMANTIC BOUNDARY DETECTION
# =========================
def find_semantic_boundaries(sentences, embeddings):
    """
    Find natural semantic boundaries between sentences using embeddings.
    
    Returns:
        list: Indices where semantic breaks occur (good places to split)
    """
    if len(sentences) < MIN_SENTENCES_FOR_SEMANTIC:
        return []
    
    boundaries = []
    
    # Calculate similarity between consecutive sentences
    for i in range(len(embeddings) - 1):
        sim = cosine_similarity([embeddings[i]], [embeddings[i + 1]])[0][0]
        
        # Low similarity indicates a semantic break
        if sim < SEMANTIC_SIMILARITY_THRESHOLD:
            boundaries.append(i + 1)  # Split after sentence i
    
    return boundaries

# =========================
# IMPROVED CHUNKING WITH SEMANTIC AWARENESS
# =========================
def build_chunks_improved(sentences, paragraph_text=None):
    """
    Build chunks with semantic awareness and adaptive sizing.
    
    Args:
        sentences: List of sentences to chunk
        paragraph_text: Original paragraph text
    
    Returns:
        List of text chunks with metadata
    """
    chunks = []
    
    # Calculate adaptive chunk size
    adaptive_max_tokens = calculate_adaptive_chunk_size(paragraph_text or " ".join(sentences), sentences)
    
    # PARAGRAPH-FIRST STRATEGY
    if PARAGRAPH_FIRST and paragraph_text:
        para_tokens = token_len(paragraph_text)
        if para_tokens <= adaptive_max_tokens:
            return [paragraph_text]
    
    # SEMANTIC CHUNKING: Find natural boundaries
    semantic_boundaries = []
    if USE_SEMANTIC_CHUNKING and semantic_model and len(sentences) >= MIN_SENTENCES_FOR_SEMANTIC:
        try:
            # Get embeddings for all sentences
            embeddings = semantic_model.encode(sentences, show_progress_bar=False)
            semantic_boundaries = find_semantic_boundaries(sentences, embeddings)
        except Exception as e:
            print(f"[!] Semantic chunking failed: {e}, using fallback")
            semantic_boundaries = []
    
    # Build chunks respecting semantic boundaries
    i = 0
    while i < len(sentences):
        current = []
        j = i
        
        # Try to include sentences up to a semantic boundary or token limit
        while j < len(sentences):
            candidate = " ".join(current + [sentences[j]])
            candidate_tokens = token_len(candidate)
            
            # Check if we should stop at a semantic boundary
            if j in semantic_boundaries and len(current) >= 2:
                # Good semantic break point and we have at least 2 sentences
                break
            
            # Check token and sentence limits
            if candidate_tokens <= adaptive_max_tokens and len(current) < MAX_SENTENCES:
                current.append(sentences[j])
                j += 1
            else:
                break
        
        if current:
            chunk_text = " ".join(current)
            
            # Ensure chunk ends with complete sentence
            if not chunk_text.rstrip().endswith(('.', '!', '?', ':', ';')):
                if j < len(sentences):
                    next_candidate = chunk_text + " " + sentences[j]
                    if token_len(next_candidate) <= adaptive_max_tokens * 1.2:
                        chunk_text = next_candidate
                        j += 1
            
            chunks.append(chunk_text)
        
        # Overlap logic
        i += max(1, len(current) - OVERLAP_SENTENCES)
    
    return chunks

# =========================
# CROSS-CHUNK LINKING
# =========================
def link_related_chunks(chunks, source_pdf):
    """
    Create links between related chunks using semantic similarity.
    
    Returns:
        List of contexts with relationship metadata
    """
    contexts = []
    
    if USE_SEMANTIC_CHUNKING and semantic_model and len(chunks) > 1:
        try:
            # Get embeddings for all chunks
            chunk_embeddings = semantic_model.encode(chunks, show_progress_bar=False)
            
            # Find related chunks (high similarity)
            for i, chunk in enumerate(chunks):
                related_chunks = []
                
                # Find chunks with high similarity (>0.8)
                for j, other_chunk in enumerate(chunks):
                    if i != j:
                        sim = cosine_similarity([chunk_embeddings[i]], [chunk_embeddings[j]])[0][0]
                        if sim > 0.8:
                            related_chunks.append(j)
                
                contexts.append({
                    "context": chunk,
                    "related_chunk_indices": related_chunks[:3]  # Top 3 related chunks
                })
        except Exception as e:
            print(f"[!] Cross-chunk linking failed: {e}")
            # Fallback: no linking
            for chunk in chunks:
                contexts.append({"context": chunk, "related_chunk_indices": []})
    else:
        # No semantic model, no linking
        for chunk in chunks:
            contexts.append({"context": chunk, "related_chunk_indices": []})
    
    return contexts

# =========================
# MAIN PIPELINE
# =========================
def main():
    contexts = []
    ctx_id = 0
    
    print("\\n" + "="*60)
    print("IMPROVED PREPROCESSING WITH SEMANTIC CHUNKING")
    print("="*60)
    
    for file in os.listdir(INPUT_DIR):
        if not file.endswith(".txt"):
            continue
        
        source_pdf = file.replace(".txt", ".pdf")
        print(f"\\n[*] Processing: {file}")
        
        with open(os.path.join(INPUT_DIR, file), "r", encoding="utf-8") as f:
            raw_text = f.read()
        
        cleaned = clean_text(raw_text)
        paragraphs = [p.strip() for p in cleaned.split("\\n") if p.strip()]
        
        file_chunks = []
        
        for para_idx, para in enumerate(paragraphs):
            if not is_reasonable_paragraph(para):
                continue
            
            doc = nlp(para)
            sentences = []
            
            for s in doc.sents:
                s = s.text.strip()
                if len(s) < 15:  # Reduced from 25 to 15 to include more sentences
                    continue
                if is_valid_sentence(s):
                    sentences.append(s)
            
            if not sentences:
                continue
            
            # Build chunks with semantic awareness
            chunks = build_chunks_improved(sentences, paragraph_text=para)
            
            # Add to file chunks for cross-linking
            for chunk in chunks:
                file_chunks.append(chunk)
        
        # Cross-link chunks from same file
        if file_chunks:
            linked_contexts = link_related_chunks(file_chunks, source_pdf)
            
            for linked_ctx in linked_contexts:
                contexts.append({
                    "id": ctx_id,
                    "source_pdf": source_pdf,
                    "context": linked_ctx["context"],
                    "related_chunks": linked_ctx["related_chunk_indices"]  # Indices relative to this file
                })
                ctx_id += 1
    
    # Save contexts
    with open(os.path.join(OUTPUT_DIR, OUTPUT_FILE), "w", encoding="utf-8") as f:
        json.dump(contexts, f, indent=2, ensure_ascii=False)
    
    print("\\n" + "="*60)
    print(f"[✓] Contexts generated: {len(contexts)}")
    print(f"[✓] Semantic chunking: {'Enabled' if USE_SEMANTIC_CHUNKING else 'Disabled'}")
    print(f"[✓] Adaptive chunking: Enabled")
    print(f"[✓] Cross-chunk linking: {'Enabled' if USE_SEMANTIC_CHUNKING else 'Disabled'}")
    print(f"[✓] Saved to {OUTPUT_DIR}/{OUTPUT_FILE}")
    print("="*60)

if __name__ == "__main__":
    main()
''')

print("✓ preprocess_improved.py created!")
```

**NOTE:** The above is a template. You need to copy the COMPLETE file content from your local `src/preprocess_improved.py` file.

---

### Step 3: Create bonito_qa_improved.py

**IMPORTANT:** Copy the ENTIRE content of `src/bonito_qa_improved.py` from your local project.

```python
# Cell 3: Create bonito_qa_improved.py
# Copy the ENTIRE content from your local src/bonito_qa_improved.py file

# Open your local file and copy ALL of it, then paste here:
with open('/kaggle/working/src/bonito_qa_improved.py', 'w', encoding='utf-8') as f:
    f.write('''[PASTE ENTIRE bonito_qa_improved.py CONTENT HERE]''')

print("✓ bonito_qa_improved.py created!")
```

---

## 🎯 Easier Method: Use File Upload

Instead of pasting code, you can:

1. **Upload files as dataset:**
   - Create a Kaggle dataset
   - Upload `preprocess_improved.py` and `bonito_qa_improved.py`
   - Add dataset to your notebook

2. **Copy from dataset:**
```python
import shutil
os.makedirs('/kaggle/working/src', exist_ok=True)
shutil.copy('/kaggle/input/your-dataset-name/src/preprocess_improved.py', 
            '/kaggle/working/src/preprocess_improved.py')
shutil.copy('/kaggle/input/your-dataset-name/src/bonito_qa_improved.py', 
            '/kaggle/working/src/bonito_qa_improved.py')
print("✓ Files copied!")
```

---

## ✅ Verify Files Created

```python
# Cell 4: Verify files exist
import os

files = [
    '/kaggle/working/src/preprocess_improved.py',
    '/kaggle/working/src/bonito_qa_improved.py'
]

for f in files:
    if os.path.exists(f):
        size = os.path.getsize(f)
        print(f"✓ {f} ({size} bytes)")
    else:
        print(f"✗ {f} NOT FOUND!")
```

---

## 🚨 Common Mistakes to Avoid

1. ❌ **Don't paste `preprocess_improved.py` code into `bonito_qa_improved.py`**
2. ❌ **Don't forget to create the directory first**
3. ❌ **Don't use wrong file paths**
4. ✅ **Do verify files exist before running**
5. ✅ **Do copy COMPLETE file content**

---

## 📝 Quick Checklist

- [ ] Created `/kaggle/working/src/` directory
- [ ] Created `preprocess_improved.py` with correct code
- [ ] Created `bonito_qa_improved.py` with correct code
- [ ] Verified both files exist
- [ ] Ready to run preprocessing!
