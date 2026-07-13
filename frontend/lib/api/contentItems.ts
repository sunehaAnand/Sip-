import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type ApiSourceType = 'x' | 'rss' | 'news_api' | 'youtube' | 'manual'
export type ApiSentiment = 'positive' | 'neutral' | 'negative'
export type FactCheckStatus = 'pending' | 'verified' | 'flagged' | 'rejected'

export interface ApiContentItem {
  id: string
  source_id: string
  title: string | null
  body: string
  published_at: string
  ingested_at: string
  fact_check_status: FactCheckStatus
  category: string | null
  topic: string | null
  keywords: string[] | null
  sentiment: ApiSentiment | null
  relevance_score: number | null
  source_name: string | null
  source_type: ApiSourceType | null
  source_url: string | null
}

export interface ContentItemSearchResponse {
  items: ApiContentItem[]
  next_cursor: string | null
}

export interface ContentItemSearchParams {
  q?: string
  category?: string
  topic?: string
  source_id?: string
  limit?: number
  /** Round-robin across source types instead of pure recency, so one
   * high-volume/fresh type can't crowd every other type off the page.
   * Cannot be combined with source_id (backend rejects that combination). */
  mix_sources?: boolean
}

function searchQueryString(params: ContentItemSearchParams): string {
  const usp = new URLSearchParams()
  if (params.q) usp.set('q', params.q)
  if (params.category) usp.set('category', params.category)
  if (params.topic) usp.set('topic', params.topic)
  if (params.source_id) usp.set('source_id', params.source_id)
  if (params.mix_sources) usp.set('mix_sources', 'true')
  usp.set('limit', String(params.limit ?? 100))
  return usp.toString()
}

export function useContentItems(params: ContentItemSearchParams = {}) {
  return useQuery({
    queryKey: ['content-items', params],
    queryFn: () =>
      apiFetch<ContentItemSearchResponse>(`/content-items?${searchQueryString(params)}`),
  })
}

export interface OverrideContentItemInput {
  contentItemId: string
  category?: string
  relevance_score?: number
}

export function useOverrideContentItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ contentItemId, ...body }: OverrideContentItemInput) =>
      apiFetch<ApiContentItem>(`/content-items/${contentItemId}/overrides`, {
        method: 'PATCH',
        body: JSON.stringify(body),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-items'] })
    },
  })
}

export function useUpdateFactCheckStatus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ contentItemId, status }: { contentItemId: string; status: FactCheckStatus }) =>
      apiFetch<ApiContentItem>(`/content-items/${contentItemId}/fact-check`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-items'] })
    },
  })
}

export function useClassifyContentItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (contentItemId: string) =>
      apiFetch(`/content-items/${contentItemId}/classification`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-items'] })
    },
  })
}

/** M02 topic tagging — required before M03 trend scoring can run for an
 * item. Deterministic (no AI call), so it works with no Anthropic billing. */
export interface ContentTagInput {
  topic: string
  category: string
  keywords: string[]
  sentiment: ApiSentiment
  target_audience: string
  complexity: string
  evergreen_score: number
  show_suitability_score: number
}

export function useUpsertContentTag() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ contentItemId, ...input }: ContentTagInput & { contentItemId: string }) =>
      apiFetch(`/content-items/${contentItemId}/tags`, { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-items'] })
    },
  })
}
