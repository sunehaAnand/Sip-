'use client'

import { useState } from 'react'
import { BarChart2, ExternalLink, Send } from 'lucide-react'
import { useShowBriefs } from '@/lib/api/showBriefs'
import { usePublishJobs } from '@/lib/api/publishJobs'
import { usePublishTargets } from '@/lib/api/publishTargets'
import { useLatestAnalyticsSnapshot, useMetabaseEmbedUrl } from '@/lib/api/analytics'
import { formatFullDate } from '@/lib/dataBank'

/* AnalyticsSnapshot is scoped to one PublishJob (one platform post), not
   one "episode" — a brief with jobs on 3 platforms has up to 3 snapshots.
   The old mock's per-episode single-row metrics (with a platform
   breakdown table folded in) map to: brief -> its publish jobs -> each
   job's latest snapshot. Dropped entirely (no backend source): likes,
   guest rating, trend arrows, AI insight text per episode (that exists
   only as the week-scoped narrative on the Weekly Review page). */

function JobSnapshotRow({ briefId, jobId, targetName, platform }: { briefId: string; jobId: string; targetName: string; platform: string }) {
  const { data: snapshot, isLoading } = useLatestAnalyticsSnapshot(briefId, jobId)

  if (isLoading) return <p className="text-[10px] text-slate-400 px-3 py-2">Loading…</p>
  if (!snapshot) return (
    <div className="flex items-center justify-between px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg">
      <span className="text-[10px] text-slate-500">{targetName} ({platform})</span>
      <span className="text-[9px] text-slate-400">No analytics snapshot yet</span>
    </div>
  )

  return (
    <div className="border border-slate-200 rounded-lg px-3 py-2.5">
      <div className="flex items-center justify-between mb-1.5">
        <span className="text-[11px] font-semibold text-slate-800">{targetName} <span className="text-slate-400 font-normal">({platform})</span></span>
        <span className="text-[9px] text-slate-400">as of {formatFullDate(new Date(snapshot.captured_at).getTime())}</span>
      </div>
      <div className="grid grid-cols-4 gap-2 text-center">
        {[
          ['Reach', snapshot.reach.toLocaleString()],
          ['Watch %', `${snapshot.watch_time_pct.toFixed(1)}%`],
          ['Retention', `${snapshot.retention_rate.toFixed(1)}%`],
          ['CTR', `${snapshot.ctr.toFixed(2)}%`],
          ['Shares', snapshot.shares.toLocaleString()],
          ['Comments', snapshot.comments.toLocaleString()],
          ['New Followers', snapshot.new_followers.toLocaleString()],
        ].map(([label, val]) => (
          <div key={label} className="bg-slate-50 rounded px-1.5 py-1.5">
            <p className="text-[12px] font-bold text-slate-800">{val}</p>
            <p className="text-[8px] text-slate-400">{label}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

function BriefPerformance({ briefId, title }: { briefId: string; title: string }) {
  const { data: jobs, isLoading, error } = usePublishJobs(briefId)
  const { data: targets } = usePublishTargets()
  const embedQuery = useMetabaseEmbedUrl(briefId)

  const publishedJobs = (jobs ?? []).filter(j => j.status === 'published' || j.status === 'publishing')

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-2.5">
      <div className="flex items-center justify-between">
        <h3 className="text-[13px] font-bold text-slate-900">{title}</h3>
        <button onClick={() => embedQuery.refetch()} disabled={embedQuery.isFetching}
          className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50 disabled:opacity-40">
          <ExternalLink className="w-3 h-3" /> {embedQuery.isFetching ? 'Loading…' : 'Open in Metabase'}
        </button>
      </div>
      {embedQuery.data && (
        <a href={embedQuery.data.embed_url} target="_blank" rel="noopener noreferrer" className="text-[10px] text-indigo-600 hover:underline break-all">
          {embedQuery.data.embed_url}
        </a>
      )}
      {embedQuery.error && <p className="text-[9px] text-red-600">{(embedQuery.error as Error).message}</p>}

      {isLoading && <p className="text-[11px] text-slate-400">Loading publish jobs…</p>}
      {error && <p className="text-[11px] text-red-600">{(error as Error).message}</p>}
      <div className="flex flex-col gap-1.5">
        {publishedJobs.map(job => {
          const target = targets?.find(t => t.id === job.publish_target_id)
          return <JobSnapshotRow key={job.id} briefId={briefId} jobId={job.id} targetName={target?.name ?? job.publish_target_id.slice(0, 8)} platform={target?.platform ?? '?'} />
        })}
        {!isLoading && !error && publishedJobs.length === 0 && (
          <p className="text-[10px] text-slate-400 flex items-center gap-1.5 py-2"><Send className="w-3 h-3" /> No published/publishing jobs for this brief yet.</p>
        )}
      </div>
    </div>
  )
}

export default function ShowPerformancePage() {
  const { data: briefs, isLoading, error } = useShowBriefs({ status_filter: 'approved', limit: 15 })

  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-4">
      <div className="max-w-4xl mx-auto flex flex-col gap-4">
        <div className="bg-white border border-slate-200 rounded-xl px-5 py-3 flex items-center gap-2">
          <BarChart2 className="w-4 h-4 text-slate-500" />
          <div>
            <h1 className="text-[15px] font-bold text-slate-900">Show Performance</h1>
            <p className="text-[10px] text-slate-400 mt-0.5">M13 — per-platform analytics snapshots for published episodes.</p>
          </div>
        </div>

        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 py-6 text-center">{(error as Error).message}</p>}
        {briefs?.map(b => <BriefPerformance key={b.id} briefId={b.id} title={`${b.title} — ${b.topic}`} />)}
        {briefs?.length === 0 && <p className="text-[11px] text-slate-400 py-10 text-center">No approved briefs available.</p>}
      </div>
    </div>
  )
}
