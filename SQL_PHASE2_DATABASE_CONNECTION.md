# Phase 2: Database Connection & Schema Extraction - Design Document

## Overview
This document describes the design for Phase 2 implementation: adding database connection support and automatic schema extraction from live databases.

---

## Architecture Design

### Component Structure

```
Database Connection Module
    ↓
┌─────────────────────────────────────┐
│  Database Connector (Abstract)     │
│  - connect()                        │
│  - extract_schema()                │
│  - close()                          │
└─────────────────────────────────────┘
    ↓
┌──────────────┬──────────────┬──────────────┐
│ MySQL        │ PostgreSQL   │ SQLite       │
│ Connector    │ Connector    │ Connector    │
└──────────────┴──────────────┴──────────────┘
    ↓
Schema Extractor
    ↓
Convert to Internal Schema Format
    ↓
Existing Pipeline (NL Generation → SQL Generation → Export)
```

---

## Database Connector Design

### Abstract Base Class

```python
class DatabaseConnector:
    """Abstract base class for database connectors"""
    
    def connect(self, connection_params: Dict) -> bool:
        """Establish database connection"""
        raise NotImplementedError
    
    def extract_schema(self, database_name: str = None) -> Dict:
        """Extract schema from database"""
        raise NotImplementedError
    
    def close(self):
        """Close database connection"""
        raise NotImplementedError
    
    def test_connection(self) -> bool:
        """Test if connection is valid"""
        raise NotImplementedError
```

### Implementation Classes

1. **MySQLConnector**
   - Uses `pymysql` or `mysql-connector-python`
   - Extracts from `INFORMATION_SCHEMA`
   - Handles MySQL-specific types

2. **PostgreSQLConnector**
   - Uses `psycopg2`
   - Extracts from `information_schema` and `pg_catalog`
   - Handles PostgreSQL-specific types

3. **SQLiteConnector**
   - Uses `sqlite3` (built-in)
   - Extracts from `sqlite_master`
   - Handles SQLite-specific types

---

## Schema Extraction Strategy

### For Each Database Type:

#### MySQL
```sql
-- Get tables
SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES 
WHERE TABLE_SCHEMA = ?;

-- Get columns
SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY, COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?;

-- Get foreign keys
SELECT CONSTRAINT_NAME, TABLE_NAME, COLUMN_NAME, 
       REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = ? AND REFERENCED_TABLE_NAME IS NOT NULL;
```

#### PostgreSQL
```sql
-- Get tables
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public';

-- Get columns
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = ?;

-- Get foreign keys
SELECT tc.constraint_name, tc.table_name, kcu.column_name,
       ccu.table_name AS foreign_table_name,
       ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
  ON tc.constraint_name = kcu.constraint_name
JOIN information_schema.constraint_column_usage AS ccu
  ON ccu.constraint_name = tc.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = 'public';
```

#### SQLite
```sql
-- Get tables
SELECT name FROM sqlite_master WHERE type='table';

-- Get schema for a table
PRAGMA table_info(table_name);

-- Get foreign keys
PRAGMA foreign_key_list(table_name);
```

---

## Internal Schema Format

The extracted schema should match the existing format:

```python
{
    "database_name": "database_name",
    "tables": [
        {
            "name": "table_name",
            "columns": [
                {
                    "name": "column_name",
                    "type": "VARCHAR(255)",
                    "nullable": True,
                    "primary_key": False,
                    "unique": False,
                    "default": None,
                    "foreign_key": {
                        "referenced_table": "other_table",
                        "referenced_column": "id"
                    }
                }
            ]
        }
    ],
    "relationships": []
}
```

---

## Integration with Existing Pipeline

### Flow:
```
User Input (Database Connection)
    ↓
Database Connector.connect()
    ↓
Database Connector.extract_schema()
    ↓
Convert to Internal Schema Format
    ↓
Existing SQLDatasetPipeline.generate_dataset()
    ↓
(NL Generation → SQL Generation → Validation → Export)
```

### No Changes Needed to:
- NL Question Generator
- SQL Query Generator
- Validators
- Format Converters
- Exporters

---

## API Design

### New Endpoints

#### 1. Test Database Connection
```
POST /api/sql/database/test
Request:
{
    "db_type": "mysql|postgresql|sqlite",
    "host": "...",
    "port": 3306,
    "username": "...",
    "password": "...",
    "database": "..."
}

Response:
{
    "success": true,
    "message": "Connection successful"
}
```

#### 2. Extract Schema from Database
```
POST /api/sql/database/extract
Request:
{
    "db_type": "mysql|postgresql|sqlite",
    "host": "...",
    "port": 3306,
    "username": "...",
    "password": "...",
    "database": "..."
}

Response:
{
    "success": true,
    "schema": {...}
}
```

---

## Security Considerations

1. **Connection String Security**
   - Never log passwords
   - Store connection info securely (not in frontend)
   - Use environment variables for sensitive data

2. **SQL Injection Prevention**
   - Use parameterized queries
   - Validate database names
   - Sanitize all inputs

3. **Connection Timeout**
   - Set reasonable timeouts
   - Handle connection failures gracefully

4. **Access Control**
   - Only extract schema (read-only)
   - Never execute user queries
   - Validate database permissions

---

## Error Handling

### Connection Errors
- Invalid credentials
- Network timeouts
- Database not found
- Permission denied

### Schema Extraction Errors
- No tables found
- Access denied to information_schema
- Corrupted database

### Response Format
```json
{
    "success": false,
    "error": "Error type",
    "message": "Detailed error message"
}
```

---

## Dependencies

### New Python Packages
```python
# MySQL
pymysql>=1.1.0
# OR
mysql-connector-python>=8.0.0

# PostgreSQL
psycopg2-binary>=2.9.0

# SQLite (built-in, no package needed)
```

---

## Implementation Plan

### Step 1: Create Database Connector Module
- Abstract base class
- MySQL connector
- PostgreSQL connector
- SQLite connector

### Step 2: Schema Extraction
- Implement extraction for each database type
- Convert to internal schema format
- Handle edge cases

### Step 3: Integration
- Update pipeline to accept database connection
- Add schema extraction step
- Test with existing pipeline

### Step 4: API Endpoints
- Test connection endpoint
- Extract schema endpoint
- Error handling

### Step 5: Frontend UI
- Add database connection option
- Connection form fields
- Test connection button
- Schema preview

---

## File Structure

```
sql_generator/
├── schema/
│   ├── __init__.py
│   ├── schema_parser.py (existing)
│   ├── db_connector.py (NEW - abstract base)
│   ├── mysql_connector.py (NEW)
│   ├── postgresql_connector.py (NEW)
│   └── sqlite_connector.py (NEW)
```

---

## Testing Strategy

1. **Unit Tests**
   - Test each connector independently
   - Mock database connections
   - Test schema extraction logic

2. **Integration Tests**
   - Test with real databases (test instances)
   - Verify schema format matches
   - Test error handling

3. **User Testing**
   - Test with friend's database (as mentioned)
   - Verify all database types work
   - Check edge cases

---

## Next Steps

1. Review this design
2. Implement database connectors
3. Add API endpoints
4. Update frontend UI
5. Test with real databases
