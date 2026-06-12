# DocuMind — Production-Grade Multimodal RAG System

A NotebookLM-inspired AI document assistant built with **FastAPI**, **React**, **Gemini**, and **Pinecone**.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React/Vite/TS)                     │
│  Left: Documents │ Center: Chat (SSE streaming) │ Right: Sources│
└─────────────────────────┬───────────────────────────────────────┘
                          │ REST / SSE
┌─────────────────────────▼───────────────────────────────────────┐
│                      FASTAPI BACKEND                            │
│                                                                 │
│  INGESTION: Unstructured → Chunk-by-title → Gemini Summarize   │
│             → Gemini Embed → Pinecone Upsert                   │
│                                                                 │
│  RETRIEVAL: Query Embed → Pinecone MMR → Context Assembly      │
│             → Gemini LLM → Stream SSE                          │
└───────────────────────┬─────────────────────────────────────────┘
                        │
             ┌──────────▼──────────┐
             │  Pinecone (768-dim) │  Gemini API
             └─────────────────────┘  (Embed + LLM + Vision)
```

---

## Project Structure

```
RAG project/
├── backend/
│   ├── app/
│   │   ├── routers/         # upload.py, documents.py, chat.py
│   │   ├── services/        # document_store.py, chat_history.py
│   │   ├── rag/
│   │   │   ├── ingestion/   # parser.py, chunker.py, summarizer.py
│   │   │   ├── embeddings/  # gemini_embedder.py
│   │   │   ├── retrieval/   # pinecone_store.py, context_builder.py
│   │   │   └── prompts/     # templates.py
│   │   ├── models/          # schemas.py
│   │   └── utils/           # logger.py, file_utils.py
│   ├── uploads/             # Stored files + documents.json registry
│   ├── main.py
│   ├── config.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── layout/      # Sidebar, ChatPanel, SourcePanel
│   │   │   ├── chat/        # ChatMessage, SourceCard
│   │   │   └── upload/      # DropZone
│   │   ├── hooks/           # useDocuments, useChat
│   │   ├── lib/             # api.ts, utils.ts
│   │   └── types/           # index.ts
│   ├── package.json
│   └── vite.config.ts
├── .env
└── README.md
```

---

## Prerequisites

- **Python 3.12+**
- **Node.js 18+**
- **Pinecone account** — index named `rag-project`, dimension `768`, metric `cosine`
- **Gemini API key**
- **poppler** (for PDF image extraction) — optional, falls back gracefully
- **Tesseract** (for OCR) — optional

### Windows: Install poppler

```powershell
# Option 1: winget
winget install poppler

# Option 2: conda
conda install -c conda-forge poppler

# Option 3: Download from https://github.com/oschwartz10612/poppler-windows/releases
# Then add the bin/ folder to PATH
```

---

## Setup

### 1. Clone and configure

```bash
# Copy and fill in your keys
cp .env.example .env
```

The `.env` file already contains your keys. Verify:
```
GEMINI_API_KEY=your_key
PINECONE_API_KEY=your_key
PINECONE_INDEX_NAME=rag-project
PINECONE_NAMESPACE=default
```

### 2. Backend

```bash
cd backend
pip install -r requirements.txt
```

### 3. Frontend

```bash
cd frontend
npm install
```

---

## Running

### Start the backend

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API docs available at: http://localhost:8000/docs

### Start the frontend

```bash
cd frontend
npm run dev
```

App available at: http://localhost:5173

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/upload` | Upload document (PDF/DOCX) |
| `GET` | `/api/documents` | List all documents |
| `GET` | `/api/documents/{id}` | Get document details |
| `DELETE` | `/api/documents/{id}` | Delete document + vectors |
| `POST` | `/api/chat` | Streaming SSE chat |
| `POST` | `/api/chat/sync` | Synchronous chat (fallback) |

---

## Features

- ✅ **PDF & DOCX ingestion** via Unstructured library
- ✅ **Chunk-by-title strategy** preserving semantic hierarchy
- ✅ **Multimodal summarization** — Gemini Vision for images, structured summaries for tables
- ✅ **Gemini embeddings** (`text-embedding-004`, 768-dim) with batch processing + retry
- ✅ **Pinecone vector storage** with document-level metadata
- ✅ **MMR retrieval** (top_k=10, fetch_k=30, λ=0.5) for diverse results
- ✅ **Streaming answers** via Server-Sent Events
- ✅ **Source citations** with filename, page number, and chunk preview
- ✅ **Chat history** (in-memory, per-session)
- ✅ **Drag-and-drop upload** with progress tracking
- ✅ **Three-column UI** — documents | chat | sources

---

## Ingestion Pipeline

```
Upload File
    ↓
Unstructured.partition()     ← hi_res for PDF, fast for DOCX
    ↓
Element extraction            ← Title, NarrativeText, Table, Image, etc.
    ↓
chunk_by_title()             ← max 4000 chars, 200 overlap
    ↓
Gemini summarization          ← tables + images only
    ↓
LangChain Documents           ← with full metadata
    ↓
Gemini embed_content()        ← batched, with retry
    ↓
Pinecone.upsert()            ← namespace-separated
```

---

## Design Decisions

- **No hallucination**: System prompt hard-enforces context-only answers
- **MMR over pure similarity**: Reduces redundant chunks, improves answer quality
- **Tables never split**: Unstructured's `chunk_by_title` treats tables as atomic
- **Separate embed task_type**: `retrieval_document` for indexing, `retrieval_query` for queries
- **JSON document registry**: Simple persistence without requiring a database
- **SSE not WebSocket**: Simpler for one-way streaming from server to client
