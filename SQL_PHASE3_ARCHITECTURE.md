# Phase 3: Additional Training Formats & Excel Export - Architecture Proposal

## Overview
This document proposes the architecture for Phase 3 implementation, which adds three new training formats (Alpaca, ShareGPT, OASST) and Excel export support to the SQL Query Generator.

---

## 🎯 Requirements Summary

1. **New Training Formats**:
   - Alpaca format
   - ShareGPT format
   - OASST format

2. **Excel Export**:
   - Export dataset as .xlsx
   - Columns: Question, SQL Query, Schema Context (optional)

3. **Frontend Updates**:
   - Add new formats to training format dropdown
   - Add Excel to output formats

---

## 📁 Proposed File Structure

```
sql_generator/
├── formats/
│   ├── __init__.py
│   ├── format_factory.py (UPDATE)
│   ├── conversation_format.py (existing)
│   ├── question_answer_format.py (existing)
│   ├── alpaca_format.py (NEW)
│   ├── sharegpt_format.py (NEW)
│   └── oasst_format.py (NEW)
│
├── exporters/
│   ├── __init__.py (UPDATE)
│   ├── json_exporter.py (existing)
│   ├── jsonl_exporter.py (existing)
│   └── excel_exporter.py (NEW)
│
└── pipeline.py (UPDATE - add Excel export support)
```

---

## 🏗️ Architecture Design

### 1. Format Converters (New)

All format converters follow the same interface as existing ones:

#### **Alpaca Format** (`alpaca_format.py`)

```python
class AlpacaFormat:
    """Convert to Alpaca instruction format"""
    
    def convert(self, question: str, sql: str, schema: Dict) -> Dict:
        return {
            "instruction": "Convert the following natural language question into a SQL query.",
            "input": f"Database Schema:\n{formatted_schema}\n\nQuestion: {question}",
            "output": sql
        }
    
    def convert_batch(self, questions: List[str], sql_queries: List[str], schema: Dict) -> List[Dict]:
        # Batch conversion logic
```

**Output Structure:**
```json
{
  "instruction": "Convert the following natural language question into a SQL query.",
  "input": "Database Schema:\nusers(id, name, email)\n\nQuestion: Get all users",
  "output": "SELECT * FROM users;"
}
```

#### **ShareGPT Format** (`sharegpt_format.py`)

```python
class ShareGPTFormat:
    """Convert to ShareGPT conversation format"""
    
    def convert(self, question: str, sql: str, schema: Dict) -> Dict:
        return {
            "conversations": [
                {
                    "from": "system",
                    "value": "You are a SQL query generator."
                },
                {
                    "from": "human",
                    "value": f"Database Schema:\n{formatted_schema}\n\nQuestion: {question}"
                },
                {
                    "from": "gpt",
                    "value": sql
                }
            ]
        }
```

**Output Structure:**
```json
{
  "conversations": [
    {"from": "system", "value": "You are a SQL query generator."},
    {"from": "human", "value": "Database Schema:\nusers(id, name)\n\nQuestion: Get all users"},
    {"from": "gpt", "value": "SELECT * FROM users;"}
  ]
}
```

#### **OASST Format** (`oasst_format.py`)

```python
class OASSTFormat:
    """Convert to OASST (OpenAssistant) format"""
    
    def convert(self, question: str, sql: str, schema: Dict) -> Dict:
        return {
            "text": f"Database Schema:\n{formatted_schema}\n\nQuestion: {question}",
            "role": "prompter",
            "lang": "en",
            "replies": [
                {
                    "text": sql,
                    "role": "assistant",
                    "lang": "en"
                }
            ]
        }
```

**Output Structure:**
```json
{
  "text": "Database Schema:\nusers(id, name)\n\nQuestion: Get all users",
  "role": "prompter",
  "lang": "en",
  "replies": [
    {
      "text": "SELECT * FROM users;",
      "role": "assistant",
      "lang": "en"
    }
  ]
}
```

### 2. Format Factory Update

```python
# format_factory.py
from .alpaca_format import AlpacaFormat
from .sharegpt_format import ShareGPTFormat
from .oasst_format import OASSTFormat

class FormatFactory:
    _formats = {
        'conversation': ConversationFormat,
        'question_answer': QuestionAnswerFormat,
        'alpaca': AlpacaFormat,           # NEW
        'sharegpt': ShareGPTFormat,      # NEW
        'oasst': OASSTFormat             # NEW
    }
```

### 3. Excel Exporter (`excel_exporter.py`)

```python
class ExcelExporter:
    """Export data to Excel format"""
    
    def export(
        self,
        data: List[Dict],
        output_path: str,
        metadata: Dict = None,
        include_schema: bool = False
    ) -> str:
        """
        Export data to Excel file
        
        Args:
            data: List of formatted data items
            output_path: Output file path
            metadata: Optional metadata
            include_schema: Whether to include schema column
        
        Returns:
            Path to exported file
        """
        # Use pandas and openpyxl to create Excel file
        # Columns: Question, SQL Query, Schema (optional)
```

**Excel Structure:**
```
| Question                    | SQL Query                          | Schema (optional)     |
|----------------------------|------------------------------------|----------------------|
| Get all users              | SELECT * FROM users;               | users(id, name)      |
| Count active users         | SELECT COUNT(*) FROM users...      | users(id, name)      |
```

**Implementation Notes:**
- Use `pandas.DataFrame` to structure data
- Use `openpyxl` (already in requirements) to write Excel
- Handle different format structures (extract question/SQL from each format)
- Add metadata sheet if needed

### 4. Pipeline Integration

**Update `pipeline.py`:**

```python
# Add Excel exporter import
from .exporters.excel_exporter import ExcelExporter

class SQLDatasetPipeline:
    def __init__(self, ...):
        # ... existing code ...
        self.excel_exporter = ExcelExporter()  # NEW
    
    def generate_dataset(self, ...):
        # ... existing code ...
        
        # Add Excel export
        if 'excel' in output_formats:
            excel_path = os.path.join(output_dir, f"{base_filename}.xlsx")
            excel_file = self.excel_exporter.export(
                formatted_data, 
                excel_path, 
                metadata,
                include_schema=False  # Configurable
            )
            output_files.append(excel_file)
            print(f"[✓] Exported Excel: {excel_file}")
```

### 5. Format Data Extraction for Excel

Since different formats have different structures, we need a utility to extract question and SQL:

```python
# In excel_exporter.py or a utility module

def extract_question_sql(data_item: Dict, format_type: str) -> tuple:
    """
    Extract question and SQL from formatted data item
    
    Args:
        data_item: Formatted data item (varies by format)
        format_type: Format type ('conversation', 'alpaca', etc.)
    
    Returns:
        Tuple of (question, sql)
    """
    if format_type == 'conversation':
        # Extract from messages array
        user_msg = next(m for m in data_item['messages'] if m['role'] == 'user')
        question = user_msg['content'].split('Question:\n')[-1]
        sql = next(m for m in data_item['messages'] if m['role'] == 'assistant')['content']
    
    elif format_type == 'alpaca':
        question = data_item['input'].split('Question:')[-1].strip()
        sql = data_item['output']
    
    elif format_type == 'sharegpt':
        human_msg = next(c for c in data_item['conversations'] if c['from'] == 'human')
        question = human_msg['value'].split('Question:')[-1].strip()
        sql = next(c for c in data_item['conversations'] if c['from'] == 'gpt')['value']
    
    elif format_type == 'oasst':
        question = data_item['text'].split('Question:')[-1].strip()
        sql = data_item['replies'][0]['text']
    
    elif format_type == 'question_answer':
        question = data_item['question']
        sql = data_item['query']
    
    return question, sql
```

---

## 🔄 Data Flow

```
User Input (Format Selection)
    ↓
Format Factory → Create Format Converter
    ↓
Pipeline → Convert Questions/SQL to Selected Format
    ↓
Exporters → Export to Selected Formats (JSON/JSONL/Excel)
    ↓
Excel Exporter → Extract Question/SQL from Format → Create Excel File
```

---

## 🎨 Frontend Updates

### 1. Training Format Dropdown

**Current:**
```html
<select id="sqlTrainingFormat">
    <option value="conversation">Conversation Format (ChatML)</option>
    <option value="question_answer">Question-Answer Format (Spider/WikiSQL)</option>
</select>
```

**Updated:**
```html
<select id="sqlTrainingFormat">
    <option value="conversation">Conversation Format (ChatML)</option>
    <option value="question_answer">Question-Answer Format (Spider/WikiSQL)</option>
    <option value="alpaca">Alpaca Format</option>
    <option value="sharegpt">ShareGPT Format</option>
    <option value="oasst">OASST Format (OpenAssistant)</option>
</select>
```

### 2. Output Formats Checkboxes

**Current:**
```html
<label>
    <input type="checkbox" id="sqlOutputJson" checked>
    <span>JSON</span>
</label>
<label>
    <input type="checkbox" id="sqlOutputJsonl" checked>
    <span>JSONL</span>
</label>
```

**Updated:**
```html
<label>
    <input type="checkbox" id="sqlOutputJson" checked>
    <span>JSON</span>
</label>
<label>
    <input type="checkbox" id="sqlOutputJsonl" checked>
    <span>JSONL</span>
</label>
<label>
    <input type="checkbox" id="sqlOutputExcel">
    <span>Excel (.xlsx)</span>
</label>
```

### 3. JavaScript Updates

**Update `generateSQLDataset()` function:**

```javascript
const outputFormats = [];
if (document.getElementById('sqlOutputJson').checked) outputFormats.push('json');
if (document.getElementById('sqlOutputJsonl').checked) outputFormats.push('jsonl');
if (document.getElementById('sqlOutputExcel').checked) outputFormats.push('excel'); // NEW
```

---

## 📦 Dependencies

**No new dependencies needed!**
- `pandas` - Already in requirements (for Excel export)
- `openpyxl` - Already in requirements (for Excel writing)

---

## 🔧 Implementation Steps

### Step 1: Create Format Converters
1. Create `alpaca_format.py`
2. Create `sharegpt_format.py`
3. Create `oasst_format.py`
4. Each follows the same interface as existing formats

### Step 2: Update Format Factory
1. Import new format classes
2. Add to `_formats` dictionary
3. Test format creation

### Step 3: Create Excel Exporter
1. Create `excel_exporter.py`
2. Implement `extract_question_sql()` utility
3. Handle all format types
4. Add schema column option

### Step 4: Update Pipeline
1. Import `ExcelExporter`
2. Initialize in `__init__`
3. Add Excel export logic in `generate_dataset()`
4. Handle Excel file in download route

### Step 5: Update Frontend
1. Add new format options to dropdown
2. Add Excel checkbox
3. Update JavaScript to collect Excel option
4. Update download handling for Excel files

### Step 6: Update API
1. Ensure `/api/download/sql` handles `.xlsx` files
2. Test all format combinations

---

## ✅ Testing Checklist

- [ ] Alpaca format conversion works
- [ ] ShareGPT format conversion works
- [ ] OASST format conversion works
- [ ] Excel export works for all formats
- [ ] Excel columns are correct (Question, SQL, Schema optional)
- [ ] Frontend dropdown shows all formats
- [ ] Frontend Excel checkbox works
- [ ] Download links work for Excel files
- [ ] All format + export combinations work
- [ ] Large datasets export correctly

---

## 🎯 Expected Output Examples

### Alpaca Format JSON:
```json
{
  "instruction": "Convert the following natural language question into a SQL query.",
  "input": "Database Schema:\nusers(id, name, email)\n\nQuestion: Get all users",
  "output": "SELECT * FROM users;"
}
```

### Excel File:
| Question | SQL Query | Schema |
|----------|-----------|--------|
| Get all users | SELECT * FROM users; | users(id, name, email) |
| Count active users | SELECT COUNT(*) FROM users WHERE status = 'active'; | users(id, name, status) |

---

## 📝 Notes

1. **Format Consistency**: All formats use the same schema formatting method (can be extracted to a utility)

2. **Excel Schema Column**: Optional - can be disabled for cleaner Excel files

3. **Format Validation**: Each format converter should validate its output structure

4. **Error Handling**: Excel export should handle missing data gracefully

5. **Performance**: Excel export for large datasets (>10k rows) may be slow - consider progress indicators

---

## 🚀 Ready for Implementation

This architecture maintains consistency with existing code patterns and integrates seamlessly with the current pipeline. All components follow the same interfaces and design principles.

**Next Step**: Review and approve this architecture, then proceed with implementation.
