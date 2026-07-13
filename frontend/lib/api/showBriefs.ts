import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type ApiShowBriefStatus = 'draft' | 'pending_approval' | 'approved' | 'rejected'
export type ApiApprovalStage = 'content' | 'editorial' | 'management'
export type ApiApprovalStatus = 'pending' | 'approved' | 'rejected'

export interface ApiShowBriefSegment {
  name: string
  duration_min: number
  description: string
}

export interface ApiShowBrief {
  id: string
  content_item_id: string
  format_id: string
  title: string
  topic: string
  angle: string
  why_selected: string
  why_now: string
  why_important: string
  what_impact: string
  what_awareness: string
  audience_profile: string
  episode_number: number
  segments: ApiShowBriefSegment[] | null
  status: ApiShowBriefStatus
  created_by: string
  created_at: string
  updated_at: string
}

export interface ShowBriefWriteInput {
  content_item_id: string
  format_id: string
  title: string
  topic: string
  angle: string
  why_selected: string
  why_now: string
  why_important: string
  what_impact: string
  what_awareness: string
  audience_profile: string
  episode_number: number
  segments?: ApiShowBriefSegment[]
}

export function useShowBriefs(params: { status_filter?: ApiShowBriefStatus; content_item_id?: string; limit?: number } = {}) {
  const usp = new URLSearchParams()
  if (params.status_filter) usp.set('status_filter', params.status_filter)
  if (params.content_item_id) usp.set('content_item_id', params.content_item_id)
  usp.set('limit', String(params.limit ?? 100))
  return useQuery({
    queryKey: ['show-briefs', params],
    queryFn: () => apiFetch<ApiShowBrief[]>(`/show-briefs?${usp.toString()}`),
  })
}

export function useCreateShowBrief() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: ShowBriefWriteInput) =>
      apiFetch<ApiShowBrief>('/show-briefs', { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['show-briefs'] }),
  })
}

export function useUpdateShowBrief() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ briefId, ...input }: Partial<ShowBriefWriteInput> & { briefId: string }) =>
      apiFetch<ApiShowBrief>(`/show-briefs/${briefId}`, { method: 'PATCH', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['show-briefs'] }),
  })
}

export function useSubmitShowBrief() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (briefId: string) => apiFetch<ApiShowBrief>(`/show-briefs/${briefId}/submit`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['show-briefs'] }),
  })
}

export interface BriefDraftResponse {
  title: string
  why_selected: string
  why_now: string
  why_important: string
  what_impact: string
  what_awareness: string
  audience_profile: string
  segments: ApiShowBriefSegment[]
  confidence: number
}

export function useGenerateBriefDraft() {
  return useMutation({
    mutationFn: (input: { content_item_id: string; format_id: string; angle: string }) =>
      apiFetch<BriefDraftResponse>('/show-briefs/draft', { method: 'POST', body: JSON.stringify(input) }),
  })
}

export interface ApiShowApproval {
  id: string
  show_brief_id: string
  stage: ApiApprovalStage
  checklist_snapshot: Record<string, unknown> | null
  approved_by: string | null
  approved_at: string | null
  status: ApiApprovalStatus
  created_at: string
  updated_at: string
}

export function useShowBriefApprovals(briefId: string | null) {
  return useQuery({
    queryKey: ['show-briefs', briefId, 'approvals'],
    queryFn: () => apiFetch<ApiShowApproval[]>(`/show-briefs/${briefId}/approvals`),
    enabled: !!briefId,
  })
}

export function useApproveStage() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ briefId, stage, checklistSnapshot }: { briefId: string; stage: ApiApprovalStage; checklistSnapshot?: Record<string, unknown> }) =>
      apiFetch<ApiShowApproval>(`/show-briefs/${briefId}/approvals/${stage}/approve`, {
        method: 'POST',
        body: JSON.stringify({ checklist_snapshot: checklistSnapshot ?? null }),
      }),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ['show-briefs'] })
      queryClient.invalidateQueries({ queryKey: ['show-briefs', vars.briefId, 'approvals'] })
    },
  })
}

export function useRejectStage() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ briefId, stage, checklistSnapshot }: { briefId: string; stage: ApiApprovalStage; checklistSnapshot?: Record<string, unknown> }) =>
      apiFetch<ApiShowApproval>(`/show-briefs/${briefId}/approvals/${stage}/reject`, {
        method: 'POST',
        body: JSON.stringify({ checklist_snapshot: checklistSnapshot ?? null }),
      }),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ['show-briefs'] })
      queryClient.invalidateQueries({ queryKey: ['show-briefs', vars.briefId, 'approvals'] })
    },
  })
}
