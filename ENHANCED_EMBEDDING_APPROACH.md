# Enhanced Embedding/Vectorization Approach - Implementation Summary

## Overview

This document describes the enhanced embedding-based QA generation approach that uses vector databases for dynamic context retrieval.

## Key Components

### 1. Vector Database (`utils/vector_database.py`)
- Stores chunk embeddings for fast similarity search
- Supports cosine similarity calculation
- In-memory implementation (can be extended to use Chroma/FAISS)

### 2. Embedding Generator (`utils/embedding_generator.py`)
- Converts text chunks to embeddings using sentence-transformers
- Default model: `all-MiniLM-L6-v2`
- Supports batch processing for efficiency

### 3. Similarity Search Engine (`utils/similarity_search.py`)
- Indexes all chunks in vector database
- Finds similar chunks using embedding similarity
- Supports query by chunk ID or text

### 4. Enhanced GroqGenerator
- Updated to support embedding-based context retrieval
- Automatically finds and combines similar chunks
- Maintains backward compatibility with old approach

### 5. Enhanced Pipeline
- New method: `generate_qa_enhanced_embedding()`
- Integrates entity tracking
- Supports configurable answer styles
- Organizes questions by type and similarity

## How It Works

### Workflow

1. **Process Documents**: Extract text and create chunks
2. **Generate Embeddings**: Convert all chunks to embeddings
3. **Index in Vector Database**: Store embeddings for fast search
4. **For Each Chunk**:
   - Find top-K similar chunks using embeddings
   - Combine current chunk + similar chunks
   - Generate questions from combined context
5. **Entity Tracking**: Track entities across contexts (optional)
6. **Organize**: Categorize and sort questions
7. **Output**: Save QA pairs

### Key Features

- **Dynamic Retrieval**: Finds similar chunks on-demand during generation
- **Cross-Context Questions**: Automatically generates questions using multiple contexts
- **Entity Tracking**: Tracks entities across entire document
- **Configurable**: Answer styles, similarity thresholds, top-K retrieval

## Usage

### Basic Usage

```python
from qa_dataset_generator import QADatasetPipeline

pipeline = QADatasetPipeline(groq_api_key="your-key")

result = pipeline.generate_qa_enhanced_embedding(
    pdf_paths=["doc1.pdf"],
    target_total=50,
    answer_style="short",
    enable_entity_tracking=True,
    embedding_top_k=3,
    embedding_similarity_threshold=0.7
)
```

### Configuration Options

- `embedding_top_k`: Number of similar chunks to retrieve (default: 3)
- `embedding_similarity_threshold`: Minimum similarity score (default: 0.7)
- `enable_entity_tracking`: Track entities across contexts (default: True)
- `answer_style`: "short", "long", "list", or "paragraph" (default: "short")
- `organize_questions`: Organize by type and similarity (default: True)

## Benefits

1. **Automatic Cross-Context Discovery**: Finds related chunks automatically
2. **Better Question Quality**: Questions use information from multiple contexts
3. **Scalable**: Vector database handles large documents efficiently
4. **Flexible**: Can adjust similarity thresholds dynamically
5. **Entity-Aware**: Tracks entities for better context understanding

## Requirements

- `sentence-transformers`: For embedding generation
- `numpy`: For vector operations
- `spaCy`: For entity tracking (optional)
- Existing dependencies (Groq API, etc.)

## Next Steps

- [ ] Add image processing support
- [ ] Add image question generation
- [ ] Update frontend to support new approach
- [ ] Add vector database persistence (optional)
- [ ] Performance optimization for large documents
