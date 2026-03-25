# Document-Level QA Generation - Architecture & Workflow

## Overview
This document outlines the architecture and workflow for the new document-level QA generation approach that analyzes entire documents, tracks entities across contexts, and generates intelligent cross-context questions.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    DOCUMENT INPUT                                │
│         (PDF, DOCX, TXT, HTML, XLSX, PPTX, RTF, XML)           │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 1: DOCUMENT PROCESSING                       │
├─────────────────────────────────────────────────────────────────┤
│  • Extract text from all document formats                       │
│  • Extract images from documents                                │
│  • Extract tables and structured data                           │
│  • Create initial text chunks/contexts                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 2: DOCUMENT ANALYSIS                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐│
│  │ Entity Tracker   │  │ Relationship     │  │ Concept       ││
│  │                  │  │ Mapper           │  │ Aggregator    ││
│  │ • Extract named  │  │ • Map semantic   │  │ • Group       ││
│  │   entities       │  │   relationships  │  │   similar     ││
│  │ • Track entities │  │ • Identify       │  │   concepts    ││
│  │   across contexts│  │   transitive     │  │ • Create      ││
│  │ • Build entity   │  │   relationships  │  │   clusters    ││
│  │   graph          │  │ • Build context   │  │ • Identify    ││
│  │                  │  │   dependency      │  │   patterns    ││
│  └──────────────────┘  └──────────────────┘  └──────────────┘│
│                                                                  │
│  Output:                                                         │
│  • Entity database (all entities with their contexts)          │
│  • Relationship graph (how contexts relate)                      │
│  • Concept clusters (grouped similar concepts)                 │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 3: QUESTION GENERATION                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐│
│  │ Single-Context  │  │ Cross-Context    │  │ Aggregative   ││
│  │ Generator       │  │ Generator        │  │ Generator     ││
│  │                 │  │                  │  │               ││
│  │ • Factual Qs    │  │ • Inferential Qs │  │ • Entity      ││
│  │ • Definition Qs │  │ • Transitive Qs  │  │   aggregation ││
│  │ • Process Qs    │  │ • Comparative Qs │  │ • List Qs     ││
│  └──────────────────┘  └──────────────────┘  └──────────────┘│
│                                                                  │
│  ┌──────────────────┐  ┌──────────────────┐                   │
│  │ Image Question   │  │ Answer Style     │                   │
│  │ Generator       │  │ Controller       │                   │
│  │                 │  │                  │                   │
│  │ • Extract images│  │ • Short answers  │                   │
│  │ • Vision model  │  │ • Long answers   │                   │
│  │ • Generate Qs   │  │ • List format    │                   │
│  └──────────────────┘  └──────────────────┘                   │
│                                                                  │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 4: QUALITY CONTROL                           │
├─────────────────────────────────────────────────────────────────┤
│  • Answer verification (semantic similarity)                   │
│  • Quality scoring (multi-factor)                              │
│  • Duplicate detection (semantic deduplication)                │
│  • Answer enhancement (improve incomplete answers)              │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              PHASE 5: QUESTION ORGANIZATION                     │
├─────────────────────────────────────────────────────────────────┤
│  • Categorize by type (factual, inferential, aggregative)      │
│  • Categorize by complexity (low, medium, high)               │
│  • Sort by similarity (group similar questions)                │
│  • Filter by user preferences                                  │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    OUTPUT                                        │
│  • QA pairs in JSON/CSV/Excel format                           │
│  • Organized by category and similarity                        │
│  • With metadata (type, complexity, answer style)              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Detailed Workflow

### Step 1: Document Input & Processing
**Input:** Document files (PDF, DOCX, TXT, HTML, XLSX, PPTX, RTF, XML)

**Process:**
1. Extract all text content from document
2. Extract all images from document
3. Extract tables and structured data
4. Create initial text chunks/contexts (for reference, but not for independent QA generation)

**Output:** 
- Raw text content
- Extracted images
- Initial context chunks

---

### Step 2: Document Analysis

#### 2.1 Entity Tracking
**Process:**
- Use NLP (spaCy NER) to extract named entities from entire document
- Track each entity: where it appears, how many times, in which contexts
- Build entity database: Entity → List of contexts where it appears
- Identify entity types: Person, Location, Organization, Concept, etc.

**Example Tracking:**
```
Entity: "King"
  - Context 1: "King Solomon ruled..."
  - Context 2: "King Ezekiel was..."
  - Context 3: "King Daniel became..."
  
Entity Cluster: [Solomon, Ezekiel, Daniel]
```

#### 2.2 Relationship Mapping
**Process:**
- Analyze semantic relationships between contexts
- Identify transitive relationships (x is y, y is z → x is z)
- Build context dependency graph
- Map concept relationships across contexts

**Example Mapping:**
```
Context 1: "x is y"
Context 2: "y is z"
Relationship: x → y → z (transitive chain)
```

#### 2.3 Concept Aggregation
**Process:**
- Group similar entities/concepts together
- Identify patterns (lists, sequences, hierarchies)
- Create concept clusters
- Identify important topics across document

**Output:**
- Entity database with all entities and their contexts
- Relationship graph showing how contexts relate
- Concept clusters (grouped similar concepts)

---

### Step 3: Question Generation

#### 3.1 Single-Context Questions (Traditional)
**Process:**
- Generate factual questions from individual contexts
- Generate definition questions
- Generate process/mechanism questions

**Use Case:** Basic questions that can be answered from one context

#### 3.2 Cross-Context Questions (NEW)
**Process:**
- Use relationship graph to identify related contexts
- Generate inferential questions requiring multiple contexts
- Generate transitive questions (x is y, y is z → what is x?)
- Generate comparative questions across contexts

**Use Case:** Questions requiring understanding of relationships between contexts

#### 3.3 Aggregative Questions (NEW)
**Process:**
- Use entity database to find entity clusters
- Generate questions that aggregate entities from multiple contexts
- Generate list questions (who are all the X mentioned?)
- Generate summary questions

**Use Case:** Questions that combine information about same entity from different places

#### 3.4 Image Questions (NEW)
**Process:**
- Extract images from document
- Use vision model (GPT-4V, Claude Vision, or similar) to analyze images
- Generate questions about image content
- Generate answers describing image

**Use Case:** Questions about visual content in documents

#### 3.5 Answer Style Configuration
**Process:**
- User specifies answer style preference (short/long/list/paragraph)
- Generate answers according to style
- Same question, different answer formats based on preference

**Use Case:** Flexible output for different use cases

---

### Step 4: Quality Control

**Process:**
1. **Answer Verification:** Check if answer is semantically similar to relevant contexts
2. **Quality Scoring:** Multi-factor scoring (question structure, answer completeness, verification score)
3. **Duplicate Detection:** Remove semantically similar questions
4. **Answer Enhancement:** Improve incomplete or circular answers

**Output:** High-quality QA pairs that pass all quality checks

---

### Step 5: Question Organization

**Process:**
1. **Categorize by Type:**
   - Factual (single-context)
   - Inferential (cross-context)
   - Aggregative (entity aggregation)
   - Visual (image-based)

2. **Categorize by Complexity:**
   - Low: Simple factual questions
   - Medium: Requires some understanding
   - High: Requires synthesis/inference

3. **Sort by Similarity:**
   - Use embeddings to measure question similarity
   - Group similar questions together
   - Organize within groups

4. **Filter by Preferences:**
   - Filter by type
   - Filter by complexity
   - Filter by answer style

**Output:** Organized, categorized, sorted QA pairs

---

## Component Architecture

### Core Components

#### 1. DocumentProcessor
- **Responsibility:** Extract text, images, tables from documents
- **Input:** Document files
- **Output:** Raw text, images, structured data

#### 2. EntityTracker
- **Responsibility:** Track entities across entire document
- **Input:** All text content
- **Output:** Entity database with entity → contexts mapping

#### 3. RelationshipMapper
- **Responsibility:** Map relationships between contexts
- **Input:** All contexts + entity database
- **Output:** Relationship graph

#### 4. ConceptAggregator
- **Responsibility:** Group similar concepts, identify patterns
- **Input:** Entity database + contexts
- **Output:** Concept clusters

#### 5. QuestionGenerators
- **SingleContextGenerator:** Traditional context-based questions
- **CrossContextGenerator:** Questions requiring multiple contexts
- **AggregativeGenerator:** Questions aggregating entities
- **ImageGenerator:** Questions from images

#### 6. AnswerStyleController
- **Responsibility:** Control answer format (short/long/list/paragraph)
- **Input:** Questions + style preference
- **Output:** Answers in requested format

#### 7. QualityController
- **AnswerVerifier:** Verify answer relevance
- **QualityScorer:** Score QA pairs
- **DuplicateDetector:** Remove duplicates
- **AnswerEnhancer:** Improve incomplete answers

#### 8. QuestionOrganizer
- **Responsibility:** Categorize, sort, filter questions
- **Input:** All QA pairs
- **Output:** Organized QA pairs

---

## Data Flow

```
Document Files
    ↓
DocumentProcessor (extract text, images)
    ↓
EntityTracker (track entities across document)
    ↓
RelationshipMapper (map context relationships)
    ↓
ConceptAggregator (group concepts)
    ↓
QuestionGenerators (generate different types of questions)
    ↓
AnswerStyleController (format answers)
    ↓
QualityController (verify, score, enhance)
    ↓
QuestionOrganizer (categorize, sort, filter)
    ↓
Final QA Dataset
```

---

## Key Differences from Current Approach

| Current Approach | New Approach |
|-----------------|--------------|
| Process contexts independently | Analyze entire document first |
| No entity tracking | Track entities across all contexts |
| No cross-context relationships | Map relationships between contexts |
| Single-context questions only | Multiple question types (single, cross, aggregative) |
| No image support | Generate questions from images |
| Fixed answer format | Configurable answer styles |
| No question categorization | Categorize by type and complexity |
| Random question order | Organized by similarity |

---

## Benefits

1. **More Intelligent Questions:** Questions that require understanding entire document
2. **Better Coverage:** Aggregative questions cover multiple contexts
3. **Flexible Output:** Configurable answer styles and question types
4. **Image Support:** Can generate questions from visual content
5. **Better Organization:** Questions sorted by similarity and complexity
6. **Comprehensive Understanding:** Questions reflect document-level understanding

---

## Implementation Phases

### Phase 1: Foundation
- Entity tracking system
- Relationship mapping
- Basic cross-context question generation

### Phase 2: Advanced Features
- Aggregative question generation
- Answer style configuration
- Question categorization

### Phase 3: Enhancement
- Image question generation
- Advanced similarity sorting
- Quality improvements

---

## Technical Stack

- **NLP:** spaCy (entity extraction), sentence-transformers (embeddings)
- **LLM:** Groq API / Mistral Codestral (for code documents) / GPT-4V (for images)
- **Vision:** GPT-4V or Claude Vision (for image analysis)
- **Similarity:** Cosine similarity on embeddings
- **Document Processing:** unstructured library (existing)

---

This architecture provides a complete document-level approach to QA generation that goes beyond individual contexts to create intelligent, comprehensive question-answer pairs.
