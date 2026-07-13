import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch, apiFetchForm, apiDownload } from './client'

export interface ApiResearchDoc {
  id: string
  show_brief_id: string
  title: string
  file_name: string
  content_type: string
  version: number
  supersedes_id: string | null
  is_latest: boolean
  uploaded_by: string
  created_at: string
  updated_at: string
}

export function useResearchDocs(briefId: string | null) {
  return useQuery({
    queryKey: ['research-docs', briefId],
    queryFn: () => apiFetch<ApiResearchDoc[]>(`/show-briefs/${briefId}/research-docs`),
    enabled: !!briefId,
  })
}

export function useUploadResearchDoc(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ title, file }: { title: string; file: File }) => {
      const form = new FormData()
      form.set('title', title)
      form.set('file', file)
      return apiFetchForm<ApiResearchDoc>(`/show-briefs/${briefId}/research-docs`, form)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['research-docs', briefId] }),
  })
}

export function useUploadResearchDocVersion(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ docId, file }: { docId: string; file: File }) => {
      const form = new FormData()
      form.set('file', file)
      return apiFetchForm<ApiResearchDoc>(`/show-briefs/${briefId}/research-docs/${docId}/versions`, form)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['research-docs', briefId] }),
  })
}

export function downloadResearchDoc(briefId: string, doc: ApiResearchDoc): Promise<void> {
  return apiDownload(`/show-briefs/${briefId}/research-docs/${doc.id}/download`, doc.file_name)
}
