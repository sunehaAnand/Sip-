import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type GoNoGoItem =
  | 'crew_confirmed' | 'equipment_ready' | 'script_locked' | 'guest_confirmed' | 'location_secured'
  | 'power_connectivity_verified' | 'av_equipment_tested' | 'lighting_verified' | 'legal_clearance' | 'safety_check'

export const GO_NO_GO_ITEMS: GoNoGoItem[] = [
  'crew_confirmed', 'equipment_ready', 'script_locked', 'guest_confirmed', 'location_secured',
  'power_connectivity_verified', 'av_equipment_tested', 'lighting_verified', 'legal_clearance', 'safety_check',
]

export type GoNoGoStatus = 'pending' | 'go' | 'no_go'

export interface GoNoGoChecklistEntry {
  passed: boolean | null
  signed_off_by: string | null
  signed_off_at: string | null
  notes: string | null
}

export interface ApiGoNoGoCheck {
  id: string
  show_brief_id: string
  checklist: Record<GoNoGoItem, GoNoGoChecklistEntry>
  status: GoNoGoStatus
  created_at: string
  updated_at: string
}

export function useGoNoGoCheck(briefId: string | null) {
  return useQuery({
    queryKey: ['go-no-go', briefId],
    queryFn: async () => {
      try {
        return await apiFetch<ApiGoNoGoCheck>(`/show-briefs/${briefId}/go-no-go`)
      } catch (e) {
        // 404 just means no check created yet — treat as "none", not an error.
        if (e instanceof Error && 'status' in e && (e as { status: number }).status === 404) return null
        throw e
      }
    },
    enabled: !!briefId,
  })
}

export function useCreateGoNoGoCheck(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiFetch<ApiGoNoGoCheck>(`/show-briefs/${briefId}/go-no-go`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['go-no-go', briefId] }),
  })
}

export function useSignOffGoNoGoItem(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ item, passed, notes }: { item: GoNoGoItem; passed: boolean; notes?: string }) =>
      apiFetch<ApiGoNoGoCheck>(`/show-briefs/${briefId}/go-no-go/items/${item}/sign-off`, {
        method: 'POST',
        body: JSON.stringify({ passed, notes: notes ?? null }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['go-no-go', briefId] }),
  })
}
