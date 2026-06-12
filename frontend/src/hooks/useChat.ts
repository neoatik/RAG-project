import { useState, useCallback, useRef } from 'react'
import type { Message, SourceChunk } from '../types'
import { streamChat } from '../lib/api'
import { generateId } from '../lib/utils'

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [activeSources, setActiveSources] = useState<SourceChunk[]>([])
  const sessionIdRef = useRef<string | undefined>(undefined)
  const abortRef = useRef<(() => void) | null>(null)

  const sendMessage = useCallback((question: string) => {
    if (!question.trim() || isStreaming) return

    // Add user message
    const userMsg: Message = {
      id: generateId(),
      role: 'user',
      content: question,
      timestamp: new Date(),
    }

    const assistantMsgId = generateId()
    const assistantMsg: Message = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      sources: [],
      timestamp: new Date(),
      isStreaming: true,
    }

    setMessages((prev) => [...prev, userMsg, assistantMsg])
    setIsStreaming(true)
    setActiveSources([])

    abortRef.current = streamChat(
      question,
      sessionIdRef.current,
      // onToken
      (token) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId ? { ...m, content: m.content + token } : m
          )
        )
      },
      // onSources
      (sources) => {
        setActiveSources(sources)
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId ? { ...m, sources } : m
          )
        )
      },
      // onDone
      (sid) => {
        if (sid) sessionIdRef.current = sid
        setIsStreaming(false)
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId ? { ...m, isStreaming: false } : m
          )
        )
      },
      // onError
      (err) => {
        setIsStreaming(false)
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: m.content || `Error: ${err}`,
                  isStreaming: false,
                }
              : m
          )
        )
      }
    )
  }, [isStreaming])

  const stopStreaming = useCallback(() => {
    abortRef.current?.()
    setIsStreaming(false)
  }, [])

  const clearHistory = useCallback(() => {
    setMessages([])
    setActiveSources([])
    sessionIdRef.current = undefined
  }, [])

  const setSourcesFromMessage = useCallback((sources: SourceChunk[]) => {
    setActiveSources(sources)
  }, [])

  return {
    messages,
    isStreaming,
    activeSources,
    sendMessage,
    stopStreaming,
    clearHistory,
    setSourcesFromMessage,
  }
}
