import { useMutation, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { SourceType } from './intelligenceSources'

export interface IngestionResult {
  created: number
}

// Only these 3 adapters are actually implemented on the backend — YouTube
// and manual sources have no ingestion endpoint at all (SourceType.YOUTUBE
// exists on the model but nothing consumes it yet).
const INGESTION_PATH: Partial<Record<SourceType, string>> = {
  rss: 'rss',
  news_api: 'news-api',
  x: 'x',
}

export function isIngestible(type: SourceType): boolean {
  return type in INGESTION_PATH
}

export function useTriggerIngestion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sourceId, sourceType }: { sourceId: string; sourceType: SourceType }) => {
      const path = INGESTION_PATH[sourceType]
      if (!path) {
        return Promise.reject(new Error(`No ingestion adapter for source type "${sourceType}" yet`))
      }
      return apiFetch<IngestionResult>(`/ingestion/${path}/${sourceId}`, { method: 'POST' })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-items'] })
    },
  })
}
