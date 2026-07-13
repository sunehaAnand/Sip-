import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type ApiScriptStage = 'outline' | 'draft1' | 'draft2' | 'review' | 'approval' | 'final' | 'locked'
export const SCRIPT_STAGE_ORDER: ApiScriptStage[] = ['outline', 'draft1', 'draft2', 'review', 'approval', 'final', 'locked']

export interface ApiScript {
  id: string
  show_brief_id: string
  stage: ApiScriptStage
  content: string
  diff: string | null
  version: number
  supersedes_id: string | null
  is_latest: boolean
  author: string
  created_at: string
  updated_at: string
}

export function useScriptVersions(briefId: string | null) {
  return useQuery({
    queryKey: ['scripts', briefId],
    queryFn: () => apiFetch<ApiScript[]>(`/show-briefs/${briefId}/scripts`),
    enabled: !!briefId,
  })
}

export function useCreateScript(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (content: string) =>
      apiFetch<ApiScript>(`/show-briefs/${briefId}/scripts`, { method: 'POST', body: JSON.stringify({ content }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['scripts', briefId] }),
  })
}

export function useAdvanceScript(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ content, stage }: { content: string; stage: ApiScriptStage }) =>
      apiFetch<ApiScript>(`/show-briefs/${briefId}/scripts/advance`, { method: 'POST', body: JSON.stringify({ content, stage }) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['scripts', briefId] }),
  })
}
