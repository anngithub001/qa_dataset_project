# New QA Generation Approach - Design Document

## Overview
This document outlines a completely new approach to QA generation that focuses on:
1. **Cross-context inference** - Combining information from multiple contexts
2. **Entity tracking** - Tracking entities across the entire document
3. **Question categorization** - Different question types and answer styles
4. **Image-based questions** - Generating questions from images

---

## Current Approach vs New Approach

### Current Approach (Context-Based)
- Each context → Generate QA pairs independently
- No cross-context relationships
- No entity tracking across document
- No question categorization

### New Approach (Document-Level Intelligence)
- Analyze entire document first
- Track entities, relationships, concepts across all contexts
- Generate questions that combine multiple contexts
- Categorize questions by type and complexity
- Support image-based questions

---

## Architecture Design

### Phase 1: Document Analysis & Entity Tracking

#### 1.1 Entity Extraction & Tracking
```python
class EntityTracker:
    """
    Tracks entities (people, places, concepts) across the entire document.
    """
    - Extract named entities using spaCy NER
    - Track entity mentions across contexts
    - Build entity relationship graph
    - Identify entity clusters (e.g., all kings mentioned)
```

**Example:**
- Chapter 1: "King Solomon ruled..."
- Chapter 2: "King Ezekiel was..."
- Chapter 3: "King Daniel became..."
- **Tracked**: Entity "King" → [Solomon, Ezekiel, Daniel] across contexts

#### 1.2 Cross-Context Relationship Mapping
```python
class RelationshipMapper:
    """
    Maps relationships between contexts.
    """
    - Identify semantic relationships between contexts
    - Map transitive relationships (x is y, y is z → x is z)
    - Build context dependency graph
```

**Example:**
- Context 1: "x is y"
- Context 2: "y is z"
- **Mapped**: x → y → z (transitive relationship)

#### 1.3 Concept Aggregation
```python
class ConceptAggregator:
    """
    Aggregates similar concepts across contexts.
    """
    - Group similar entities/concepts
    - Identify patterns (lists, sequences, hierarchies)
    - Create concept clusters
```

---

### Phase 2: Question Generation Strategies

#### 2.1 Question Types

```python
class QuestionType:
    # Single-context questions (current approach)
    FACTUAL = "factual"           # Direct facts from one context
    DEFINITION = "definition"     # Definitions from one context
    
    # Cross-context questions (NEW)
    AGGREGATIVE = "aggregative"   # "Who are the three kings?"
    INFERENTIAL = "inferential"   # "If x is y and y is z, what is x?"
    COMPARATIVE = "comparative"   # Compare entities across contexts
    SYNTHESIS = "synthesis"       # Combine information from multiple contexts
    
    # Image-based (NEW)
    VISUAL = "visual"             # Questions from images
```

#### 2.2 Answer Style Configuration

```python
class AnswerStyle:
    SHORT = "short"        # Brief, concise answers
    LONG = "long"          # Detailed, explanatory answers
    LIST = "list"          # List format (e.g., "Solomon, Ezekiel, Daniel")
    PARAGRAPH = "paragraph" # Full paragraph explanation
```

#### 2.3 Question Complexity Levels

```python
class ComplexityLevel:
    LOW = "low"            # Simple factual questions
    MEDIUM = "medium"      # Requires some understanding
    HIGH = "high"          # Requires synthesis/inference
```

---

### Phase 3: Question Generation Engine

#### 3.1 Aggregative Question Generator
```python
class AggregativeQuestionGenerator:
    """
    Generates questions that aggregate information across contexts.
    
    Example:
    - Input: Entity "King" with mentions [Solomon, Ezekiel, Daniel]
    - Output: "Who are the three kings mentioned in the document?"
    - Answer: "Solomon, Ezekiel, and Daniel"
    """
    
    def generate(self, entity_type: str, entity_list: List[str]) -> Dict:
        # Generate question asking for all entities of a type
        # Answer: List of all entities
```

#### 3.2 Inferential Question Generator
```python
class InferentialQuestionGenerator:
    """
    Generates questions requiring inference across contexts.
    
    Example:
    - Context 1: "x is y"
    - Context 2: "y is z"
    - Question: "What is x?"
    - Answer: "z" (inferred from both contexts)
    """
    
    def generate(self, relationship_chain: List[Dict]) -> Dict:
        # Generate question based on transitive relationships
        # Answer: Inferred from relationship chain
```

#### 3.3 Image Question Generator
```python
class ImageQuestionGenerator:
    """
    Generates questions from images in documents.
    """
    
    def extract_images(self, document_path: str) -> List[Image]:
        # Extract images from PDF/DOCX
    
    def generate_qa_from_image(self, image: Image) -> Dict:
        # Use vision model (GPT-4V, Claude Vision) to generate questions
        # Question: "What is shown in this image?"
        # Answer: Description of image content
```

---

### Phase 4: Question Organization & Filtering

#### 4.1 Similarity-Based Sorting
```python
class QuestionOrganizer:
    """
    Organizes questions by similarity.
    """
    
    def sort_by_similarity(self, questions: List[Dict]) -> List[Dict]:
        # Use semantic embeddings to group similar questions
        # Sort within groups by complexity/type
```

#### 4.2 Question Filtering
```python
class QuestionFilter:
    """
    Filters questions based on criteria.
    """
    
    def filter_by_type(self, questions: List[Dict], question_type: str) -> List[Dict]:
        # Filter by question type
    
    def filter_by_complexity(self, questions: List[Dict], level: str) -> List[Dict]:
        # Filter by complexity level
    
    def filter_by_answer_style(self, questions: List[Dict], style: str) -> List[Dict]:
        # Filter by answer style preference
```

---

## Implementation Plan

### Step 1: Entity Tracking System
1. Create `EntityTracker` class
2. Extract entities from all contexts
3. Build entity relationship graph
4. Track entity mentions across contexts

### Step 2: Cross-Context Question Generators
1. Implement `AggregativeQuestionGenerator`
2. Implement `InferentialQuestionGenerator`
3. Test with sample documents

### Step 3: Question Categorization
1. Add question type classification
2. Add complexity level detection
3. Add answer style configuration

### Step 4: Image Support
1. Add image extraction from documents
2. Integrate vision model (GPT-4V or Claude Vision)
3. Generate image-based questions

### Step 5: Question Organization
1. Implement similarity-based sorting
2. Add filtering capabilities
3. Create question grouping/clustering

---

## Example Workflow

### Input Document:
```
Chapter 1: "King Solomon ruled wisely."
Chapter 2: "King Ezekiel was known for his strength."
Chapter 3: "King Daniel became famous for his wisdom."
```

### Processing:
1. **Entity Tracking**: 
   - Entity: "King" → [Solomon, Ezekiel, Daniel]
   - Locations: Chapter 1, 2, 3

2. **Question Generation**:
   - **Aggregative**: "Who are the three kings mentioned?" → "Solomon, Ezekiel, Daniel"
   - **Factual (per context)**: "Who ruled wisely?" → "King Solomon"
   - **Comparative**: "Which king was known for strength?" → "King Ezekiel"

3. **Organization**:
   - Group by similarity
   - Sort by complexity
   - Filter by answer style

---

## Configuration Options

```python
config = {
    "question_types": ["aggregative", "inferential", "factual", "visual"],
    "answer_style": "short",  # or "long", "list", "paragraph"
    "complexity_levels": ["low", "medium", "high"],
    "enable_cross_context": True,
    "enable_image_questions": True,
    "similarity_threshold": 0.7,
    "max_entities_per_question": 5
}
```

---

## Benefits of New Approach

1. **More Intelligent Questions**: Questions that require understanding the entire document
2. **Better Coverage**: Aggregative questions cover multiple contexts
3. **Flexible Output**: Configurable answer styles and question types
4. **Image Support**: Can generate questions from visual content
5. **Better Organization**: Questions sorted by similarity and complexity

---

## Next Steps

1. **Confirm Requirements**: Review this design with stakeholders
2. **Prioritize Features**: Which features are most important?
3. **Start Implementation**: Begin with entity tracking system
4. **Iterate**: Build incrementally and test with real documents
