// ── Document types ────────────────────────────────────────────────────────────

export interface Document {
  document_id: string
  filename: string
  status: 'processing' | 'ready' | 'failed'
  file_size: number
  page_count: number
  chunk_count: number
  upload_time: string
  content_types: string[]
}

export interface DocumentListResponse {
  documents: Document[]
  total: number
}

export interface UploadResponse {
  document_id: string
  filename: string
  status: string
  message: string
}

// ── Chat types ────────────────────────────────────────────────────────────────

export interface SourceChunk {
  chunk_id: string
  source_file: string
  page_number: number
  section_title: string
  content_type: string
  text_preview: string
  relevance_score: number
}

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources?: SourceChunk[]
  timestamp: Date
  isStreaming?: boolean
}

export interface ChatRequest {
  question: string
  session_id?: string
  namespace?: string
}

// ── SSE stream event ──────────────────────────────────────────────────────────

export interface StreamEvent {
  type: 'token' | 'sources' | 'error' | 'done'
  data: string | SourceChunk[] | { session_id: string } | null
}
