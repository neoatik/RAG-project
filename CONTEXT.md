# DocuMind — AI Project Context File
# READ THIS FIRST before making any changes to this project.
# Last updated: 2026-06-12

---

## What This Project Is

A **NotebookLM-style RAG (Retrieval Augmented Generation)** application called **DocuMind**.

Users upload PDF/DOCX documents → system processes & stores them in a vector database → users ask questions → AI answers with **grounded citations** from the actual documents.

---

## Project Location

```
a:\RAG project\          ← project root
├── .env                 ← API keys (DO NOT commit)
├── .gitignore
├── README.md
├── CONTEXT.md           ← THIS FILE
├── backend\             ← FastAPI Python backend
└── frontend\            ← React/Vite/TS frontend
```

---

## Tech Stack

### Backend
| Library | Version | Purpose |
|---------|---------|---------|
| FastAPI | 0.115.5 | REST API + SSE streaming |
| uvicorn | 0.32.1 | ASGI server |
| unstructured[pdf,docx] | 0.16.10 | PDF/DOCX parsing |
| langchain | 0.3.13 | chunk_by_title strategy |
| google-generativeai | 0.8.3 | Gemini LLM + embeddings + vision |
| pinecone | 5.4.2 | Vector database |
| pydantic-settings | 2.6.1 | Config from .env |
| structlog | 24.4.0 | Structured logging |
| tenacity | 9.0.0 | Retry logic for embeddings |
| python-magic-bin | 0.4.14 | libmagic DLL for Windows (file type detection) |

### Frontend
| Library | Purpose |
|---------|---------|
| React 18 + Vite + TypeScript | UI framework |
| Tailwind CSS | Dark theme, glassmorphism styling |
| @tanstack/react-query | Data fetching + auto-polling |
| Axios | HTTP client |
| react-dropzone | Drag-and-drop file upload |
| react-markdown | Render markdown in chat |
| lucide-react | Icons |

---

## Virtual Environment

**Location:** `a:\RAG project\backend\.venv\`
**Python version:** 3.12.6

### Activate (PowerShell):
```powershell
a:\RAG project\backend\.venv\Scripts\Activate.ps1
```

### Activate (CMD):
```cmd
a:\RAG project\backend\.venv\Scripts\activate.bat
```

> **IMPORTANT:** Always activate the venv before running the backend or installing packages.
> All backend dependencies are installed inside this venv, NOT the system Python.

### Install dependencies into venv:
```powershell
cd "a:\RAG project\backend"
.\.venv\Scripts\pip.exe install -r requirements.txt
```

---

## How to Run

### Start Backend
```powershell
cd "a:\RAG project\backend"
.\.venv\Scripts\Activate.ps1
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Start Frontend
```powershell
cd "a:\RAG project\frontend"
npm run dev
```

- App: http://localhost:5173
- API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/health

---

## Full Project File Structure

```
a:\RAG project\
├── .env                              ← API keys (project root)
├── CONTEXT.md                        ← THIS FILE
├── README.md
├── backend\
│   ├── .venv\                        ← Python virtual environment (Python 3.12.6)
│   ├── config.py                     ← Pydantic Settings — loads .env from project root OR backend/
│   ├── main.py                       ← FastAPI app entry point (CORS, routers, lifespan)
│   ├── requirements.txt              ← Python dependencies
│   ├── uploads\                      ← Uploaded files stored here at runtime
│   │   └── documents.json            ← Document registry (auto-created, JSON-backed)
│   └── app\
│       ├── models\
│       │   └── schemas.py            ← Pydantic models: UploadResponse, DocumentInfo, ChatRequest, SourceChunk, etc.
│       ├── routers\
│       │   ├── upload.py             ← POST /api/upload → validates file, saves, triggers background ingestion
│       │   ├── documents.py          ← GET /api/documents, DELETE /api/documents/{id}
│       │   └── chat.py               ← POST /api/chat (SSE), POST /api/chat/sync (blocking)
│       ├── services\
│       │   ├── document_store.py     ← Async JSON-backed document registry with asyncio.Lock
│       │   └── chat_history.py       ← In-memory session chat history (dict keyed by session_id)
│       ├── rag\
│       │   ├── ingestion\
│       │   │   ├── parser.py         ← Unstructured.partition() → list of element dicts with metadata
│       │   │   ├── chunker.py        ← chunk_by_title() → LangChain Documents (tables/images stay atomic)
│       │   │   └── summarizer.py     ← Gemini Vision for images, Gemini text for tables; text chunks unchanged
│       │   ├── embeddings\
│       │   │   └── gemini_embedder.py ← Batch Gemini models/gemini-embedding-001 with tenacity retry
│       │   ├── retrieval\
│       │   │   ├── pinecone_store.py  ← Upsert vectors, MMR retrieval (pure Python), delete by document_id
│       │   │   └── context_builder.py ← Assemble context string + SourceChunk list from retrieved docs
│       │   └── prompts\
│       │       └── templates.py       ← System prompt: no hallucination, cite sources, grounded only
│       └── utils\
│           ├── logger.py             ← structlog setup (JSON in prod, colored console in dev)
│           └── file_utils.py         ← File validation, sanitization, path generation
└── frontend\
    ├── package.json
    ├── vite.config.ts                ← Proxy: /api → http://127.0.0.1:8000 (NOT localhost — IPv6 issue)
    ├── tailwind.config.ts
    ├── postcss.config.js
    ├── tsconfig.json
    ├── index.html
    └── src\
        ├── App.tsx                   ← Root: 3-column layout (Sidebar | ChatPanel | SourcePanel)
        ├── main.tsx                  ← ReactDOM.createRoot + QueryClientProvider
        ├── index.css                 ← Dark theme design system (CSS variables, glass morphism, animations)
        ├── types\index.ts            ← TypeScript interfaces: Document, Message, SourceChunk, StreamEvent
        ├── lib\
        │   ├── api.ts                ← Axios client + streamChat() using fetch + ReadableStream (SSE)
        │   └── utils.ts             ← cn(), formatFileSize(), formatDate(), generateId(), getContentTypeBadge()
        ├── hooks\
        │   ├── useDocuments.ts       ← React Query: list/upload/delete, auto-polls every 3s while processing
        │   └── useChat.ts            ← SSE streaming state: messages, isStreaming, activeSources, sendMessage()
        └── components\
            ├── layout\
            │   ├── Sidebar.tsx       ← Left panel: document list with status, chunk count, upload trigger
            │   ├── ChatPanel.tsx     ← Center: message thread, streaming input, suggestion chips, stop button
            │   └── SourcePanel.tsx   ← Right: source citation cards for current answer
            ├── chat\
            │   ├── ChatMessage.tsx   ← Message bubble: markdown rendering, typing cursor, source badges
            │   └── SourceCard.tsx    ← Expandable card: filename, page, section, content type, text preview
            └── upload\
                └── DropZone.tsx      ← Drag-and-drop: file queue, per-file progress, success/error states
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/` | Root info |
| POST | `/api/upload` | Upload PDF/DOCX (multipart/form-data, field: `file`) |
| GET | `/api/documents` | List all documents (sorted by upload time desc) |
| GET | `/api/documents/{id}` | Get single document detail |
| DELETE | `/api/documents/{id}` | Delete doc + Pinecone vectors + file on disk |
| POST | `/api/chat` | SSE streaming chat → yields `data: {"type":"token","data":"..."}` events |
| POST | `/api/chat/sync` | Non-streaming fallback → returns `ChatResponse` JSON |

---

## Ingestion Pipeline (runs as FastAPI BackgroundTask)

```
POST /api/upload
  1. Validate file type (PDF/DOCX only) + size (max 50MB)
  2. Save to backend/uploads/{document_id}.{ext}
  3. Register doc in documents.json with status="processing"
  4. [BackgroundTask] _run_ingestion(document_id, file_path):
       a. parser.parse_document()       → Unstructured.partition(strategy="hi_res" for PDF)
                                          Extracts: Title, NarrativeText, Table, Image, ListItem, etc.
       b. chunker.chunk_elements()      → chunk_by_title(max_characters=4000, overlap=200)
                                          Tables and images kept as atomic chunks
       c. summarizer.summarize_chunks() → Gemini for tables (HTML→summary) and images (base64→description)
                                          Text chunks: no summarization, stored as-is
       d. gemini_embedder.embed_documents() → Batched (10 at a time), task_type="retrieval_document"
                                              Retry up to 5x with exponential backoff
       e. pinecone_store.upsert_documents() → Stores vectors with metadata in batches of 100
       f. update_document_status(status="ready", chunk_count=N, page_count=N)
  5. On failure → status="failed"
```

---

## Retrieval Pipeline

```
POST /api/chat { "question": "..." }
  1. generate_queries(question)         → Gemini LLM generates 3 diverse sub-queries
  2. For each sub-query (all 3 run concurrently via asyncio.gather):
       a. keyword_search(sub_query)     → BM25 sparse vector search in Pinecone
       b. vector_search(sub_query_emb) → Dense Gemini embedding search in Pinecone
       c. RRF(keyword_results,          → Per-query Reciprocal Rank Fusion
              vector_results)             fuses keyword + vector into one ranked list
  3. cross_query_RRF(chunks_1,         → Cross-query RRF fuses the 3 per-query lists
                     chunks_2,            into a single deduplicated ranked list
                     chunks_3)
  4. cohere_rerank(question, chunks)   → Cohere rerank-english-v3.0 re-ranks against
                                         the ORIGINAL question, returns top 5 chunks
  5. build_context(docs)              → Deduplicates by chunk_id, builds context string
  6. get_history(session_id)          → Last 6 messages for conversational context
  7. build_rag_prompt(q, ctx, hist)   → System prompt: answer ONLY from context,
                                        cite [Source N], no hallucination
  8. Gemini LLM (stream=True)         → Token-by-token SSE: {"type":"token","data":"..."}
  9. SSE sources event                → {"type":"sources","data":[{chunk_id, ...}]}
  10. SSE done event                  → {"type":"done","data":{"session_id":"..."}}
  11. Save to chat history
```

### Retrieval Pipeline Files
| File | Role |
|------|------|
| `retrieval/multi_query.py` | Gemini LLM → 3 sub-queries |
| `retrieval/bm25_encoder.py` | BM25 sparse encoder (pinecone-text, MS MARCO) |
| `retrieval/pinecone_store.py` | `vector_search()`, `keyword_search()`, `upsert_documents()` (sparse+dense) |
| `retrieval/rrf.py` | Reciprocal Rank Fusion (used at per-query and cross-query levels) |
| `retrieval/reranker.py` | Cohere `rerank-english-v3.0` reranker |
| `retrieval/retrieval_pipeline.py` | Orchestrator — wires all steps together |

---

## Environment Variables (a:\RAG project\.env)

```env
PINECONE_INDEX_NAME=rag-project
PINECONE_NAMESPACE=default
EMBEDDING_MODEL=models/gemini-embedding-001
EMBEDDING_DIMENSION=768
EMBEDDING_BATCH_SIZE=10
LLM_MODEL=models/gemini-2.5-flash
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=8192
CHUNK_MAX_CHARACTERS=4000
CHUNK_OVERLAP=200
NEW_AFTER_N_CHARS=3800

# Legacy retrieval (used by mmr_retrieval fallback only)
RETRIEVAL_TOP_K=10
RETRIEVAL_FETCH_K=30
RETRIEVAL_LAMBDA=0.5

# Cohere reranker
COHERE_API_KEY=<your_key>

# Multi-query hybrid pipeline
MULTIQUERY_COUNT=3            # sub-queries generated per question
RETRIEVAL_VECTOR_TOP_K=10     # vector results per sub-query
RETRIEVAL_KEYWORD_TOP_K=10    # keyword (BM25) results per sub-query
RRF_K=60                      # RRF smoothing constant
RERANK_TOP_N=5                # docs returned after Cohere rerank

UPLOAD_DIR=uploads
MAX_FILE_SIZE_MB=50
ALLOWED_EXTENSIONS=pdf,docx
FRONTEND_URL=http://localhost:5173
LOG_LEVEL=INFO
```

---

## Pinecone Configuration

- **Index name:** `rag-hybrid`
- **Dimension:** 768 (matches `models/gemini-embedding-001`)
- **Metric:** dotproduct ← required for sparse-dense hybrid search
- **Namespace:** `default`
- **Status:** Already created and ready to use

---

## Bugs Fixed (History)

### Bug 1 — Vite proxy ECONNREFUSED ::1:8000
- **File:** `frontend/vite.config.ts`
- **Cause:** Node 18+ resolves `localhost` → `::1` (IPv6); FastAPI only binds IPv4
- **Fix:** Changed proxy target from `http://localhost:8000` → `http://127.0.0.1:8000`

### Bug 2 — libmagic ImportError on Windows
- **Cause:** `python-magic` 0.4.27 (pulled in by unstructured) and `python-magic-bin` 0.4.14 conflict
  — their `loader.py` files are different versions and don't agree on DLL location
- **Fix:** `pip uninstall python-magic python-magic-bin -y && pip install python-magic-bin==0.4.14`
  — install only `python-magic-bin` which provides both the Python module AND `libmagic.dll`

### Bug 3 — Gemini DefaultCredentialsError / API key not loading
- **File:** `backend/config.py`
- **Cause:** `env_file=".env"` is relative to CWD. Running uvicorn from `backend/` looks for
  `backend/.env` which doesn't exist. The `.env` lives at the project root.
- **Fix:** `config.py` now uses `Path(__file__).parent` to resolve the `.env` absolute path,
  searching both `backend/.env` → `project-root/.env`

### Bug 4 — `TypeError: 'NoneType' object is not callable` in chat pipeline
- **File:** `backend/app/rag/retrieval/pinecone_store.py`
- **Cause:** Pinecone SDK v5 (`pinecone==5.4.2`) returns `ScoredVector` model objects from
  `index.query()`, NOT plain Python dicts. Downstream code in `rrf.py` called `dict(match)` on
  these objects (line 52), which triggers `TypeError: 'NoneType' object is not callable` because
  the Pinecone model objects don't implement the mapping protocol for the built-in `dict()` constructor.
- **Fix:** In both `vector_search()` and `keyword_search()`, convert matches to plain dicts immediately
  after the query: `matches = [m.to_dict() if hasattr(m, "to_dict") else m for m in raw_matches]`

---

## Known Gotchas

1. **Always use the venv**: Run `backend\.venv\Scripts\Activate.ps1` before uvicorn
2. **python-magic-bin only**: Never install plain `python-magic` alongside it — causes DLL conflict on Windows
3. **IPv4 proxy**: Vite proxy must use `127.0.0.1`, not `localhost` (IPv6 issue on Node 18+)
4. **Background task errors**: Ingestion failures update status to `"failed"` in documents.json — check the uvicorn terminal for structlog output
5. **Pinecone metadata limit**: Text stored in Pinecone metadata is truncated to 3000 chars (Pinecone limit is ~40KB per vector metadata, but we keep it reasonable)
6. **Chat history is in-memory**: Restarting the server clears all chat sessions
7. **Documents registry**: `uploads/documents.json` persists across server restarts
