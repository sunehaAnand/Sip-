'use client'

import { Rss, Twitter, Newspaper, Youtube } from 'lucide-react'
import { useContentItems, type ApiSourceType } from '@/lib/api/contentItems'
import { formatTimestamp } from '@/lib/utils'

const SOURCE_ICON: Record<ApiSourceType, React.ReactNode> = {
  x: <Twitter className="w-3 h-3" />,
  rss: <Rss className="w-3 h-3" />,
  news_api: <Newspaper className="w-3 h-3" />,
  youtube: <Youtube className="w-3 h-3" />,
  manual: <Rss className="w-3 h-3" />,
}

/** Real latest items ingested into the Data Bank (M01/M02) — replaces the old
 * hardcoded "AI insight" cards, which had no backend source at all. */
export default function IntelligentInsights() {
  const { data, isLoading, error } = useContentItems({ limit: 10 })
  const items = data?.items ?? []

  return (
    <div className="bg-white border border-slate-200 rounded-xl flex flex-col h-full shadow-sm">
      <div className="flex items-center justify-between px-3.5 py-2.5 border-b border-slate-100 shrink-0">
        <div className="flex items-center gap-1.5">
          <Rss className="w-3.5 h-3.5 text-amber-500" />
          <span className="text-[12px] font-semibold text-slate-900">Latest Intelligence</span>
        </div>
        <span className="text-[9px] font-bold bg-slate-100 text-slate-600 border border-slate-200 rounded px-1.5 py-0.5">real</span>
      </div>

      <div className="flex-1 overflow-y-auto p-2.5 flex flex-col gap-2">
        {isLoading && <div className="flex items-center justify-center h-32 text-slate-400 text-[11px]">Loading…</div>}
        {error && <div className="flex items-center justify-center h-32 text-red-500 text-[11px] text-center px-2">{(error as Error).message}</div>}
        {!isLoading && !error && items.length === 0 && (
          <div className="flex items-center justify-center h-32 text-slate-400 text-[11px]">No content items yet.</div>
        )}
        {!isLoading && !error && items.map((item, i) => (
          <div
            key={item.id}
            className="bg-slate-50 border border-slate-200 rounded-lg p-2.5 flex flex-col gap-1.5 animate-fade-in-up"
            style={{ animationDelay: `${i * 40}ms` }}
          >
            <div className="flex items-start gap-1.5">
              <span className="shrink-0 mt-0.5 text-slate-400">{item.source_type ? SOURCE_ICON[item.source_type] : <Rss className="w-3 h-3" />}</span>
              <div className="flex-1 min-w-0">
                <p className="text-[11px] font-semibold text-slate-900 leading-snug line-clamp-2">{item.title ?? item.body.slice(0, 80)}</p>
                <p className="text-[9px] text-slate-400 mt-1">
                  {item.source_name ?? 'Unknown source'} · {formatTimestamp(item.published_at)}
                  {item.category && <> · {item.category}</>}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
