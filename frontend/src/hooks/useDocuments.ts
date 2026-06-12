import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchDocuments, uploadDocument, deleteDocument } from '../lib/api'

export function useDocuments() {
  return useQuery({
    queryKey: ['documents'],
    queryFn: fetchDocuments,
    refetchInterval: (query) => {
      // Poll every 3s while any doc is still processing
      const docs = query.state.data?.documents ?? []
      return docs.some((d) => d.status === 'processing') ? 3000 : false
    },
  })
}

export function useUploadDocument() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: uploadDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })
}

export function useDeleteDocument() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] })
    },
  })
}
