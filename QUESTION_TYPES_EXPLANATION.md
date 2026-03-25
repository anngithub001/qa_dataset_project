# Question Types & Similarity Groups Explanation

## Question Types

### 1. **Factual Questions** (`type: "factual"`)
- **Definition**: Direct questions that can be answered from a single context/passage
- **Example**: 
  - Q: "What is the access control mechanism for permissioned sidechains?"
  - A: "Permissioned sidechains restrict access to a pre-approved set of participants..."
- **Characteristics**: 
  - Answer is directly stated in the text
  - Requires basic reading comprehension
  - Single source of information

### 2. **Inferential Questions** (`type: "inferential"`)
- **Definition**: Questions requiring reasoning across multiple contexts or drawing conclusions
- **Example**:
  - Q: "If blockchain A uses consensus X and blockchain B uses consensus Y, which is more secure?"
  - A: Requires comparing information from multiple contexts
- **Characteristics**:
  - Requires connecting information from different parts of the document
  - Involves logical reasoning
  - Higher cognitive demand

### 3. **Aggregative Questions** (`type: "aggregative"`)
- **Definition**: Questions that combine multiple entities/concepts from across the document
- **Example**:
  - Q: "What are the three types of consensus mechanisms mentioned?"
  - A: "Proof of Work, Proof of Stake, and Byzantine Fault Tolerance"
- **Characteristics**:
  - Collects information from multiple contexts
  - Lists or enumerates items
  - Requires document-wide understanding

### 4. **Comparative Questions** (`type: "comparative"`)
- **Definition**: Questions that compare or contrast concepts across contexts
- **Example**:
  - Q: "How does permissioned blockchain differ from permissionless blockchain?"
  - A: Requires comparing features from different sections
- **Characteristics**:
  - Compares two or more concepts
  - Highlights differences or similarities
  - Cross-context analysis

## Complexity Levels

### **Low Complexity**
- Simple factual questions
- Short answers (< 10 words typically)
- Direct extraction from text
- Example: "What is blockchain?" → "A distributed ledger technology"

### **Medium Complexity**
- Questions with "what is/are", "which", "when", "where"
- Moderate answer length (10-20 words)
- Requires some understanding
- Example: "What are the components of a blockchain?" → "Blocks, transactions, consensus mechanism, and cryptographic hashing"

### **High Complexity**
- Questions with "why", "how", "explain", "analyze", "compare"
- Long, detailed answers (> 20 words)
- Requires synthesis or inference
- Example: "Why is consensus important in blockchain?" → Requires explaining the concept and its significance

## Similarity Groups (`similarity_group`)

### What are Similarity Groups?
- Groups of questions that are semantically similar (similar meaning/topic)
- Questions in the same group ask about related concepts
- Used for organizing and avoiding redundancy

### How it Works:
1. **Embedding Calculation**: Each question is converted to a vector (embedding)
2. **Similarity Measurement**: Cosine similarity compares question embeddings
3. **Grouping**: Questions with similarity ≥ 0.75 are grouped together
4. **Numbering**: Each group gets a number (1, 2, 3, etc.)

### Example:
```
Similarity Group 1:
- "What is blockchain?"
- "How does blockchain work?"
- "What are the features of blockchain?"

Similarity Group 2:
- "What is consensus mechanism?"
- "How does consensus work?"
- "What are types of consensus?"
```

### Why It Matters:
- **Organization**: Groups related questions together
- **Deduplication**: Helps identify similar questions
- **Quality Control**: Ensures question diversity
- **Dataset Balance**: Maintains variety in generated questions

## In Your Output:

```json
{
  "type": "factual",           // Question type
  "complexity": "high",        // Complexity level
  "similarity_group": 1       // Which group this question belongs to
}
```

This metadata helps:
- **Filter questions** by type or complexity
- **Organize datasets** for training
- **Balance question distribution**
- **Track question diversity**
