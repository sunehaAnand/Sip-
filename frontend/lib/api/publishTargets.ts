import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type Platform =
  | 'youtube' | 'instagram' | 'facebook' | 'x' | 'linkedin' | 'spotify'
  | 'whatsapp_channel' | 'telegram' | 'threads' | 'sharechat' | 'website'

export const PLATFORMS: Platform[] = [
  'youtube', 'instagram', 'facebook', 'x', 'linkedin', 'spotify',
  'whatsapp_channel', 'telegram', 'threads', 'sharechat', 'website',
]

export interface ApiPublishTarget {
  id: string
  name: string
  platform: Platform
  account_identifier: string
  credential_vault_ref: string
  active: boolean
}

export interface PublishTargetInput {
  name: string
  platform: Platform
  account_identifier: string
  credential_vault_ref: string
  active?: boolean
}

export function usePublishTargets() {
  return useQuery({
    queryKey: ['publish-targets'],
    queryFn: () => apiFetch<ApiPublishTarget[]>('/publish-targets'),
  })
}

export function useCreatePublishTarget() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: PublishTargetInput) => apiFetch<ApiPublishTarget>('/publish-targets', { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['publish-targets'] }),
  })
}

export function useUpdatePublishTarget() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ targetId, ...input }: Partial<PublishTargetInput> & { targetId: string }) =>
      apiFetch<ApiPublishTarget>(`/publish-targets/${targetId}`, { method: 'PATCH', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['publish-targets'] }),
  })
}

export function useDeletePublishTarget() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (targetId: string) => apiFetch(`/publish-targets/${targetId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['publish-targets'] }),
  })
}
