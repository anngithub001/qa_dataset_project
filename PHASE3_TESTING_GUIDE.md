# Phase 3 Testing Guide

## Overview
This guide provides step-by-step testing procedures for Phase 3 implementation: new training formats (Alpaca, ShareGPT, OASST) and Excel export.

---

## ✅ Pre-Testing Checklist

- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] Flask server running (`python app.py`)
- [ ] Database connection working (if testing with database)
- [ ] Groq API key configured

---

## 🧪 Test Cases

### Test 1: Alpaca Format Generation

**Steps:**
1. Open the SQL Query Generator section
2. Upload a SQL schema file OR paste schema OR connect to database
3. Extract/parse schema
4. Select **"Alpaca Format"** from Training Format dropdown
5. Select output formats (JSON, JSONL, or Excel)
6. Enter Groq API key
7. Set number of questions (e.g., 10 for quick test)
8. Click "Generate SQL Dataset"

**Expected Results:**
- Generation completes successfully
- Output files created with Alpaca format structure
- Each item has `instruction`, `input`, and `output` fields
- `input` contains schema and question
- `output` contains SQL query

**Verify JSON Structure:**
```json
{
  "instruction": "Convert the following natural language question into a SQL query.",
  "input": "Database Schema:\nusers(id, name, email)\n\nQuestion: Get all users",
  "output": "SELECT * FROM users;"
}
```

---

### Test 2: ShareGPT Format Generation

**Steps:**
1. Follow same steps as Test 1
2. Select **"ShareGPT Format"** from Training Format dropdown

**Expected Results:**
- Generation completes successfully
- Output files created with ShareGPT format structure
- Each item has `conversations` array
- Conversations contain `system`, `human`, and `gpt` messages

**Verify JSON Structure:**
```json
{
  "conversations": [
    {"from": "system", "value": "You are a SQL query generator."},
    {"from": "human", "value": "Database Schema:\nusers(id, name)\n\nQuestion: Get all users"},
    {"from": "gpt", "value": "SELECT * FROM users;"}
  ]
}
```

---

### Test 3: OASST Format Generation

**Steps:**
1. Follow same steps as Test 1
2. Select **"OASST Format (OpenAssistant)"** from Training Format dropdown

**Expected Results:**
- Generation completes successfully
- Output files created with OASST format structure
- Each item has `text`, `role`, `lang`, and `replies` fields
- `text` contains schema and question
- `replies` array contains assistant response

**Verify JSON Structure:**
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

---

### Test 4: Excel Export - All Formats

**Steps:**
1. Generate dataset with any format (Conversation, Alpaca, ShareGPT, OASST, Question-Answer)
2. Check **"Excel (.xlsx)"** in Output Formats
3. Generate dataset

**Expected Results:**
- Excel file (.xlsx) created in output directory
- Excel file has "Dataset" sheet with columns:
  - **Question** column
  - **SQL Query** column
- Excel file has "Metadata" sheet (optional)
- All rows contain valid question and SQL data
- Question and SQL correctly extracted from format

**Verify Excel Structure:**
| Question | SQL Query |
|----------|-----------|
| Get all users | SELECT * FROM users; |
| Count active users | SELECT COUNT(*) FROM users WHERE status = 'active'; |

---

### Test 5: Multiple Output Formats

**Steps:**
1. Generate dataset with any format
2. Check **all three** output formats: JSON, JSONL, Excel
3. Generate dataset

**Expected Results:**
- All three files created (.json, .jsonl, .xlsx)
- All files contain same data in appropriate format
- Download links work for all files
- Files are downloadable from browser

---

### Test 6: Format Compatibility

**Test each format with Excel export:**

- [ ] Conversation Format + Excel
- [ ] Question-Answer Format + Excel
- [ ] Alpaca Format + Excel
- [ ] ShareGPT Format + Excel
- [ ] OASST Format + Excel

**Expected Results:**
- Excel correctly extracts question and SQL from all formats
- No errors during extraction
- All rows populated correctly

---

### Test 7: Existing Formats Still Work

**Steps:**
1. Test Conversation Format (existing)
2. Test Question-Answer Format (existing)
3. Verify they still work as before

**Expected Results:**
- No breaking changes
- Existing formats generate correctly
- Output structure unchanged

---

### Test 8: Frontend UI

**Steps:**
1. Check Training Format dropdown
2. Check Output Formats checkboxes
3. Verify all options are visible and selectable

**Expected Results:**
- Dropdown shows 5 options:
  - Conversation Format (ChatML)
  - Question-Answer Format (Spider/WikiSQL)
  - Alpaca Format
  - ShareGPT Format
  - OASST Format (OpenAssistant)
- Output Formats shows 3 checkboxes:
  - JSON
  - JSONL
  - Excel (.xlsx)

---

### Test 9: Large Dataset Export

**Steps:**
1. Generate dataset with 100+ questions
2. Export to Excel
3. Open Excel file

**Expected Results:**
- Excel file created successfully
- All rows present in Excel
- File opens without errors
- No data truncation

---

### Test 10: Error Handling

**Steps:**
1. Generate dataset without selecting any output format
2. Try to download non-existent Excel file

**Expected Results:**
- Error message shown: "Please select at least one output format"
- Download errors handled gracefully
- No server crashes

---

## 🔍 Verification Checklist

After running all tests, verify:

- [ ] All 5 training formats generate correctly
- [ ] Excel export works for all formats
- [ ] Excel columns are correct (Question, SQL Query)
- [ ] Excel metadata sheet created (if applicable)
- [ ] Download links work for all file types
- [ ] No breaking changes to existing formats
- [ ] Frontend UI shows all options
- [ ] Large datasets export correctly
- [ ] Error handling works properly

---

## 🐛 Common Issues & Solutions

### Issue: Excel file not created
**Solution:** Check that `pandas` and `openpyxl` are installed

### Issue: Excel extraction fails
**Solution:** Verify format type is passed correctly to Excel exporter

### Issue: Question/SQL not extracted correctly
**Solution:** Check `_extract_data()` method in `excel_exporter.py` for the specific format

### Issue: Format not found error
**Solution:** Verify format is added to `FormatFactory._formats` dictionary

---

## 📊 Test Results Template

```
Test Case | Format | Output | Status | Notes
----------|--------|--------|--------|-------
Test 1    | Alpaca | JSON   | ✅     |
Test 1    | Alpaca | JSONL  | ✅     |
Test 1    | Alpaca | Excel  | ✅     |
Test 2    | ShareGPT | JSON | ✅     |
...
```

---

## ✅ Success Criteria

All tests pass when:
1. All 5 formats generate correctly
2. Excel export works for all formats
3. No breaking changes to existing functionality
4. All UI elements work correctly
5. Download links function properly

---

## 🚀 Ready for Production

Once all tests pass, Phase 3 is ready for production use!
