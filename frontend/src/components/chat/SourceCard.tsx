import { useState, useEffect } from 'react'
import { ChevronDown, ChevronUp, FileText, Hash } from 'lucide-react'
import { cn, getContentTypeBadge } from '../../lib/utils'
import type { SourceChunk } from '../../types'

interface SourceCardProps {
  source: SourceChunk
  index: number
  isActive?: boolean
  isSelected?: boolean
}

export function SourceCard({ source, index, isActive, isSelected }: SourceCardProps) {
  const [expanded, setExpanded] = useState(false)
  const { label, color } = getContentTypeBadge(source.content_type)

  useEffect(() => {
    if (isSelected) {
      setExpanded(true)
    }
  }, [isSelected])

  return (
    <div
      className={cn(
        'glass-card-hover p-3.5 cursor-pointer transition-all duration-200',
        isActive && 'source-card-active'
      )}
      onClick={() => setExpanded(!expanded)}
    >
      {/* Header row */}
      <div className="flex items-start gap-2.5">
        <div className="w-7 h-7 rounded-lg bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center shrink-0 text-xs font-bold text-indigo-400">
          {index}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 mb-1 flex-wrap">
            <span className={cn('badge text-[10px]', color)}>{label}</span>
            {source.relevance_score > 0 && (
              <span className="badge bg-[#111118] text-[#9898b0] border-[#2a2a3a] text-[10px]">
                {(source.relevance_score * 100).toFixed(0)}% match
              </span>
            )}
          </div>
          <div className="flex items-center gap-1.5 text-xs text-[#9898b0]">
            <FileText className="w-3 h-3 shrink-0" />
            <span className="truncate font-medium text-[#e8e8f0]">{source.source_file}</span>
            <span className="text-[#5c5c78] shrink-0">· p.{source.page_number}</span>
          </div>
          {source.section_title && (
            <div className="flex items-center gap-1 mt-0.5 text-[10px] text-[#5c5c78]">
              <Hash className="w-2.5 h-2.5" />
              <span className="truncate">{source.section_title}</span>
            </div>
          )}
        </div>
        <div className="shrink-0 text-[#5c5c78]">
          {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </div>
      </div>

      {/* Expanded text preview */}
      {expanded && (
        <div className="mt-3 pt-3 border-t border-[#2a2a3a]">
          <p className="text-xs text-[#9898b0] leading-relaxed line-clamp-10">
            {source.text_preview}
          </p>
        </div>
      )}
    </div>
  )
}
