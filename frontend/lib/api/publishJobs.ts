import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type PublishJobStatus = 'queued' | 'scheduled' | 'publishing' | 'published' | 'failed' | 'cancelled'

export interface ApiPublishJob {
  id: string
  show_brief_id: string
  publish_target_id: string
  version_file_ref: string
  justification: string
  scheduled_at: string | null
  published_at: string | null
  status: PublishJobStatus
  external_ref: string | null
  retry_count: number
  last_error: string | null
  created_at: string
  updated_at: string
}

export function usePublishJobs(briefId: string | null) {
  return useQuery({
    queryKey: ['publish-jobs', briefId],
    queryFn: () => apiFetch<ApiPublishJob[]>(`/show-briefs/${briefId}/publish-jobs`),
    enabled: !!briefId,
  })
}

export function useCreatePublishJob(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { publish_target_id: string; version_file_ref: string; justification: string; scheduled_at?: string }) =>
      apiFetch<ApiPublishJob>(`/show-briefs/${briefId}/publish-jobs`, { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['publish-jobs', briefId] }),
  })
}

export function useCancelPublishJob(briefId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (jobId: string) => apiFetch<ApiPublishJob>(`/show-briefs/${briefId}/publish-jobs/${jobId}/cancel`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['publish-jobs', briefId] }),
  })
}
