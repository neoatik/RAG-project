import { useRef, useEffect, useState } from 'react'
import { Send, Square, Trash2, MessageSquare, Menu, BookMarked } from 'lucide-react'
import { cn } from '../../lib/utils'
import { ChatMessage } from '../chat/ChatMessage'
import { useChat } from '../../hooks/useChat'
import type { SourceChunk } from '../../types'

const SUGGESTIONS = [
  'Summarize the main points of this document',
  'What are the key findings mentioned?',
  'List all the important dates and deadlines',
  'What conclusions does the document reach?',
]

interface ChatPanelProps {
  onSourcesChange: (sources: SourceChunk[]) => void
  isSidebarOpen: boolean
  setIsSidebarOpen: (val: boolean) => void
  isSourcePanelOpen: boolean
  setIsSourcePanelOpen: (val: boolean) => void
  setSelectedSource: (src: SourceChunk | null) => void
}

export function ChatPanel({
  onSourcesChange,
  isSidebarOpen,
  setIsSidebarOpen,
  isSourcePanelOpen,
  setIsSourcePanelOpen,
  setSelectedSource,
}: ChatPanelProps) {
  const { messages, isStreaming, sendMessage, stopStreaming, clearHistory, activeSources, setSourcesFromMessage } = useChat()
  const [input, setInput] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  // Sync active sources from useChat hook to parent App state
  useEffect(() => {
    onSourcesChange(activeSources)
  }, [activeSources, onSourcesChange])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    const q = input.trim()
    if (!q || isStreaming) return
    setInput('')
    sendMessage(q)
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleSourceClick = (sources: SourceChunk[]) => {
    setSourcesFromMessage(sources)
    onSourcesChange(sources)
  }

  return (
    <main className="flex flex-col flex-1 h-full overflow-hidden bg-[#0a0a0f]">
      {/* Top bar */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-[#1e1e2e]">
        <div className="flex items-center gap-2">
          {!isSidebarOpen && (
            <button
              onClick={() => setIsSidebarOpen(true)}
              className="p-1.5 rounded-lg hover:bg-[#1c1c28] text-[#5c5c78] hover:text-[#9898b0] mr-2"
              title="Open Sidebar"
            >
              <Menu className="w-4 h-4" />
            </button>
          )}
          <MessageSquare className="w-4 h-4 text-indigo-400" />
          <span className="text-sm font-medium text-[#e8e8f0]">Chat</span>
          {messages.length > 0 && (
            <span className="badge bg-[#16161f] text-[#9898b0] border-[#2a2a3a] text-[10px]">
              {Math.floor(messages.length / 2)} Q&A
            </span>
          )}
        </div>
        <div className="flex items-center gap-3">
          {messages.length > 0 && (
            <button
              onClick={clearHistory}
              className="btn-ghost flex items-center gap-1.5 text-xs"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Clear
            </button>
          )}
          {!isSourcePanelOpen && (
            <button
              onClick={() => setIsSourcePanelOpen(true)}
              className="p-1.5 rounded-lg hover:bg-[#1c1c28] text-[#5c5c78] hover:text-[#9898b0] flex items-center gap-1.5 text-xs font-medium border border-[#2a2a3a] bg-[#111118]"
              title="Open Sources"
            >
              <BookMarked className="w-3.5 h-3.5" />
              Sources
            </button>
          )}
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-5">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center animate-fade-in">
            <div className="w-16 h-16 rounded-3xl bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center mb-5 glow-accent">
              <MessageSquare className="w-7 h-7 text-indigo-400" />
            </div>
            <h2 className="text-xl font-semibold text-[#e8e8f0] mb-2">Ask anything about your documents</h2>
            <p className="text-sm text-[#5c5c78] max-w-md mb-8">
              Upload documents from the sidebar, then ask questions. Every answer is grounded in your documents with source citations.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => { setInput(s); inputRef.current?.focus() }}
                  className="text-left text-xs text-[#9898b0] p-3 rounded-xl border border-[#2a2a3a]
                             hover:border-indigo-500/40 hover:bg-[#16161f] hover:text-[#e8e8f0] transition-all duration-200"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <ChatMessage
            key={msg.id}
            message={msg}
            onSourceClick={handleSourceClick}
            onViewSource={(source) => {
              setSelectedSource(source)
              setIsSourcePanelOpen(true)
              setTimeout(() => {
                const el = document.getElementById(`source-card-${source.chunk_id}`)
                if (el) {
                  el.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
                }
              }, 100)
            }}
          />
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div className="px-6 pb-6">
        <div className={cn(
          'flex items-end gap-2 p-3 rounded-2xl border border-[#2a2a3a] bg-[#111118]',
          'focus-within:border-indigo-500/50 focus-within:bg-[#13131c] transition-all duration-200'
        )}>
          <textarea
            ref={inputRef}
            id="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isStreaming}
            placeholder="Ask a question about your documents…"
            rows={1}
            className="flex-1 bg-transparent text-[#e8e8f0] placeholder-[#5c5c78] text-sm resize-none
                       outline-none leading-relaxed max-h-36 overflow-y-auto py-1"
            style={{ fieldSizing: 'content' } as React.CSSProperties}
          />
          <button
            id="send-btn"
            onClick={isStreaming ? stopStreaming : handleSend}
            disabled={!isStreaming && !input.trim()}
            className={cn(
              'w-9 h-9 rounded-xl flex items-center justify-center shrink-0 transition-all duration-200',
              isStreaming
                ? 'bg-red-500/20 border border-red-500/30 text-red-400 hover:bg-red-500/30'
                : input.trim()
                  ? 'bg-indigo-600 text-white hover:bg-indigo-500 shadow-lg shadow-indigo-500/20 active:scale-95'
                  : 'bg-[#1c1c28] text-[#5c5c78] cursor-not-allowed'
            )}
          >
            {isStreaming
              ? <Square className="w-4 h-4" />
              : <Send className="w-4 h-4" />
            }
          </button>
        </div>
        <p className="text-[10px] text-[#5c5c78] text-center mt-2">
          Answers are grounded in uploaded documents · Shift+Enter for new line
        </p>
      </div>
    </main>
  )
}
