import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type BroadcastGate = 'legal' | 'editorial' | 'management'
export const BROADCAST_GATE_ORDER: BroadcastGate[] = ['legal', 'editorial', 'management']

export type BroadcastApprovalStatus = 'pending' | 'cleared' | 'rejected'

export interface ApiBroadcastApproval {
  id: string
  show_brief_id: string
  gate: BroadcastGate
  checklist_snapshot: Record<string, unknown> | null
  cleared_by: string | null
  cleared_at: string | null
  status: BroadcastApprovalStatus
  escalated_at: string | null
  created_at: string
  updated_at: string
}

export function useBroadcastApprovals(briefId: string | null) {
  return useQuery({
    queryKey: ['broadcast-approvals', briefId],
    queryFn: () => apiFetch<ApiBroadcastApproval[]>(`/show-briefs/${briefId}/broadcast-approvals`),
    enabled: !!briefId,
  })
}

export function useStartBroadcastApproval() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (briefId: string) => apiFetch<ApiBroadcastApproval[]>(`/show-briefs/${briefId}/broadcast-approvals`, { method: 'POST' }),
    onSuccess: (_data, briefId) => queryClient.invalidateQueries({ queryKey: ['broadcast-approvals', briefId] }),
  })
}

export function useClearBroadcastGate() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ briefId, gate, checklistSnapshot }: { briefId: string; gate: BroadcastGate; checklistSnapshot?: Record<string, unknown> }) =>
      apiFetch<ApiBroadcastApproval>(`/show-briefs/${briefId}/broadcast-approvals/${gate}/clear`, {
        method: 'POST',
        body: JSON.stringify({ checklist_snapshot: checklistSnapshot ?? null }),
      }),
    onSuccess: (_data, vars) => queryClient.invalidateQueries({ queryKey: ['broadcast-approvals', vars.briefId] }),
  })
}

export function useRejectBroadcastGate() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ briefId, gate, checklistSnapshot }: { briefId: string; gate: BroadcastGate; checklistSnapshot?: Record<string, unknown> }) =>
      apiFetch<ApiBroadcastApproval>(`/show-briefs/${briefId}/broadcast-approvals/${gate}/reject`, {
        method: 'POST',
        body: JSON.stringify({ checklist_snapshot: checklistSnapshot ?? null }),
      }),
    onSuccess: (_data, vars) => queryClient.invalidateQueries({ queryKey: ['broadcast-approvals', vars.briefId] }),
  })
}
