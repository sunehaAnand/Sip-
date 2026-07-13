import { useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'

export interface ApiWeeklyAnalyticsReport {
  id: string
  week_start_date: string
  top_shows: { show_brief_id: string; title: string; topic: string; total_reach: number }[]
  top_topics: { topic: string; total_reach: number }[]
  underperformers: { show_brief_id: string; title: string; total_reach: number; average_reach: number }[]
  generated_at: string
}

export function useWeeklyAnalyticsReports() {
  return useQuery({
    queryKey: ['weekly-analytics-reports'],
    queryFn: () => apiFetch<ApiWeeklyAnalyticsReport[]>('/analytics/weekly-reports'),
  })
}

export function useWeeklyAnalyticsReport(weekStartDate: string | null) {
  return useQuery({
    queryKey: ['weekly-analytics-reports', weekStartDate],
    queryFn: () => apiFetch<ApiWeeklyAnalyticsReport>(`/analytics/weekly-reports/${weekStartDate}`),
    enabled: !!weekStartDate,
  })
}

export interface ApiAnalyticsSnapshot {
  id: string
  publish_job_id: string
  reach: number
  watch_time_pct: number
  retention_rate: number
  shares: number
  comments: number
  ctr: number
  new_followers: number
  captured_at: string
  created_at: string
}

export function useLatestAnalyticsSnapshot(briefId: string | null, jobId: string | null) {
  return useQuery({
    queryKey: ['analytics-snapshot', jobId],
    queryFn: async () => {
      try {
        return await apiFetch<ApiAnalyticsSnapshot>(`/show-briefs/${briefId}/publish-jobs/${jobId}/analytics-snapshots/latest`)
      } catch (e) {
        if (e instanceof Error && 'status' in e && (e as { status: number }).status === 404) return null
        throw e
      }
    },
    enabled: !!briefId && !!jobId,
  })
}

export interface PerformanceInsights {
  narrative: string
  recommendations: string[]
  confidence: number
}

export function usePerformanceInsights(briefId: string | null, weekStart: string | null) {
  return useQuery({
    queryKey: ['performance-insights', briefId, weekStart],
    queryFn: () => apiFetch<PerformanceInsights>(`/show-briefs/${briefId}/performance-insights?week_start=${weekStart}`),
    enabled: !!briefId && !!weekStart,
  })
}

export interface MetabaseEmbed {
  embed_url: string
  expires_at: string
}

export function useMetabaseEmbedUrl(briefId: string | null) {
  return useQuery({
    queryKey: ['metabase-embed', briefId],
    queryFn: () => apiFetch<MetabaseEmbed>(`/show-briefs/${briefId}/analytics/embed-url`),
    enabled: false, // fetched on demand via refetch(), not on mount — avoids firing for every brief in a list
  })
}
