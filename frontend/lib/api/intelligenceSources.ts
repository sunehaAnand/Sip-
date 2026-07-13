import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type SourceType = 'x' | 'rss' | 'news_api' | 'youtube' | 'manual'

export interface IntelligenceSource {
  id: string
  name: string
  type: SourceType
  url: string | null
  language: string
  region: string
  reliability_grade: string
  active: boolean
  created_at: string
  updated_at: string
}

export interface IntelligenceSourceInput {
  name: string
  type: SourceType
  url?: string
  language: string
  region: string
  reliability_grade: string
  active?: boolean
}

export function useIntelligenceSources() {
  return useQuery({
    queryKey: ['intelligence-sources'],
    queryFn: () => apiFetch<IntelligenceSource[]>('/intelligence-sources'),
  })
}

export function useCreateIntelligenceSource() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: IntelligenceSourceInput) =>
      apiFetch<IntelligenceSource>('/intelligence-sources', { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['intelligence-sources'] }),
  })
}

export function useUpdateIntelligenceSource() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sourceId, ...input }: Partial<IntelligenceSourceInput> & { sourceId: string }) =>
      apiFetch<IntelligenceSource>(`/intelligence-sources/${sourceId}`, { method: 'PATCH', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['intelligence-sources'] }),
  })
}

export function useDeleteIntelligenceSource() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (sourceId: string) => apiFetch(`/intelligence-sources/${sourceId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['intelligence-sources'] }),
  })
}
