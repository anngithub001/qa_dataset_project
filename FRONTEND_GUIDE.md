# Frontend Guide - Document-Level QA Generation

## Quick Start

### 1. Start the Flask Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

### 2. Open the Web Interface

Open your browser and navigate to:
```
http://localhost:5000
```

## Step-by-Step Usage

### Step 1: Upload Documents

1. Click on **"Choose Files"** button in the "Upload Documents" section
2. Select one or more document files (PDF, DOCX, TXT, etc.)
3. Click **"Upload Files"** button
4. Wait for the upload confirmation message

### Step 2: Configure Settings

#### Basic Configuration

1. **Groq API Key**: Enter your Groq API key (required)
   - Get it from: https://console.groq.com/

2. **Target Total QA Pairs**: (Optional)
   - Enter the number of QA pairs you want to generate
   - Leave empty to generate from all contexts

3. **Output Format**: Choose JSON or Excel

#### Document-Level Options (Advanced)

1. **Enable Document-Level Approach**: 
   - Check this box to use the new document-level generation
   - This enables intelligent cross-context and aggregative questions

2. **Answer Style** (when document-level is enabled):
   - **Short**: Brief, concise answers
   - **Long**: Detailed answers with explanations
   - **List**: List format answers
   - **Paragraph**: Full paragraph explanations

3. **Question Types** (when document-level is enabled):
   - ✅ **Cross-Context Questions**: Questions requiring multiple contexts (inferential, comparative)
   - ✅ **Aggregative Questions**: Questions that aggregate entities (e.g., "Who are the three kings?")
   - ✅ **Single-Context Questions**: Traditional factual questions from individual contexts

4. **Organize Questions**: 
   - Automatically organize and sort questions by type, complexity, and similarity

### Step 3: Generate QA Pairs

1. Click the **"Generate QA Dataset"** button
2. Wait for generation to complete (this may take several minutes)
3. A progress bar will show the generation progress
4. You'll see a success message when complete

### Step 4: Download Results

1. After successful generation, a "Download Results" section will appear
2. Click the **"Download Dataset"** button
3. The file will download in your chosen format (JSON or Excel)

## Document-Level vs Traditional Mode

### Traditional Mode (Default)
- Generates questions from individual contexts
- Each context generates questions independently
- Good for simple, factual questions

### Document-Level Mode (Advanced)
- Analyzes the entire document first
- Tracks entities across all contexts
- Generates intelligent questions that:
  - Combine information from multiple contexts
  - Aggregate entities from different parts
  - Require deeper understanding
- Organizes questions by type and similarity

## Tips

1. **For Better Results with Document-Level**:
   - Use documents with multiple related sections
   - Enable all question types for variety
   - Use "Organize Questions" for better structure

2. **Answer Style Selection**:
   - Use "Short" for quick reference
   - Use "Long" for detailed explanations
   - Use "List" for enumeration questions
   - Use "Paragraph" for comprehensive answers

3. **Performance**:
   - Document-level mode takes longer (analyzes entire document)
   - Traditional mode is faster
   - Set a target total to limit generation time

## Troubleshooting

### "Cannot connect to API server"
- Make sure `python app.py` is running
- Check that the server is on port 5000
- Try refreshing the page

### "No files uploaded"
- Make sure you clicked "Upload Files" after selecting files
- Check that file formats are supported

### "Generation failed"
- Check your Groq API key is correct
- Make sure you have API credits/quota
- Check the server console for error messages

### Generation takes too long
- Reduce the target total
- Use traditional mode instead of document-level
- Process smaller documents first

## Example Workflow

1. **Upload**: Upload 2-3 PDF documents
2. **Configure**: 
   - Enter Groq API key
   - Set target to 50 QA pairs
   - Enable document-level approach
   - Select "Short" answer style
   - Enable all question types
3. **Generate**: Click "Generate QA Dataset"
4. **Wait**: 2-5 minutes for generation
5. **Download**: Download the JSON or Excel file

## What Gets Generated

### Traditional Mode Output:
- Factual questions from individual contexts
- Each question is answerable from one context

### Document-Level Mode Output:
- **Factual questions**: From individual contexts
- **Inferential questions**: Require combining multiple contexts
- **Comparative questions**: Compare information across contexts
- **Aggregative questions**: List/aggregate entities from document
- All organized by type, complexity, and similarity

The output file contains:
- Question text
- Answer text
- Source context
- Question type
- Quality score
- Answer style
