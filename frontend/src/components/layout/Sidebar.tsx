import { useState } from 'react'
import { FileText, Trash2, Upload, RefreshCw, CheckCircle2, Clock, XCircle, ChevronDown, BookOpen, ChevronLeft } from 'lucide-react'
import { cn, formatFileSize, formatDate, getFileIcon } from '../../lib/utils'
import { useDocuments, useDeleteDocument } from '../../hooks/useDocuments'
import { DropZone } from '../upload/DropZone'
import type { Document } from '../../types'

function StatusIcon({ status }: { status: Document['status'] }) {
  if (status === 'ready') return <CheckCircle2 className="w-3 h-3 text-emerald-400" />
  if (status === 'processing') return <RefreshCw className="w-3 h-3 text-indigo-400 animate-spin" />
  return <XCircle className="w-3 h-3 text-red-400" />
}

function DocItem({ doc }: { doc: Document }) {
  const { mutate: del, isPending } = useDeleteDocument()
  const [expanded, setExpanded] = useState(false)

  return (
    <div className={cn('glass-card p-3 transition-all duration-200', doc.status === 'ready' && 'hover:border-indigo-500/30')}>
      <div className="flex items-start gap-2.5">
        <span className="text-xl mt-0.5 select-none">{getFileIcon(doc.filename)}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5">
            <StatusIcon status={doc.status} />
            <p className="text-sm font-medium text-[#e8e8f0] truncate">{doc.filename}</p>
          </div>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-xs text-[#5c5c78]">{formatFileSize(doc.file_size)}</span>
            {doc.page_count > 0 && (
              <span className="text-xs text-[#5c5c78]">· {doc.page_count}p</span>
            )}
            {doc.chunk_count > 0 && (
              <span className="text-xs text-[#5c5c78]">· {doc.chunk_count} chunks</span>
            )}
          </div>
          {doc.status === 'processing' && (
            <div className="mt-2 h-0.5 bg-[#2a2a3a] rounded-full overflow-hidden">
              <div className="h-full bg-indigo-500 rounded-full shimmer w-3/4" />
            </div>
          )}
        </div>
        <div className="flex items-center gap-1 shrink-0">
          {doc.chunk_count > 0 && (
            <button
              onClick={() => setExpanded(!expanded)}
              className="p-1.5 rounded-lg hover:bg-[#1c1c28] text-[#5c5c78] hover:text-[#9898b0] transition-all"
            >
              <ChevronDown className={cn('w-3.5 h-3.5 transition-transform', expanded && 'rotate-180')} />
            </button>
          )}
          <button
            onClick={() => del(doc.document_id)}
            disabled={isPending}
            className="p-1.5 rounded-lg hover:bg-red-500/10 text-[#5c5c78] hover:text-red-400 transition-all"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {expanded && doc.content_types.length > 0 && (
        <div className="mt-2 pt-2 border-t border-[#2a2a3a] flex flex-wrap gap-1">
          {doc.content_types.map((t) => (
            <span key={t} className="badge bg-[#111118] text-[#9898b0] border-[#2a2a3a] text-[10px]">
              {t}
            </span>
          ))}
          <span className="text-[10px] text-[#5c5c78] ml-auto">{formatDate(doc.upload_time)}</span>
        </div>
      )}
    </div>
  )
}

export function Sidebar({ isOpen, setIsOpen }: { isOpen: boolean; setIsOpen: (val: boolean) => void }) {
  const { data, isLoading, refetch } = useDocuments()
  const [showUpload, setShowUpload] = useState(false)
  const docs = data?.documents ?? []
  const readyCount = docs.filter((d) => d.status === 'ready').length

  return (
    <>
      <aside className={cn(
        "flex flex-col h-full border-r border-[#1e1e2e] bg-[#0d0d14] transition-all duration-300 ease-in-out shrink-0",
        "md:relative md:translate-x-0 absolute z-30",
        isOpen ? "w-72 translate-x-0" : "w-0 md:w-0 -translate-x-full md:translate-x-0 overflow-hidden border-none"
      )}>
        {/* Header */}
        <div className="p-4 border-b border-[#1e1e2e]">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center">
                <BookOpen className="w-4 h-4 text-indigo-400" />
              </div>
              <div>
                <h1 className="text-sm font-semibold text-white">DocuMind</h1>
                <p className="text-[10px] text-[#5c5c78]">AI Document Assistant</p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-1 rounded hover:bg-[#1c1c28] text-[#5c5c78] hover:text-[#9898b0]"
              title="Collapse Sidebar"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          </div>
          <button
            id="upload-btn"
            onClick={() => setShowUpload(true)}
            className="btn-primary w-full flex items-center justify-center gap-2 text-sm"
          >
            <Upload className="w-4 h-4" />
            Upload Document
          </button>
        </div>

        {/* Document Count */}
        <div className="flex items-center justify-between px-4 py-2.5">
          <div className="flex items-center gap-2">
            <FileText className="w-3.5 h-3.5 text-[#5c5c78]" />
            <span className="text-xs text-[#5c5c78]">Documents</span>
            {readyCount > 0 && (
              <span className="badge bg-indigo-500/20 text-indigo-300 border-indigo-500/30 text-[10px]">
                {readyCount} ready
              </span>
            )}
          </div>
          <button onClick={() => refetch()} className="p-1 rounded hover:bg-[#1c1c28] transition-colors">
            <RefreshCw className="w-3 h-3 text-[#5c5c78]" />
          </button>
        </div>

        {/* Document List */}
        <div className="flex-1 overflow-y-auto px-3 pb-3 space-y-2">
          {isLoading && (
            <div className="space-y-2 mt-1">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-16 rounded-xl shimmer" />
              ))}
            </div>
          )}

          {!isLoading && docs.length === 0 && (
            <div className="flex flex-col items-center justify-center py-12 text-center px-4">
              <div className="w-12 h-12 rounded-2xl bg-[#16161f] border border-[#2a2a3a] flex items-center justify-center mb-3">
                <FileText className="w-5 h-5 text-[#5c5c78]" />
              </div>
              <p className="text-sm text-[#9898b0] font-medium">No documents yet</p>
              <p className="text-xs text-[#5c5c78] mt-1">Upload a PDF or DOCX to get started</p>
            </div>
          )}

          {!isLoading && docs.map((doc) => (
            <DocItem key={doc.document_id} doc={doc} />
          ))}
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-[#1e1e2e]">
          <p className="text-[10px] text-[#5c5c78] text-center">
            Powered by Gemini + Pinecone
          </p>
        </div>
      </aside>

      {showUpload && <DropZone onClose={() => setShowUpload(false)} />}
    </>
  )
}
