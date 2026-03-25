# SQL Dataset Generator - System Architecture

## Overview
This document describes the architecture for the configurable SQL dataset generator that will be added alongside the existing document QA generator.

---

## System Architecture

### High-Level Flow
```
User Input (Schema)
    ↓
Schema Extractor
    ↓
NL Question Generator
    ↓
SQL Query Generator
    ↓
SQL Validator
    ↓
Format Converter (Training Format)
    ↓
Export Handler (JSON/JSONL/Excel)
    ↓
Output Files
```

---

## Component Architecture

### 1. Backend Components

#### 1.1 Schema Extractor (`sql_generator/schema/`)
- **Purpose**: Extract database schema from various sources
- **Input**: SQL file, database connection, or manual schema entry
- **Output**: Structured schema object (tables, columns, relationships)
- **Modules**:
  - `schema_parser.py` - Parse SQL DDL files
  - `db_connector.py` - Connect to databases and extract schema
  - `schema_validator.py` - Validate schema structure

#### 1.2 NL Question Generator (`sql_generator/generators/`)
- **Purpose**: Generate natural language questions from schema
- **Input**: Schema object
- **Output**: List of natural language questions
- **Modules**:
  - `nl_question_generator.py` - Generate questions using LLM
  - `question_templates.py` - Question templates for different query types

#### 1.3 SQL Query Generator (`sql_generator/generators/`)
- **Purpose**: Generate SQL queries from natural language questions
- **Input**: NL question + schema
- **Output**: SQL query
- **Modules**:
  - `sql_generator.py` - Generate SQL using LLM with reasoning
  - `sql_prompt_builder.py` - Build prompts for SQL generation

#### 1.4 SQL Validator (`sql_generator/validators/`)
- **Purpose**: Validate generated SQL queries
- **Input**: SQL query + schema + (optional) database connection
- **Output**: Validation result (valid/invalid + errors)
- **Modules**:
  - `sql_validator.py` - Validate SQL syntax and structure
  - `db_validator.py` - Validate against actual database (optional)

#### 1.5 Format Converters (`sql_generator/formats/`)
- **Purpose**: Convert data to different training formats
- **Input**: Question + SQL + Schema
- **Output**: Formatted data in selected format
- **Modules**:
  - `conversation_format.py` - ChatML format
  - `question_answer_format.py` - Spider/WikiSQL format
  - `alpaca_format.py` - Alpaca format
  - `sharegpt_format.py` - ShareGPT format
  - `oasst_format.py` - OASST format
  - `format_factory.py` - Factory to create format converters

#### 1.6 Export Handlers (`sql_generator/exporters/`)
- **Purpose**: Export data in different file formats
- **Input**: Formatted data
- **Output**: Files (JSON, JSONL, Excel)
- **Modules**:
  - `json_exporter.py` - JSON export
  - `jsonl_exporter.py` - JSONL export (one JSON per line)
  - `excel_exporter.py` - Excel export

#### 1.7 SQL Pipeline (`sql_generator/pipeline.py`)
- **Purpose**: Orchestrate the entire SQL generation process
- **Modules**:
  - `SQLDatasetPipeline` - Main pipeline class

#### 1.8 API Endpoints (`app.py` - new routes)
- **Purpose**: Flask API endpoints for SQL generator
- **Routes**:
  - `/api/sql/schema/upload` - Upload SQL schema file
  - `/api/sql/schema/extract` - Extract schema from database
  - `/api/sql/generate` - Generate SQL dataset
  - `/api/sql/validate` - Validate SQL queries

---

### 2. Frontend Components

#### 2.1 SQL Generator Section (`static/index.html`)
- **Location**: New section after Document QA Generator
- **Components**:
  - Schema Input Panel
  - Configuration Panel
  - Generation Button
  - Results Display

#### 2.2 Configuration Panel
- Training Format Selector (dropdown)
- Schema Input Method (radio buttons)
- Output Format Selector (checkboxes)
- SQL Generation Settings (expandable)
- Validation Settings (expandable)

#### 2.3 JavaScript Modules (`static/js/`)
- `sqlGenerator.js` - Main SQL generator logic
- `schemaHandler.js` - Handle schema input/parsing
- `formatConverter.js` - Client-side format conversion (if needed)

---

## Folder Structure

```
qa_dataset_project/
├── qa_dataset_generator/
│   ├── qa_dataset_generator/
│   │   ├── generators/          # Existing document QA generators
│   │   ├── processors/          # Existing processors
│   │   ├── utils/               # Existing utilities
│   │   ├── pipeline.py          # Existing document QA pipeline
│   │   │
│   │   └── sql_generator/       # NEW: SQL Generator Module
│   │       ├── __init__.py
│   │       │
│   │       ├── schema/          # Schema extraction
│   │       │   ├── __init__.py
│   │       │   ├── schema_parser.py      # Parse SQL DDL files
│   │       │   ├── db_connector.py       # Connect to databases
│   │       │   └── schema_validator.py   # Validate schema
│   │       │
│   │       ├── generators/      # Question and SQL generation
│   │       │   ├── __init__.py
│   │       │   ├── nl_question_generator.py  # Generate NL questions
│   │       │   ├── sql_generator.py          # Generate SQL queries
│   │       │   ├── sql_prompt_builder.py     # Build SQL prompts
│   │       │   └── question_templates.py     # Question templates
│   │       │
│   │       ├── validators/      # SQL validation
│   │       │   ├── __init__.py
│   │       │   ├── sql_validator.py    # Validate SQL syntax
│   │       │   └── db_validator.py     # Validate against DB
│   │       │
│   │       ├── formats/         # Training format converters
│   │       │   ├── __init__.py
│   │       │   ├── format_factory.py
│   │       │   ├── conversation_format.py   # ChatML format
│   │       │   ├── question_answer_format.py # Spider format
│   │       │   ├── alpaca_format.py          # Alpaca format
│   │       │   ├── sharegpt_format.py        # ShareGPT format
│   │       │   └── oasst_format.py           # OASST format
│   │       │
│   │       ├── exporters/       # Export handlers
│   │       │   ├── __init__.py
│   │       │   ├── json_exporter.py
│   │       │   ├── jsonl_exporter.py
│   │       │   └── excel_exporter.py
│   │       │
│   │       ├── utils/          # SQL generator utilities
│   │       │   ├── __init__.py
│   │       │   ├── sql_utils.py        # SQL helper functions
│   │       │   └── schema_utils.py     # Schema helper functions
│   │       │
│   │       └── pipeline.py     # Main SQL generation pipeline
│   │
│   └── tests/
│       └── sql_generator/      # Tests for SQL generator
│
├── app.py                      # Flask app (add SQL routes)
├── static/
│   ├── index.html              # Add SQL Generator section
│   └── js/
│       ├── sqlGenerator.js     # NEW: SQL generator frontend
│       └── schemaHandler.js    # NEW: Schema handling
│
├── uploads/
│   └── schemas/                # NEW: Uploaded schema files
│
└── output/
    └── sql_datasets/           # NEW: Generated SQL datasets
```

---

## Data Flow

### 1. Schema Input Flow
```
User Input
    ↓
[Upload SQL File] OR [Paste Schema] OR [Connect to DB]
    ↓
Schema Extractor
    ↓
Schema Validator
    ↓
Structured Schema Object
    ↓
Store in session/state
```

### 2. Generation Flow
```
Structured Schema
    ↓
NL Question Generator
    ↓
List of NL Questions
    ↓
SQL Query Generator (for each question)
    ↓
List of SQL Queries
    ↓
SQL Validator (for each query)
    ↓
Validated SQL Queries
    ↓
Format Converter (selected format)
    ↓
Formatted Training Data
    ↓
Export Handler (selected formats)
    ↓
Output Files
```

---

## API Design

### Endpoints

#### 1. Upload Schema
```
POST /api/sql/schema/upload
Request: multipart/form-data
  - file: SQL schema file

Response:
{
  "success": true,
  "schema": {
    "tables": [...],
    "relationships": [...]
  }
}
```

#### 2. Extract Schema from Database
```
POST /api/sql/schema/extract
Request:
{
  "db_type": "mysql|postgresql|sqlite",
  "connection_string": "...",
  "database_name": "..."
}

Response:
{
  "success": true,
  "schema": {...}
}
```

#### 3. Generate SQL Dataset
```
POST /api/sql/generate
Request:
{
  "schema": {...},
  "training_format": "conversation|question_answer|alpaca|...",
  "output_formats": ["json", "jsonl", "excel"],
  "num_questions": 100,
  "groq_api_key": "...",
  "sql_generation_settings": {
    "model": "...",
    "temperature": 0.7,
    "enable_reasoning": true
  },
  "validation_settings": {
    "validate_syntax": true,
    "validate_against_db": false
  }
}

Response:
{
  "success": true,
  "dataset": [...],
  "stats": {
    "total_questions": 100,
    "valid_sql": 95,
    "invalid_sql": 5
  },
  "output_files": ["file1.json", "file1.jsonl", "file1.xlsx"]
}
```

#### 4. Validate SQL
```
POST /api/sql/validate
Request:
{
  "sql_query": "SELECT * FROM users;",
  "schema": {...}
}

Response:
{
  "valid": true,
  "errors": []
}
```

---

## Configuration Structure

### Frontend Configuration Object
```javascript
{
  // Schema Input
  schemaInputMethod: "upload|paste|connect",
  schema: {...},  // Parsed schema object
  
  // Training Format
  trainingFormat: "conversation|question_answer|alpaca|sharegpt|oasst",
  
  // SQL Generation
  sqlGeneration: {
    model: "llama-3.1-8b-instant",
    temperature: 0.7,
    maxTokens: 500,
    enableReasoning: true
  },
  
  // Validation
  validation: {
    validateSyntax: true,
    validateAgainstDb: false,
    dbConnection: null
  },
  
  // Output
  outputFormats: ["json", "jsonl", "excel"],
  numQuestions: 100
}
```

---

## Database Schema Structure

### Schema Object Format
```python
{
  "database_name": "company_management",
  "tables": [
    {
      "name": "users",
      "columns": [
        {
          "name": "id",
          "type": "INTEGER",
          "primary_key": True,
          "nullable": False
        },
        {
          "name": "name",
          "type": "VARCHAR(255)",
          "nullable": False
        },
        {
          "name": "email",
          "type": "VARCHAR(255)",
          "unique": True,
          "nullable": False
        },
        {
          "name": "created_at",
          "type": "DATETIME",
          "nullable": False
        }
      ],
      "foreign_keys": [],
      "indexes": []
    }
  ],
  "relationships": []
}
```

---

## Training Data Structure

### Base Structure (before format conversion)
```python
{
  "id": 1,
  "question": "Get all users created this month",
  "sql": "SELECT * FROM users WHERE MONTH(created_at) = MONTH(CURRENT_DATE);",
  "schema": {...},  # Relevant schema portion
  "valid": True,
  "validation_errors": []
}
```

### After Format Conversion (Conversation Format)
```python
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

---

## Implementation Phases

### Phase 1: Core Infrastructure
1. Create folder structure
2. Implement schema extractor (SQL file parsing)
3. Implement basic SQL generator
4. Implement format converters (Conversation, Question-Answer)
5. Implement JSON/JSONL exporters

### Phase 2: Advanced Features
1. Database connection and schema extraction
2. SQL validator
3. Additional format converters (Alpaca, ShareGPT, OASST)
4. Excel exporter
5. Reasoning mode for SQL generation

### Phase 3: Frontend Integration
1. Add SQL Generator section to UI
2. Implement configuration panel
3. Connect frontend to backend API
4. Add results display

### Phase 4: Testing & Refinement
1. Test with different schemas
2. Test all format conversions
3. Test validation
4. Performance optimization

---

## Dependencies

### New Python Packages Needed
```python
# Database connections
sqlalchemy>=2.0.0          # Database abstraction
pymysql>=1.1.0             # MySQL connector
psycopg2-binary>=2.9.0    # PostgreSQL connector

# SQL parsing
sqlparse>=0.4.4            # SQL parsing and formatting

# Schema extraction
sqlalchemy-utils>=0.41.0   # Database utilities

# Existing packages (already in use)
groq                       # LLM API (already used)
openpyxl                   # Excel export (already used)
```

---

## Error Handling

### Error Types
1. **Schema Errors**: Invalid schema structure, missing tables
2. **SQL Generation Errors**: LLM failures, invalid SQL
3. **Validation Errors**: SQL syntax errors, schema mismatches
4. **Format Errors**: Invalid format conversion
5. **Export Errors**: File write failures

### Error Response Format
```json
{
  "success": false,
  "error": "Error type",
  "message": "Detailed error message",
  "details": {...}
}
```

---

## Security Considerations

1. **SQL Injection Prevention**: Validate all SQL queries
2. **Database Connection Security**: Encrypt connection strings
3. **File Upload Security**: Validate uploaded SQL files
4. **API Key Security**: Store API keys securely (not in frontend)

---

## Performance Considerations

1. **Batch Processing**: Generate multiple questions in batches
2. **Caching**: Cache schema parsing results
3. **Parallel Validation**: Validate multiple SQL queries in parallel
4. **Streaming Export**: Stream large datasets to files

---

## Next Steps

1. **Review this architecture** - Confirm structure and approach
2. **Start Phase 1** - Implement core infrastructure
3. **Iterate** - Build and test incrementally

---

## Questions for Review

1. Should we support database connections in Phase 1 or Phase 2?
2. How many questions should be generated by default?
3. Should validation be optional or required?
4. Do we need to support custom format templates in Phase 1?
