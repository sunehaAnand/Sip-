import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export interface ApiShowFormatSegment {
  name: string
  duration_min: number
  description: string
}

export interface ApiShowFormat {
  id: string
  name: string
  purpose: string
  format_type: string
  ideal_duration_min: number
  ideal_duration_max: number
  guest_count_min: number
  guest_count_max: number
  best_for: string
  segments: ApiShowFormatSegment[]
  version: number
  supersedes_id: string | null
  active: boolean
  created_at: string
  updated_at: string
}

export interface ShowFormatWriteInput {
  name: string
  purpose: string
  format_type: string
  ideal_duration_min: number
  ideal_duration_max: number
  guest_count_min: number
  guest_count_max: number
  best_for: string
  segments: ApiShowFormatSegment[]
}

export function useShowFormats(activeOnly = true) {
  return useQuery({
    queryKey: ['show-formats', activeOnly],
    queryFn: () => apiFetch<ApiShowFormat[]>(`/show-formats?active_only=${activeOnly}`),
  })
}

export function useShowFormatHistory(formatId: string | null) {
  return useQuery({
    queryKey: ['show-formats', formatId, 'history'],
    queryFn: () => apiFetch<ApiShowFormat[]>(`/show-formats/${formatId}/history`),
    enabled: !!formatId,
  })
}

export function useCreateShowFormat() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: ShowFormatWriteInput) =>
      apiFetch<ApiShowFormat>('/show-formats', { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['show-formats'] }),
  })
}

export function useUpdateShowFormat() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ formatId, ...input }: Partial<ShowFormatWriteInput> & { formatId: string }) =>
      apiFetch<ApiShowFormat>(`/show-formats/${formatId}`, { method: 'PATCH', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['show-formats'] }),
  })
}

export function useDeactivateShowFormat() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (formatId: string) => apiFetch(`/show-formats/${formatId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['show-formats'] }),
  })
}

export interface FormatSuggestionResponse {
  format: ApiShowFormat
  justification: string
  confidence: number
}

export function useSuggestShowFormat() {
  return useMutation({
    mutationFn: (input: { topic: string; category: string; target_audience: string }) =>
      apiFetch<FormatSuggestionResponse>('/show-formats/suggest', {
        method: 'POST',
        body: JSON.stringify(input),
      }),
  })
}
