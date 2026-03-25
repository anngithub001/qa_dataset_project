# Topic Extraction - How It Works

## How to See Topics Being Extracted

### 1. **Backend Terminal Logs**
When you generate QA pairs, you'll see detailed logs in your Flask terminal:

```
[*] Extracting topics from document headings...
[✓] Found 8 topics from headings
    Sample headings: ['Blockchain Structure', 'Proof of Work', 'Cryptocurrency Exchanges']

[*] Extracting topics using TF-IDF key phrases...
[✓] Found 12 topics from key phrases
    Sample key phrases: ['hash function', 'consensus mechanism', 'decentralized exchange']

[*] Extracting topics from entity clusters...
[✓] Found 5 topics from entities
    Sample entities: ['Bitcoin', 'Ethereum', 'SHA-256']

[*] Extracting topics from concept clusters...
[✓] Found 3 topics from concepts
    Sample concepts: ['cryptographic security', 'mining process', 'transaction validation']

[*] Cleaning and filtering 28 raw topics...
[✓] After cleaning: 22 topics remain

[*] Prioritizing topics (max: 20)...
    Priority order: 1) Headings, 2) TF-IDF key phrases, 3) Entities, 4) Concepts
[✓] Selected 20 prioritized topics

[*] Validating topics against document content...
[ℹ] Rejected 2 topics (not found in document content)

[✓] Final topic list (18 topics):
    1. Blockchain Structure
    2. Proof of Work
    3. Cryptocurrency Exchanges
    ...
```

### 2. **JSON Output**
Topics are included in the output JSON under `metadata.coverage.topic_distribution`:

```json
{
  "metadata": {
    "coverage": {
      "topics_identified": 18,
      "topic_distribution": {
        "Blockchain Structure": 4,
        "Proof of Work": 3,
        "Cryptocurrency Exchanges": 5
      }
    }
  }
}
```

### 3. **Coverage Dashboard**
The visual dashboard shows all extracted topics in the "Topic Status" table.

---

## How Topics Are Selected (4 Methods)

### **Method 1: Document Headings** (Highest Priority)
- **What it does**: Extracts headings/titles from PDF structure
- **How**: Uses `unstructured` library to identify title/heading elements
- **Why**: Headings are explicit topic markers in documents
- **Example**: "Blockchain Structure", "Proof of Work", "Cryptocurrency Exchanges"

**Criteria**:
- Must be 10-150 characters long
- Must have 3-12 words
- Must start with capital letter or number
- **Rejects**: Numbered labels ending with colon (e.g., "1. High Speed:")

### **Method 2: TF-IDF Key Phrases** (Second Priority)
- **What it does**: Finds important phrases using Term Frequency-Inverse Document Frequency
- **How**: Analyzes all document text, calculates word importance
- **Why**: Identifies frequently mentioned concepts that may not be headings
- **Example**: "hash function", "consensus mechanism", "decentralized exchange"

**Criteria**:
- Phrases that appear frequently across contexts
- Top 15 most important phrases by TF-IDF score
- Must be meaningful (not stop words)

### **Method 3: Entity Clusters** (Third Priority)
- **What it does**: Extracts named entities (people, organizations, products, etc.)
- **How**: Uses spaCy NER (Named Entity Recognition)
- **Why**: Important entities often represent key topics
- **Example**: "Bitcoin", "Ethereum", "SHA-256", "ECDSA"

**Criteria**:
- Important entity types: ORG, PERSON, GPE, PRODUCT, EVENT, WORK_OF_ART
- Entities mentioned multiple times across contexts
- Top entities by frequency

### **Method 4: Concept Clusters** (Fourth Priority)
- **What it does**: Groups similar concepts and identifies patterns
- **How**: Uses embeddings to cluster related concepts
- **Why**: Identifies abstract topics that span multiple contexts
- **Example**: "cryptographic security", "mining process", "transaction validation"

**Criteria**:
- Concepts that appear in multiple contexts
- Clustered by semantic similarity
- Top 10 concept clusters

---

## Topic Selection Criteria (Filtering & Prioritization)

### **Step 1: Collection**
- All 4 methods extract topics
- Combined into a single set (removes duplicates)

### **Step 2: Cleaning**
Topics are filtered if they:
- ❌ Are too short (< 5 chars) or too long (> 150 chars)
- ❌ Are sentence fragments (incomplete phrases)
- ❌ Are numbered section labels ending with colon (e.g., "1. High Speed:")
- ❌ Are too generic (single words like "applications", "features")
- ❌ Have < 2 meaningful words
- ❌ Are duplicates (case-insensitive)

### **Step 3: Prioritization**
Topics are sorted by priority:
1. **Headings** (from Method 1) - Highest priority
2. **TF-IDF Key Phrases** (from Method 2) - Second priority
3. **Entities** (from Method 3) - Third priority
4. **Concepts** (from Method 4) - Fourth priority

### **Step 4: Validation**
Final check:
- ✅ Topic must exist in document content
- ✅ At least 2 key words from topic must appear in document
- ✅ Rejects false positives from extraction errors

### **Step 5: Limiting**
- Maximum topics: **20** (configurable via `max_topics` parameter)
- Takes top N topics based on priority order

---

## Example: Topic Selection Process

**Input Document**: PDF about blockchain technology

**Step 1 - Extraction**:
- Headings: ["Blockchain Structure", "Proof of Work", "Mining Process"]
- TF-IDF: ["hash function", "consensus", "cryptocurrency", "decentralized"]
- Entities: ["Bitcoin", "Ethereum", "SHA-256"]
- Concepts: ["cryptographic security", "transaction validation"]

**Step 2 - Cleaning**:
- Removes: "1. High Speed:" (numbered label with colon)
- Removes: "applications" (too generic)
- Removes: "thoroughly" (fragment)

**Step 3 - Prioritization**:
1. Blockchain Structure (heading)
2. Proof of Work (heading)
3. Mining Process (heading)
4. hash function (TF-IDF)
5. consensus (TF-IDF)
6. cryptocurrency (TF-IDF)
7. decentralized (TF-IDF)
8. Bitcoin (entity)
9. Ethereum (entity)
10. SHA-256 (entity)
11. cryptographic security (concept)
12. transaction validation (concept)

**Step 4 - Validation**:
- Checks each topic appears in document
- Rejects if key words not found

**Step 5 - Final List**:
- Top 20 topics (or fewer if document is small)

---

## How to Verify Topics

### **Check Terminal Logs**
Look for:
```
[✓] Final topic list (N topics):
    1. Topic Name
    2. Topic Name
    ...
```

### **Check JSON Output**
```json
"metadata": {
  "coverage": {
    "topics_identified": 18,
    "topic_distribution": {
      "Topic Name": 5,  // Number of questions covering this topic
      ...
    }
  }
}
```

### **Check Coverage Dashboard**
- Visual table showing all topics
- Question count per topic
- Status (Good/Missing)

---

## Why Some Topics Might Be Missing

1. **Document Structure**: If PDF has no clear headings, fewer topics from Method 1
2. **Content Quality**: If text is fragmented, TF-IDF may extract poor phrases
3. **Entity Recognition**: If document has few named entities, Method 3 yields fewer topics
4. **Validation**: Topics that don't appear in document content are rejected
5. **Filtering**: Incomplete or generic topics are filtered out

---

## Configuration

You can adjust topic extraction in `pipeline.py`:

```python
topic_extractor = TopicExtractor(max_topics=20)  # Change max topics
```

Default: **20 topics maximum**
