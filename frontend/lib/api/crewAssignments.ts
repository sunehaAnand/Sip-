import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch, apiDownload } from './client'

export type ApiCrewRole = 'director' | 'producer' | 'camera_operator' | 'audio_engineer' | 'lighting_technician' | 'editor' | 'production_assistant'
export const CREW_ROLES: ApiCrewRole[] = ['director', 'producer', 'camera_operator', 'audio_engineer', 'lighting_technician', 'editor', 'production_assistant']

export interface ApiCrewAssignment {
  id: string
  show_brief_id: string
  crew_member_name: string
  crew_member_contact: string
  role: ApiCrewRole
  call_time: string
  wrap_time: string
  location: string
  notes: string | null
  confirmed: boolean
  created_by: string
  created_at: string
  updated_at: string
}

export interface CrewAssignmentInput {
  crew_member_name: string
  crew_member_contact: string
  role: ApiCrewRole
  call_time: string
  wrap_time: string
  location: string
  notes?: string
  confirmed?: boolean
}

export function useCrewAssignments(briefId: string | null) {
  return useQuery({
    queryKey: ['crew', briefId],
    queryFn: () => apiFetch<ApiCrewAssignment[]>(`/show-briefs/${briefId}/crew`),
    enabled: !!briefId,
  })
}

export function useCreateCrewAssignment(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CrewAssignmentInput) =>
      apiFetch<ApiCrewAssignment>(`/show-briefs/${briefId}/crew`, { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['crew', briefId] }),
  })
}

export function useUpdateCrewAssignment(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ assignmentId, ...input }: Partial<CrewAssignmentInput> & { assignmentId: string }) =>
      apiFetch<ApiCrewAssignment>(`/show-briefs/${briefId}/crew/${assignmentId}`, { method: 'PATCH', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['crew', briefId] }),
  })
}

export function useDeleteCrewAssignment(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (assignmentId: string) => apiFetch(`/show-briefs/${briefId}/crew/${assignmentId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['crew', briefId] }),
  })
}

export function downloadCallSheet(briefId: string): Promise<void> {
  return apiDownload(`/show-briefs/${briefId}/crew/call-sheet`, `call-sheet-${briefId.slice(0, 8)}.pdf`)
}
