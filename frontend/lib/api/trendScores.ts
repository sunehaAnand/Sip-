import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export interface ApiTopicRanking {
  topic: string
  decayed_score: number
  item_count: number
  avg_velocity: number
  avg_engagement: number
  avg_political_relevance: number
  any_breaking: boolean
  any_ai_boosted: boolean
  dominant_category: string
  item_ids: string[]
  /** e.g. {"rss": 3, "news_api": 1} — which platforms fed this topic. */
  source_type_counts: Record<string, number>
}

export interface TopTopicsResponse {
  generated_at: string
  topics: ApiTopicRanking[]
}

export function useTopTrendTopics(n = 20) {
  return useQuery({
    queryKey: ['trend-scores', 'top-topics', n],
    queryFn: () => apiFetch<TopTopicsResponse>(`/trend-scores/top-topics?n=${n}`),
  })
}

export function useGenerateTrendScore() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (contentItemId: string) =>
      apiFetch(`/trend-scores/${contentItemId}/generate`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trend-scores'] })
    },
  })
}
