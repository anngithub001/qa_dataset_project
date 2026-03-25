# 🚀 Frontend Interface Setup Guide

## 📋 Prerequisites

1. Python 3.8+
2. Virtual environment activated
3. All dependencies installed

## 🔧 Installation

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- Flask (backend server)
- flask-cors (CORS support)
- All QA dataset generator dependencies

### Step 2: Verify Library Installation

Make sure the `qa_dataset_generator` library is installed:

```bash
cd qa_dataset_generator
pip install -e .
cd ..
```

## 🚀 Running the Application

### Start the Backend Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

### Access the Frontend

Open your web browser and go to:
```
http://localhost:5000
```

## 📝 How to Use

1. **Upload PDFs**: Click "Choose Files" and select your PDF documents
2. **Configure Settings**: 
   - Enter your Groq API key
   - Set QA pairs per context (default: 2)
   - Set target total (optional)
   - Choose what to save
3. **Generate**: Click "Generate QA Dataset" button
4. **Download**: Once generation is complete, download your results

## 🎯 API Endpoints

- `GET /` - Frontend interface
- `GET /api/health` - Health check
- `POST /api/upload` - Upload PDF files
- `POST /api/generate` - Generate QA pairs
- `GET /api/download/<file_type>` - Download generated files (qa/contexts)
- `GET /api/status` - Get generation status

## 📁 File Structure

```
qa_dataset_project/
├── app.py                 # Backend Flask server
├── static/
│   └── index.html        # Frontend interface
├── uploads/              # Uploaded PDFs (created automatically)
└── output/               # Generated outputs (created automatically)
    ├── qa_pairs_generated.json
    ├── contexts_generated.json
    └── extracted_text/
```

## ⚠️ Notes

- Make sure port 5000 is available
- PDF files are temporarily stored in `uploads/` folder
- Generated files are saved in `output/` folder
- The frontend communicates with backend via API calls
