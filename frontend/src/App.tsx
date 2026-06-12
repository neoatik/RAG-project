import { useState } from 'react'
import { Sidebar } from './components/layout/Sidebar'
import { ChatPanel } from './components/layout/ChatPanel'
import { SourcePanel } from './components/layout/SourcePanel'
import type { SourceChunk } from './types'

export default function App() {
  const [activeSources, setActiveSources] = useState<SourceChunk[]>([])
  const [isSidebarOpen, setIsSidebarOpen] = useState(true)
  const [isSourcePanelOpen, setIsSourcePanelOpen] = useState(false)
  const [selectedSource, setSelectedSource] = useState<SourceChunk | null>(null)

  return (
    <div className="flex h-screen overflow-hidden bg-[#0a0a0f] relative">
      {/* Left: Document sidebar */}
      <Sidebar isOpen={isSidebarOpen} setIsOpen={setIsSidebarOpen} />

      {/* Center: Chat panel */}
      <ChatPanel
        onSourcesChange={setActiveSources}
        isSidebarOpen={isSidebarOpen}
        setIsSidebarOpen={setIsSidebarOpen}
        isSourcePanelOpen={isSourcePanelOpen}
        setIsSourcePanelOpen={setIsSourcePanelOpen}
        setSelectedSource={setSelectedSource}
      />

      {/* Right: Source panel */}
      <SourcePanel
        sources={activeSources}
        isOpen={isSourcePanelOpen}
        setIsOpen={setIsSourcePanelOpen}
        selectedSource={selectedSource}
        setSelectedSource={setSelectedSource}
      />
    </div>
  )
}
