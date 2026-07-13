import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type QCChecklistItem =
  | 'audio_levels' | 'color_grading' | 'caption_accuracy' | 'lower_thirds_accuracy'
  | 'brand_guidelines_compliance' | 'duration_compliance' | 'watermark_placement'
  | 'transition_smoothness' | 'export_format_compliance'

export const QC_ITEMS: QCChecklistItem[] = [
  'audio_levels', 'color_grading', 'caption_accuracy', 'lower_thirds_accuracy',
  'brand_guidelines_compliance', 'duration_compliance', 'watermark_placement',
  'transition_smoothness', 'export_format_compliance',
]

export type QCStatus = 'pending' | 'passed' | 'failed'

export interface QCChecklistEntry {
  passed: boolean | null
  signed_off_by: string | null
  signed_off_at: string | null
  notes: string | null
}

export interface ApiQCChecklist {
  id: string
  edit_version_id: string
  checklist: Record<QCChecklistItem, QCChecklistEntry>
  qc_score: number
  status: QCStatus
  created_at: string
  updated_at: string
}

export function useQCChecklist(briefId: string | null, versionId: string | null) {
  return useQuery({
    queryKey: ['qc-checklist', versionId],
    queryFn: async () => {
      try {
        return await apiFetch<ApiQCChecklist>(`/show-briefs/${briefId}/edit-versions/${versionId}/qc`)
      } catch (e) {
        if (e instanceof Error && 'status' in e && (e as { status: number }).status === 404) return null
        throw e
      }
    },
    enabled: !!briefId && !!versionId,
  })
}

export function useCreateQCChecklist(briefId: string, versionId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiFetch<ApiQCChecklist>(`/show-briefs/${briefId}/edit-versions/${versionId}/qc`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['qc-checklist', versionId] }),
  })
}

export function useSignOffQCItem(briefId: string, versionId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ item, passed, notes }: { item: QCChecklistItem; passed: boolean; notes?: string }) =>
      apiFetch<ApiQCChecklist>(`/show-briefs/${briefId}/edit-versions/${versionId}/qc/items/${item}/sign-off`, {
        method: 'POST',
        body: JSON.stringify({ passed, notes: notes ?? null }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['qc-checklist', versionId] }),
  })
}
