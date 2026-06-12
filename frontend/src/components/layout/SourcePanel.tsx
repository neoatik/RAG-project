import { BookMarked, ChevronRight } from 'lucide-react'
import { SourceCard } from '../chat/SourceCard'
import { cn } from '../../lib/utils'
import type { SourceChunk } from '../../types'

interface SourcePanelProps {
  sources: SourceChunk[]
  isOpen: boolean
  setIsOpen: (val: boolean) => void
  selectedSource: SourceChunk | null
  setSelectedSource: (src: SourceChunk | null) => void
}

export function SourcePanel({
  sources,
  isOpen,
  setIsOpen,
  selectedSource,
  setSelectedSource,
}: SourcePanelProps) {
  return (
    <aside className={cn(
      "flex flex-col h-full border-l border-[#1e1e2e] bg-[#0d0d14] transition-all duration-300 ease-in-out shrink-0",
      "md:relative md:translate-x-0 absolute right-0 z-30",
      isOpen ? "w-72 translate-x-0" : "w-0 md:w-0 translate-x-full md:translate-x-0 overflow-hidden border-none"
    )}>
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-[#1e1e2e]">
        <BookMarked className="w-4 h-4 text-[#9898b0]" />
        <span className="text-sm font-medium text-[#e8e8f0]">Sources</span>
        {sources.length > 0 && (
          <span className="badge bg-indigo-500/20 text-indigo-300 border-indigo-500/30 text-[10px]">
            {sources.length}
          </span>
        )}
        <button
          onClick={() => setIsOpen(false)}
          className="ml-auto p-1 rounded hover:bg-[#1c1c28] text-[#5c5c78] hover:text-[#9898b0]"
          title="Collapse Sources"
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* Source cards */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {sources.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center px-4 py-12">
            <div className="w-12 h-12 rounded-2xl bg-[#16161f] border border-[#2a2a3a] flex items-center justify-center mb-3">
              <BookMarked className="w-5 h-5 text-[#5c5c78]" />
            </div>
            <p className="text-sm text-[#9898b0] font-medium">No sources yet</p>
            <p className="text-xs text-[#5c5c78] mt-1">
              Sources will appear here when you ask a question
            </p>
          </div>
        ) : (
          sources.map((source, i) => (
            <div key={source.chunk_id} id={`source-card-${source.chunk_id}`}>
              <SourceCard
                source={source}
                index={i + 1}
                isActive={selectedSource?.chunk_id === source.chunk_id}
                isSelected={selectedSource?.chunk_id === source.chunk_id}
              />
            </div>
          ))
        )}
      </div>

      {/* Footer */}
      {sources.length > 0 && (
        <div className="p-3 border-t border-[#1e1e2e]">
          <p className="text-[10px] text-[#5c5c78] text-center">
            {sources.length} chunk{sources.length > 1 ? 's' : ''} retrieved via MMR
          </p>
        </div>
      )}
    </aside>
  )
}
