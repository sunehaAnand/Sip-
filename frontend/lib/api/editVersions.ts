import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch, apiFetchForm, apiDownload } from './client'

export type EditLevel = 'raw' | 'rough' | 'fine' | 'master'
export const EDIT_LEVEL_ORDER: EditLevel[] = ['raw', 'rough', 'fine', 'master']

export interface ApiEditVersion {
  id: string
  show_brief_id: string
  level: EditLevel
  file_name: string
  content_type: string
  diff_metadata: Record<string, unknown> | null
  version: number
  supersedes_id: string | null
  is_latest: boolean
  uploaded_by: string
  signed_off_by: string | null
  signed_off_at: string | null
  created_at: string
  updated_at: string
}

export function useEditVersions(briefId: string | null) {
  return useQuery({
    queryKey: ['edit-versions', briefId],
    queryFn: () => apiFetch<ApiEditVersion[]>(`/show-briefs/${briefId}/edit-versions`),
    enabled: !!briefId,
  })
}

export function useCreateEditVersion(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData()
      form.set('file', file)
      return apiFetchForm<ApiEditVersion>(`/show-briefs/${briefId}/edit-versions`, form)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['edit-versions', briefId] }),
  })
}

export function useAdvanceEditVersion(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ level, file, diffMetadata }: { level: EditLevel; file: File; diffMetadata?: string }) => {
      const form = new FormData()
      form.set('level', level)
      if (diffMetadata) form.set('diff_metadata', diffMetadata)
      form.set('file', file)
      return apiFetchForm<ApiEditVersion>(`/show-briefs/${briefId}/edit-versions/advance`, form)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['edit-versions', briefId] }),
  })
}

export function useSignOffEditVersion(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (versionId: string) => apiFetch<ApiEditVersion>(`/show-briefs/${briefId}/edit-versions/${versionId}/sign-off`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['edit-versions', briefId] }),
  })
}

export function downloadEditVersion(briefId: string, version: ApiEditVersion): Promise<void> {
  return apiDownload(`/show-briefs/${briefId}/edit-versions/${version.id}/download`, version.file_name)
}
