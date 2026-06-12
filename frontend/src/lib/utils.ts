import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`
}

export function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function generateId(): string {
  return Math.random().toString(36).slice(2, 11)
}

export function getFileIcon(filename: string): string {
  const ext = filename.split('.').pop()?.toLowerCase()
  if (ext === 'pdf') return '📄'
  if (ext === 'docx' || ext === 'doc') return '📝'
  return '📁'
}

export function getContentTypeBadge(type: string): { label: string; color: string } {
  switch (type) {
    case 'table': return { label: 'Table', color: 'bg-blue-500/20 text-blue-300 border-blue-500/30' }
    case 'image': return { label: 'Image', color: 'bg-purple-500/20 text-purple-300 border-purple-500/30' }
    default: return { label: 'Text', color: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' }
  }
}
