import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type PostingJustification =
  | 'breaking_news' | 'trending_topic' | 'evergreen_content'
  | 'scheduled_feature' | 'audience_engagement' | 'competitive_response'

export const POSTING_JUSTIFICATIONS: PostingJustification[] = [
  'breaking_news', 'trending_topic', 'evergreen_content',
  'scheduled_feature', 'audience_engagement', 'competitive_response',
]

export type PostingDecisionStatus = 'approved' | 'pending_override' | 'override_approved' | 'override_rejected'

export interface ApiPostingDecision {
  id: string
  show_brief_id: string
  publish_target_id: string
  justification: PostingJustification
  reason: string
  planned_post_time: string
  is_override: boolean
  status: PostingDecisionStatus
  decided_by: string
  override_reviewed_by: string | null
  override_reviewed_at: string | null
  created_at: string
  updated_at: string
}

export function usePostingDecisions(briefId: string | null) {
  return useQuery({
    queryKey: ['posting-decisions', briefId],
    queryFn: () => apiFetch<ApiPostingDecision[]>(`/show-briefs/${briefId}/posting-decisions`),
    enabled: !!briefId,
  })
}

export function useCreatePostingDecision(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { publish_target_id: string; justification: PostingJustification; reason: string; planned_post_time: string; is_override?: boolean }) =>
      apiFetch<ApiPostingDecision>(`/show-briefs/${briefId}/posting-decisions`, { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['posting-decisions', briefId] }),
  })
}

export function useApproveOverride(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (decisionId: string) => apiFetch<ApiPostingDecision>(`/show-briefs/${briefId}/posting-decisions/${decisionId}/override/approve`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['posting-decisions', briefId] }),
  })
}

export function useRejectOverride(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (decisionId: string) => apiFetch<ApiPostingDecision>(`/show-briefs/${briefId}/posting-decisions/${decisionId}/override/reject`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['posting-decisions', briefId] }),
  })
}
