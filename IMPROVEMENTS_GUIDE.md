# Improvements Guide

This guide explains the improvements made to the QA dataset generation pipeline.

## 🚀 New Features

### 1. **Semantic Chunking** (`preprocess_improved.py`)
- **What it does**: Uses sentence embeddings to find natural topic boundaries
- **How it works**: 
  - Calculates embeddings for each sentence
  - Finds low-similarity points between consecutive sentences (semantic breaks)
  - Splits chunks at these natural boundaries instead of arbitrary token limits
- **Benefits**: 
  - Preserves meaning better by splitting at topic boundaries
  - Reduces fragmentation of related information
  - More coherent contexts for QA generation

### 2. **Adaptive Chunking** (`preprocess_improved.py`)
- **What it does**: Adjusts chunk size based on content complexity
- **How it works**:
  - Analyzes average sentence length, paragraph length, number of sentences
  - Complex content → larger chunks (up to 500 tokens)
  - Simple content → smaller chunks (minimum 150 tokens)
- **Benefits**:
  - Better handling of complex vs. simple content
  - Prevents over-chunking simple paragraphs
  - Allows larger chunks for dense information

### 3. **Cross-Chunk Linking** (`preprocess_improved.py`)
- **What it does**: Tracks relationships between chunks from the same document
- **How it works**:
  - Calculates semantic similarity between all chunks
  - Links chunks with similarity > 0.8
  - Stores related chunk indices
- **Benefits**:
  - Can be used to generate cross-chunk questions
  - Helps understand document structure
  - Enables future multi-context QA generation

### 4. **Multiple Diverse QA Pairs** (`bonito_qa_improved.py`)
- **What it does**: Generates 2-3 diverse questions per context
- **How it works**:
  - Uses different question aspects (fact, process, comparison, example, cause, definition)
  - Varies prompts based on aspect and pair number
  - Uses temperature sampling for diversity
- **Benefits**:
  - 2-3x more QA pairs from same contexts
  - More diverse question types
  - Better dataset coverage

### 5. **Answer Verification** (`bonito_qa_improved.py`)
- **What it does**: Verifies answers are semantically related to context
- **How it works**:
  - Calculates semantic similarity between answer and context
  - Rejects answers with similarity < 0.3 (too generic/unrelated)
  - Provides similarity score for each pair
- **Benefits**:
  - Filters out incorrect/unrelated answers
  - Improves dataset quality
  - Provides quality metrics

### 6. **Quality Scoring** (`bonito_qa_improved.py`)
- **What it does**: Scores each QA pair on quality (0-1)
- **How it works**:
  - Question quality (40%): length, completeness
  - Answer quality (40%): length, completeness
  - Verification score (20%): semantic similarity
- **Benefits**:
  - Enables filtering by quality threshold
  - Provides quality metrics for analysis
  - Helps identify best pairs

## 📋 How to Use

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Run Improved Preprocessing
```bash
python src/preprocess_improved.py
```

This will:
- Generate contexts with semantic chunking
- Apply adaptive chunk sizing
- Create cross-chunk links
- Save to `output/contexts/contexts.json`

### Step 3: Run Improved QA Generation
```bash
python src/bonito_qa_improved.py
```

This will:
- Generate 2 QA pairs per context (configurable)
- Verify answers using semantic similarity
- Score quality of each pair
- Save to `output/bonito_dataset/bonito_qa_pairs_improved.json`

## ⚙️ Configuration

### Preprocessing (`preprocess_improved.py`)
```python
USE_SEMANTIC_CHUNKING = True  # Enable/disable semantic chunking
SEMANTIC_SIMILARITY_THRESHOLD = 0.7  # Lower = more splits
MIN_TOKENS = 150  # Minimum chunk size
MAX_TOKENS = 400  # Maximum chunk size (adaptive)
QA_PAIRS_PER_CONTEXT = 2  # Number of QA pairs per context
```

### QA Generation (`bonito_qa_improved.py`)
```python
QA_PAIRS_PER_CONTEXT = 2  # Generate 2-3 diverse questions
USE_ANSWER_VERIFICATION = True  # Enable answer verification
MIN_ANSWER_SIMILARITY = 0.3  # Minimum similarity threshold
TEMPERATURE = 0.8  # Higher = more diverse questions
```

## 📊 Output Format

### Improved Contexts (`contexts.json`)
```json
{
  "id": 0,
  "source_pdf": "sample.pdf",
  "context": "Text content...",
  "related_chunks": [1, 5, 8]  // Indices of related chunks
}
```

### Improved QA Pairs (`bonito_qa_pairs_improved.json`)
```json
{
  "metadata": {
    "model_used": "google/flan-t5-base",
    "qa_pairs_per_context": 2,
    "answer_verification": true,
    "total_pairs": 336,
    "stats": {
      "total_attempted": 400,
      "verified": 336,
      "rejected": 50,
      "duplicates": 14
    }
  },
  "data": [
    {
      "id": "0_0",
      "source_pdf": "sample.pdf",
      "input": "Context text...",
      "instruction": "Question?",
      "response": "Answer.",
      "task_type": "extractive_qa",
      "quality_score": 0.85,
      "verification_similarity": 0.72,
      "is_list_question": false
    }
  ]
}
```

## 🎯 Expected Improvements

1. **Better Meaning Preservation**: Semantic chunking reduces fragmentation
2. **2-3x More QA Pairs**: Multiple questions per context
3. **Higher Quality**: Answer verification filters bad pairs
4. **Better Diversity**: Aspect-based question generation
5. **Quality Metrics**: Scores help identify best pairs
6. **Adaptive Sizing**: Handles complex vs. simple content better

## 🔄 Migration from Old Scripts

### Old → New
- `preprocess.py` → `preprocess_improved.py`
- `bonito_qa_only.py` → `bonito_qa_improved.py`

### Output Files
- Old: `bonito_qa_pairs.json`
- New: `bonito_qa_pairs_improved.json`

You can run both versions and compare results!

## ⚠️ Notes

- Semantic chunking requires `sentence-transformers` (already in requirements)
- First run will download embedding models (~80MB)
- Answer verification adds ~10-20% processing time
- Multiple QA pairs per context increases generation time proportionally

## 🐛 Troubleshooting

**Issue**: "Could not load semantic model"
- **Solution**: Run `pip install sentence-transformers scikit-learn`

**Issue**: "Out of memory"
- **Solution**: Set `USE_SEMANTIC_CHUNKING = False` in `preprocess_improved.py`

**Issue**: "Too many rejected answers"
- **Solution**: Lower `MIN_ANSWER_SIMILARITY` in `bonito_qa_improved.py` (e.g., 0.2)
