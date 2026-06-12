import { useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, X, FileText, AlertCircle } from 'lucide-react'
import { cn, formatFileSize } from '../../lib/utils'
import { useUploadDocument } from '../../hooks/useDocuments'

interface DropZoneProps {
  onClose: () => void
}

const MAX_SIZE = 50 * 1024 * 1024 // 50MB
const ACCEPTED = { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'] }

export function DropZone({ onClose }: DropZoneProps) {
  const [uploadQueue, setUploadQueue] = useState<{ file: File; status: 'pending' | 'uploading' | 'done' | 'error'; error?: string }[]>([])
  const { mutateAsync: upload } = useUploadDocument()

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    accept: ACCEPTED,
    maxSize: MAX_SIZE,
    onDrop: async (accepted) => {
      const newItems = accepted.map((f) => ({ file: f, status: 'pending' as const }))
      setUploadQueue((prev) => [...prev, ...newItems])

      for (const item of newItems) {
        setUploadQueue((prev) => prev.map((q) => q.file === item.file ? { ...q, status: 'uploading' } : q))
        try {
          await upload(item.file)
          setUploadQueue((prev) => prev.map((q) => q.file === item.file ? { ...q, status: 'done' } : q))
        } catch (err: unknown) {
          const msg = err instanceof Error ? err.message : 'Upload failed'
          setUploadQueue((prev) => prev.map((q) => q.file === item.file ? { ...q, status: 'error', error: msg } : q))
        }
      }
    },
  })

  const allDone = uploadQueue.length > 0 && uploadQueue.every((q) => q.status === 'done' || q.status === 'error')

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={(e) => e.target === e.currentTarget && allDone && onClose()}>
      <div className="glass-card w-full max-w-lg p-6 animate-slide-up">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-lg font-semibold text-white">Upload Documents</h2>
            <p className="text-sm text-[#9898b0] mt-0.5">PDF and DOCX supported · Max 50MB each</p>
          </div>
          <button onClick={onClose} className="btn-ghost p-2 rounded-lg">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Drop Zone */}
        <div
          {...getRootProps()}
          className={cn(
            'border-2 border-dashed border-[#2a2a3a] rounded-xl p-10 text-center cursor-pointer',
            'transition-all duration-200 hover:border-indigo-500/50 hover:bg-indigo-500/5',
            isDragActive && 'dropzone-active'
          )}
        >
          <input {...getInputProps()} />
          <div className={cn(
            'w-14 h-14 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center mx-auto mb-4',
            'transition-transform duration-200',
            isDragActive && 'scale-110'
          )}>
            <Upload className={cn('w-6 h-6', isDragActive ? 'text-indigo-400' : 'text-[#9898b0]')} />
          </div>
          {isDragActive ? (
            <p className="text-indigo-400 font-medium">Drop files here…</p>
          ) : (
            <>
              <p className="text-[#e8e8f0] font-medium">Drag files here or <span className="text-indigo-400">browse</span></p>
              <p className="text-sm text-[#5c5c78] mt-1">PDF, DOCX</p>
            </>
          )}
        </div>

        {/* Rejections */}
        {fileRejections.length > 0 && (
          <div className="mt-3 p-3 bg-red-500/10 border border-red-500/20 rounded-lg flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-red-400 mt-0.5 shrink-0" />
            <div className="text-sm text-red-300">
              {fileRejections.map(({ file, errors }) => (
                <div key={file.name}>{file.name}: {errors.map((e) => e.message).join(', ')}</div>
              ))}
            </div>
          </div>
        )}

        {/* Upload Queue */}
        {uploadQueue.length > 0 && (
          <div className="mt-4 space-y-2">
            {uploadQueue.map(({ file, status, error }) => (
              <div key={file.name} className="flex items-center gap-3 p-3 bg-[#111118] rounded-lg border border-[#2a2a3a]">
                <div className="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center shrink-0">
                  <FileText className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-[#e8e8f0] truncate">{file.name}</p>
                  <p className="text-xs text-[#5c5c78]">{formatFileSize(file.size)}</p>
                  {status === 'uploading' && (
                    <div className="mt-1.5 h-1 bg-[#2a2a3a] rounded-full overflow-hidden">
                      <div className="h-full bg-indigo-500 rounded-full shimmer w-2/3" />
                    </div>
                  )}
                  {error && <p className="text-xs text-red-400 mt-0.5">{error}</p>}
                </div>
                <div className="shrink-0 text-xs font-medium">
                  {status === 'uploading' && <span className="text-indigo-400">Uploading…</span>}
                  {status === 'done' && <span className="text-emerald-400">✓ Done</span>}
                  {status === 'error' && <span className="text-red-400">✗ Failed</span>}
                  {status === 'pending' && <span className="text-[#5c5c78]">Pending</span>}
                </div>
              </div>
            ))}
          </div>
        )}

        {allDone && (
          <button onClick={onClose} className="btn-primary w-full mt-4 text-center">
            Done
          </button>
        )}
      </div>
    </div>
  )
}
