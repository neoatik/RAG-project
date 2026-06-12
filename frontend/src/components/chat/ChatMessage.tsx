import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { User, Bot, ChevronRight } from 'lucide-react'
import { cn, getContentTypeBadge } from '../../lib/utils'
import type { Message, SourceChunk } from '../../types'

interface ChatMessageProps {
  message: Message
  onSourceClick: (sources: SourceChunk[]) => void
  onViewSource: (source: SourceChunk) => void
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 py-2">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce"
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </div>
  )
}

function CitationBadge({
  index,
  sources,
  onViewSource,
}: {
  index: number
  sources: SourceChunk[]
  onViewSource: (src: SourceChunk) => void
}) {
  const [showPopover, setShowPopover] = useState(false)
  const popoverRef = useRef<HTMLDivElement>(null)

  const source = sources[index - 1]
  if (!source) return <span className="text-xs text-[#5c5c78]">[{index}]</span>

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (popoverRef.current && !popoverRef.current.contains(event.target as Node)) {
        setShowPopover(false)
      }
    }
    if (showPopover) {
      document.addEventListener('mousedown', handleClickOutside)
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [showPopover])

  return (
    <span
      className="relative inline-block mx-0.5 select-none"
      onMouseEnter={() => setShowPopover(true)}
      onMouseLeave={() => setShowPopover(false)}
    >
      <button
        onClick={(e) => {
          e.stopPropagation()
          setShowPopover(!showPopover)
        }}
        className="w-[18px] h-[18px] min-w-[18px] rounded-full bg-[#2a2a3a] hover:bg-indigo-600 hover:text-white text-[10px] font-bold text-[#9898b0] inline-flex items-center justify-center transition-all focus:outline-none"
      >
        {index}
      </button>

      {showPopover && (
        <div
          ref={popoverRef}
          className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-80 bg-[#16161f] border border-[#2a2a3a] rounded-xl shadow-2xl z-50 p-4 animate-fade-in text-left text-xs"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="font-semibold text-white truncate max-w-[200px]">
              {source.source_file}
            </span>
            <span className="text-[10px] text-[#5c5c78] shrink-0">
              Page {source.page_number}
            </span>
          </div>
          {source.section_title && (
            <div className="text-[10px] text-indigo-400 font-medium truncate mb-2">
              {source.section_title}
            </div>
          )}
          <div className="text-[#9898b0] leading-relaxed max-h-32 overflow-y-auto mb-3 pr-1 text-[11px] border-t border-[#2a2a3a] pt-2">
            {source.text_preview}
          </div>
          <div className="flex justify-end border-t border-[#2a2a3a] pt-2">
            <button
              onClick={() => {
                setShowPopover(false)
                onViewSource(source)
              }}
              className="text-indigo-400 hover:text-indigo-300 font-semibold text-[11px] transition-colors"
            >
              View source
            </button>
          </div>
        </div>
      )}
    </span>
  )
}

export function ChatMessage({ message, onSourceClick, onViewSource }: ChatMessageProps) {
  const isUser = message.role === 'user'

  const preprocessContent = (content: string) => {
    // Replace [Source N] with [N](#citation-N)
    return content.replace(/\[Source (\d+)\]/g, '[$1](#citation-$1)')
  }

  return (
    <div className={cn('flex gap-3 animate-fade-in', isUser && 'flex-row-reverse')}>
      {/* Avatar */}
      <div className={cn(
        'w-8 h-8 rounded-full flex items-center justify-center shrink-0 mt-0.5',
        isUser
          ? 'bg-indigo-600/20 border border-indigo-500/30'
          : 'bg-[#16161f] border border-[#2a2a3a]'
      )}>
        {isUser
          ? <User className="w-4 h-4 text-indigo-400" />
          : <Bot className="w-4 h-4 text-[#9898b0]" />
        }
      </div>

      {/* Content */}
      <div className={cn('max-w-[80%] space-y-2', isUser && 'items-end flex flex-col')}>
        <div className={cn(
          'px-4 py-3 text-sm',
          isUser ? 'chat-bubble-user text-[#e8e8f0]' : 'chat-bubble-ai'
        )}>
          {isUser ? (
            <p className="text-[#e8e8f0]">{message.content}</p>
          ) : (
            <div className="prose-dark text-sm leading-relaxed">
              {message.content ? (
                <ReactMarkdown
                  components={{
                    a: ({ href, children }) => {
                      if (href && href.startsWith('#citation-')) {
                        const index = parseInt(href.replace('#citation-', ''), 10)
                        if (!isNaN(index)) {
                          return (
                            <CitationBadge
                              index={index}
                              sources={message.sources || []}
                              onViewSource={onViewSource}
                            />
                          )
                        }
                      }
                      return (
                        <a href={href} target="_blank" rel="noreferrer" className="text-indigo-400 hover:underline">
                          {children}
                        </a>
                      )
                    }
                  }}
                >
                  {preprocessContent(message.content)}
                </ReactMarkdown>
              ) : (
                <TypingIndicator />
              )}
              {message.isStreaming && message.content && (
                <span className="typing-cursor" />
              )}
            </div>
          )}
        </div>

        {/* Source badges */}
        {!isUser && message.sources && message.sources.length > 0 && !message.isStreaming && (
          <button
            onClick={() => onSourceClick(message.sources!)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#16161f] border border-[#2a2a3a]
                       hover:border-indigo-500/40 hover:bg-[#1c1c28] transition-all duration-200 group text-left"
          >
            <div className="flex -space-x-1">
              {[...new Set(message.sources.map((s) => s.content_type))].slice(0, 3).map((type) => {
                const { color } = getContentTypeBadge(type)
                return (
                  <div key={type} className={cn('w-5 h-5 rounded-full border border-[#0a0a0f] flex items-center justify-center text-[9px]', color)}>
                    {type[0].toUpperCase()}
                  </div>
                )
              })}
            </div>
            <span className="text-xs text-[#9898b0] group-hover:text-[#e8e8f0] transition-colors">
              {message.sources.length} source{message.sources.length > 1 ? 's' : ''}
            </span>
            <ChevronRight className="w-3 h-3 text-[#5c5c78] group-hover:text-indigo-400 transition-colors ml-auto" />
          </button>
        )}
      </div>
    </div>
  )
}
