# Training Formats Research for SQL Generation Models

## Overview
This document lists common training data formats used for training SQL generation models (text-to-SQL). Each format has different structures and use cases.

---

## Format 1: Conversation Format (ChatML / OpenAI Format)

### Description
Multi-turn conversation format with system, user, and assistant roles. Most commonly used for chat-based SQL generation models.

### Structure
```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are a system that converts natural language questions into SQL queries."
    },
    {
      "role": "user",
      "content": "Database Schema:\nusers(id, name, email, created_at)\n\nQuestion:\nGet all users created this month"
    },
    {
      "role": "assistant",
      "content": "SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);"
    }
  ]
}
```

### Use Cases
- Training chat-based SQL assistants
- OpenAI GPT models
- Claude models
- Llama chat models

### Advantages
- Supports multi-turn conversations
- Clear role separation
- Industry standard format

---

## Format 2: Question-Answer Format (Spider Dataset Style)

### Description
Simple question-answer pairs with schema information. Used by Spider Dataset and WikiSQL benchmarks.

### Structure
```json
{
  "db_id": "company_management",
  "question": "Get all users created this month",
  "query": "SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);",
  "schema": {
    "tables": [
      {
        "table_name": "users",
        "columns": [
          {"name": "id", "type": "INTEGER"},
          {"name": "name", "type": "VARCHAR"},
          {"name": "email", "type": "VARCHAR"},
          {"name": "created_at", "type": "DATETIME"}
        ]
      }
    ]
  }
}
```

### Use Cases
- Spider Dataset format
- WikiSQL format
- Benchmark datasets
- Research papers

### Advantages
- Simple structure
- Easy to parse
- Widely used in research

---

## Format 3: Alpaca Format

### Description
Instruction-following format popularized by Stanford Alpaca. Used for fine-tuning instruction-following models.

### Structure
```json
{
  "instruction": "Convert the following natural language question into a SQL query.",
  "input": "Database Schema:\nusers(id, name, email, created_at)\n\nQuestion: Get all users created this month",
  "output": "SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);"
}
```

### Use Cases
- Alpaca models
- Instruction-following fine-tuning
- LLaMA fine-tuning

### Advantages
- Clear instruction structure
- Good for single-turn tasks
- Popular in open-source community

---

## Format 4: ShareGPT Format

### Description
Conversation format used by ShareGPT dataset. Similar to ChatML but with different structure.

### Structure
```json
{
  "conversations": [
    {
      "from": "system",
      "value": "You are a SQL query generator."
    },
    {
      "from": "human",
      "value": "Database Schema:\nusers(id, name, email, created_at)\n\nQuestion: Get all users created this month"
    },
    {
      "from": "gpt",
      "value": "SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);"
    }
  ]
}
```

### Use Cases
- ShareGPT dataset
- Vicuna models
- Open-source chat models

### Advantages
- Simple conversation structure
- Easy to convert from/to other formats

---

## Format 5: OASST Format (OpenAssistant)

### Description
Tree-structured conversation format used by OpenAssistant project.

### Structure
```json
{
  "text": "Database Schema:\nusers(id, name, email, created_at)\n\nQuestion: Get all users created this month",
  "role": "prompter",
  "lang": "en",
  "replies": [
    {
      "text": "SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);",
      "role": "assistant",
      "lang": "en"
    }
  ]
}
```

### Use Cases
- OpenAssistant models
- Tree-structured conversations
- Multi-branch dialogues

### Advantages
- Supports branching conversations
- Good for complex interactions

---

## Format 6: JSONL Format (One JSON per Line)

### Description
JSON Lines format - one JSON object per line. Used for streaming and large datasets.

### Structure (JSONL file)
```jsonl
{"messages": [{"role": "system", "content": "You are a SQL generator"}, {"role": "user", "content": "Get all users"}, {"role": "assistant", "content": "SELECT * FROM users;"}]}
{"messages": [{"role": "system", "content": "You are a SQL generator"}, {"role": "user", "content": "Count active users"}, {"role": "assistant", "content": "SELECT COUNT(*) FROM users WHERE status = 'active';"}]}
```

### Use Cases
- Large dataset training
- Streaming data processing
- HuggingFace datasets
- Most training pipelines

### Advantages
- Efficient for large datasets
- Easy to stream
- Standard format for ML training

---

## Format 7: Custom Template Format

### Description
User-defined template format. Allows users to specify their own structure.

### Structure (Configurable)
```json
{
  "template": "{{system_prompt}}\n\n{{schema}}\n\n{{question}}\n\n{{sql}}",
  "data": {
    "system_prompt": "You are a SQL generator",
    "schema": "users(id, name, email)",
    "question": "Get all users",
    "sql": "SELECT * FROM users;"
  }
}
```

### Use Cases
- Custom model training
- Specific requirements
- Experimental formats

### Advantages
- Maximum flexibility
- User-defined structure
- Adaptable to any model

---

## Format Comparison Table

| Format | Complexity | Multi-turn | Industry Use | Best For |
|--------|-----------|------------|--------------|----------|
| Conversation (ChatML) | Medium | Yes | High | Chat models |
| Question-Answer | Low | No | High | Benchmarks |
| Alpaca | Low | No | Medium | Instruction models |
| ShareGPT | Medium | Yes | Medium | Open-source |
| OASST | High | Yes | Low | Complex dialogues |
| JSONL | Low | Depends | Very High | Training pipelines |
| Custom Template | Variable | Depends | Low | Custom needs |

---

## Recommended Formats to Support

### Priority 1 (Must Have)
1. **Conversation Format (ChatML)** - Most common for chat models
2. **JSONL Format** - Standard for training pipelines
3. **Question-Answer Format** - Compatible with Spider/WikiSQL

### Priority 2 (Should Have)
4. **Alpaca Format** - Popular in open-source community
5. **ShareGPT Format** - Used by many models

### Priority 3 (Nice to Have)
6. **OASST Format** - For advanced use cases
7. **Custom Template** - For flexibility

---

## Implementation Notes

### For Each Format:
1. Create a format template/class
2. Support conversion between formats
3. Validate format structure
4. Support both single and batch generation
5. Include schema information in all formats

### Schema Information Should Include:
- Table names
- Column names and types
- Primary keys
- Foreign keys
- Relationships
- Sample data (optional)

---

## Example: Multi-Format Output

### Input (Same for all formats):
- Schema: `users(id, name, email, created_at)`
- Question: "Get all users created this month"
- SQL: `SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);`

### Output in Different Formats:

**Conversation Format:**
```json
{"messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
```

**Question-Answer Format:**
```json
{"question": "...", "query": "...", "schema": {...}}
```

**Alpaca Format:**
```json
{"instruction": "...", "input": "...", "output": "..."}
```

---

## Next Steps

1. Implement format generators for each format
2. Create format selector in frontend
3. Add format validation
4. Support format conversion
5. Add JSONL export for all formats
