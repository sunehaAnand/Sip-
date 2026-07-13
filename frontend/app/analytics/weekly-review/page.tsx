'use client'

import { useState } from 'react'
import { TrendingUp, AlertTriangle, Sparkles, Tag } from 'lucide-react'
import {
  useWeeklyAnalyticsReports, usePerformanceInsights,
} from '@/lib/api/analytics'
import { formatFullDate } from '@/lib/dataBank'

/* Dropped from the old mock — no backend source for any of it: daily reach
   line chart (report is a flat weekly aggregate, no daily breakdown),
   week-on-week metric deltas, guest ratings, and the format-benchmark radar
   chart. WeeklyAnalyticsReport is exactly top_shows/top_topics/
   underperformers + generated_at — nothing else. The AI narrative panel is
   real, but it's per-brief-per-week (GET performance-insights), not a
   report-wide field, so it's a secondary "pick a show" panel here rather
   than a report-level summary. */

function InsightsPanel({ briefId, weekStart, title }: { briefId: string; weekStart: string; title: string }) {
  const { data, isLoading, error } = usePerformanceInsights(briefId, weekStart)
  if (isLoading) return <p className="text-[11px] text-slate-400">Generating AI insights…</p>
  if (error) return <p className="text-[11px] text-red-600">{(error as Error).message}</p>
  if (!data) return null
  return (
    <div className="border border-indigo-200 bg-indigo-50/50 rounded-xl p-4 flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
        <span className="text-[11px] font-bold text-indigo-800">AI Insights — {title}</span>
        <span className="text-[9px] text-indigo-400">{data.confidence}% confidence</span>
      </div>
      <p className="text-[11px] text-slate-700 leading-relaxed">{data.narrative}</p>
      <ul className="flex flex-col gap-1">
        {data.recommendations.map((r, i) => (
          <li key={i} className="text-[10px] text-indigo-700 flex items-start gap-1.5"><span>•</span> {r}</li>
        ))}
      </ul>
    </div>
  )
}

export default function WeeklyReviewPage() {
  const { data: reports, isLoading, error } = useWeeklyAnalyticsReports()
  const [selectedWeek, setSelectedWeek] = useState<string | null>(null)
  const [insightsBrief, setInsightsBrief] = useState<{ id: string; title: string } | null>(null)

  const sortedReports = [...(reports ?? [])].sort((a, b) => b.week_start_date.localeCompare(a.week_start_date))
  const report = sortedReports.find(r => r.week_start_date === selectedWeek) ?? sortedReports[0]

  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-4">
      <div className="max-w-4xl mx-auto flex flex-col gap-4">
        <div className="bg-white border border-slate-200 rounded-xl px-5 py-3 flex items-center justify-between">
          <div>
            <h1 className="text-[15px] font-bold text-slate-900">Weekly Analytics Review</h1>
            <p className="text-[10px] text-slate-400 mt-0.5">M13 — generated weekly performance reports.</p>
          </div>
          {sortedReports.length > 0 && (
            <select value={report?.week_start_date ?? ''} onChange={e => setSelectedWeek(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
              {sortedReports.map(r => <option key={r.week_start_date} value={r.week_start_date}>Week of {r.week_start_date}</option>)}
            </select>
          )}
        </div>

        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 py-6 text-center">{(error as Error).message}</p>}
        {!isLoading && !error && sortedReports.length === 0 && (
          <p className="text-[11px] text-slate-400 py-10 text-center">No weekly analytics reports generated yet.</p>
        )}

        {report && (
          <>
            <p className="text-[9px] text-slate-400">Generated {formatFullDate(new Date(report.generated_at).getTime())}</p>

            <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-200 flex items-center gap-1.5">
                <TrendingUp className="w-3.5 h-3.5 text-green-600" /> <span className="text-[13px] font-bold text-slate-800">Top Shows</span>
              </div>
              <div className="divide-y divide-slate-100">
                {report.top_shows.map((s, i) => (
                  <div key={i} className="flex items-center justify-between px-4 py-2.5">
                    <div>
                      <p className="text-[11px] font-semibold text-slate-800">{s.title}</p>
                      <p className="text-[9px] text-slate-400">{s.topic}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-[11px] font-bold text-slate-700">{s.total_reach.toLocaleString()} reach</span>
                      <button onClick={() => setInsightsBrief({ id: s.show_brief_id, title: s.title })}
                        className="text-[9px] font-semibold text-indigo-600 border border-indigo-200 rounded px-2 py-1 hover:bg-indigo-50">
                        AI Insights
                      </button>
                    </div>
                  </div>
                ))}
                {report.top_shows.length === 0 && <p className="text-[10px] text-slate-400 px-4 py-3">No shows this week.</p>}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-200 flex items-center gap-1.5">
                <Tag className="w-3.5 h-3.5 text-blue-500" /> <span className="text-[13px] font-bold text-slate-800">Top Topics</span>
              </div>
              <div className="flex flex-wrap gap-2 p-4">
                {report.top_topics.map((t, i) => (
                  <span key={i} className="text-[10px] font-semibold text-blue-700 bg-blue-50 border border-blue-200 rounded-full px-3 py-1">{t.topic} · {t.total_reach.toLocaleString()}</span>
                ))}
                {report.top_topics.length === 0 && <p className="text-[10px] text-slate-400">No topics this week.</p>}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-200 flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5 text-amber-500" /> <span className="text-[13px] font-bold text-slate-800">Needs Attention</span>
              </div>
              <div className="divide-y divide-slate-100">
                {report.underperformers.map((u, i) => (
                  <div key={i} className="flex items-center justify-between px-4 py-2.5">
                    <p className="text-[11px] font-semibold text-slate-800">{u.title}</p>
                    <p className="text-[10px] text-amber-600">{u.total_reach.toLocaleString()} vs avg {u.average_reach.toLocaleString()}</p>
                  </div>
                ))}
                {report.underperformers.length === 0 && <p className="text-[10px] text-slate-400 px-4 py-3">No underperformers flagged this week.</p>}
              </div>
            </div>

            {insightsBrief && <InsightsPanel briefId={insightsBrief.id} weekStart={report.week_start_date} title={insightsBrief.title} />}
          </>
        )}
      </div>
    </div>
  )
}
