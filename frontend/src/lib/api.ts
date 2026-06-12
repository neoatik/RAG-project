import axios from 'axios'
import type { DocumentListResponse, UploadResponse, SourceChunk, StreamEvent } from '../types'

const api = axios.create({
  baseURL: '',  // Uses Vite proxy
  timeout: 60000,
})

// ── Documents ─────────────────────────────────────────────────────────────────

export const fetchDocuments = async (): Promise<DocumentListResponse> => {
  const { data } = await api.get('/api/documents')
  return data
}

export const uploadDocument = async (file: File): Promise<UploadResponse> => {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/api/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export const deleteDocument = async (documentId: string): Promise<void> => {
  await api.delete(`/api/documents/${documentId}`)
}

export const checkHealth = async () => {
  const { data } = await api.get('/health')
  return data
}

// ── Chat (sync fallback) ──────────────────────────────────────────────────────

export const chatSync = async (question: string, sessionId?: string) => {
  const { data } = await api.post('/api/chat/sync', { question, session_id: sessionId })
  return data
}

// ── Chat SSE stream ───────────────────────────────────────────────────────────

export function streamChat(
  question: string,
  sessionId: string | undefined,
  onToken: (token: string) => void,
  onSources: (sources: SourceChunk[]) => void,
  onDone: (sessionId: string) => void,
  onError: (err: string) => void
): () => void {
  const url = new URL('/api/chat', window.location.origin)
  // SSE via fetch + ReadableStream
  const controller = new AbortController()

  ;(async () => {
    try {
      const response = await fetch(url.toString(), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, session_id: sessionId }),
        signal: controller.signal,
      })

      if (!response.ok || !response.body) {
        onError(`Server error: ${response.status}`)
        return
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          try {
            const event: StreamEvent = JSON.parse(line.slice(6))
            if (event.type === 'token') {
              onToken(event.data as string)
            } else if (event.type === 'sources') {
              onSources(event.data as SourceChunk[])
            } else if (event.type === 'error') {
              onError(event.data as string)
            } else if (event.type === 'done') {
              const payload = event.data as { session_id: string }
              onDone(payload?.session_id ?? '')
            }
          } catch {
            // Skip malformed lines
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error && err.name !== 'AbortError') {
        onError(err.message)
      }
    }
  })()

  return () => controller.abort()
}
