'use client'

import { useState } from 'react'
import { Trash2, Send } from 'lucide-react'
import { useShowBriefs } from '@/lib/api/showBriefs'
import { usePublishTargets } from '@/lib/api/publishTargets'
import { usePublishJobs, useCreatePublishJob, useCancelPublishJob, type PublishJobStatus } from '@/lib/api/publishJobs'
import { formatFullDate } from '@/lib/dataBank'

/* Shared by /platform/publishing-queue, /platform/schedule, and
   /broadcast/schedule — all three were separate hardcoded mocks over what
   is, on the real backend, the same single resource (PublishJob, scoped to
   one show_brief_id at a time, no cross-brief queue endpoint). Rather than
   fake three different data sources, they share this component; only the
   heading/description differs per route. */

const STATUS_STYLE: Record<PublishJobStatus, string> = {
  queued: 'bg-slate-100 text-slate-600 border-slate-200',
  scheduled: 'bg-blue-50 text-blue-700 border-blue-200',
  publishing: 'bg-amber-50 text-amber-700 border-amber-200',
  published: 'bg-green-50 text-green-700 border-green-200',
  failed: 'bg-red-50 text-red-600 border-red-200',
  cancelled: 'bg-slate-100 text-slate-400 border-slate-200',
}

function BriefPublishJobs({ briefId, briefTitle }: { briefId: string; briefTitle: string }) {
  const { data: targets } = usePublishTargets()
  const { data: jobs, isLoading, error } = usePublishJobs(briefId)
  const createMutation = useCreatePublishJob(briefId)
  const cancelMutation = useCancelPublishJob(briefId)
  const [showNew, setShowNew] = useState(false)
  const [targetId, setTargetId] = useState('')
  const [versionRef, setVersionRef] = useState('')
  const [justification, setJustification] = useState('')
  const [scheduledAt, setScheduledAt] = useState('')

  const handleCreate = () => {
    if (!targetId || !versionRef.trim() || !justification.trim()) return
    createMutation.mutate(
      { publish_target_id: targetId, version_file_ref: versionRef, justification, scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : undefined },
      { onSuccess: () => { setShowNew(false); setTargetId(''); setVersionRef(''); setJustification(''); setScheduledAt('') } }
    )
  }

  if (isLoading) return <div className="bg-white border border-slate-200 rounded-xl p-4 text-[11px] text-slate-400">Loading…</div>
  if (error) return <div className="bg-white border border-slate-200 rounded-xl p-4 text-[11px] text-red-600">{(error as Error).message}</div>

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-2.5">
      <div className="flex items-center justify-between">
        <h3 className="text-[13px] font-bold text-slate-900">{briefTitle}</h3>
        <button onClick={() => setShowNew(s => !s)} className="text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
          {showNew ? 'Cancel' : '+ New Publish Job'}
        </button>
      </div>

      {showNew && (
        <div className="border border-slate-200 rounded-lg p-3 flex flex-col gap-2 bg-slate-50">
          <select value={targetId} onChange={e => setTargetId(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
            <option value="">Select platform target…</option>
            {targets?.map(t => <option key={t.id} value={t.id}>{t.name} ({t.platform})</option>)}
          </select>
          <input value={versionRef} onChange={e => setVersionRef(e.target.value)} placeholder="Version file reference…" className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <input value={justification} onChange={e => setJustification(e.target.value)} placeholder="Justification…" className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <input type="datetime-local" value={scheduledAt} onChange={e => setScheduledAt(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <button onClick={handleCreate} disabled={createMutation.isPending} className="self-start text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
            {createMutation.isPending ? 'Creating…' : 'Create Publish Job'}
          </button>
          {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}
        </div>
      )}

      <div className="flex flex-col gap-1.5">
        {jobs?.map(job => {
          const target = targets?.find(t => t.id === job.publish_target_id)
          return (
            <div key={job.id} className="flex items-center justify-between bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
              <div className="flex items-center gap-2 min-w-0">
                <Send className="w-3 h-3 text-slate-400 shrink-0" />
                <div className="min-w-0">
                  <p className="text-[11px] font-semibold text-slate-800">{target?.name ?? job.publish_target_id.slice(0, 8)} <span className="text-slate-400 font-normal">({target?.platform})</span></p>
                  <p className="text-[9px] text-slate-400">{job.scheduled_at ? `Scheduled ${formatFullDate(new Date(job.scheduled_at).getTime())}` : 'Not scheduled'} · {job.justification}</p>
                  {job.last_error && <p className="text-[9px] text-red-500">{job.last_error}</p>}
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full border ${STATUS_STYLE[job.status]}`}>{job.status}</span>
                {(job.status === 'queued' || job.status === 'scheduled') && (
                  <button onClick={() => cancelMutation.mutate(job.id)} className="text-slate-300 hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button>
                )}
              </div>
            </div>
          )
        })}
        {jobs?.length === 0 && !showNew && <p className="text-[10px] text-slate-400 py-2 text-center">No publish jobs for this brief yet.</p>}
      </div>
    </div>
  )
}

export default function PublishJobsBoard() {
  const { data: briefs, isLoading, error } = useShowBriefs({ status_filter: 'approved', limit: 20 })

  return (
    <div className="flex flex-col gap-4">
      {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading approved briefs…</p>}
      {error && <p className="text-[11px] text-red-600 py-6 text-center">{(error as Error).message}</p>}
      {briefs?.map(b => <BriefPublishJobs key={b.id} briefId={b.id} briefTitle={`${b.title} — ${b.topic}`} />)}
      {briefs?.length === 0 && <p className="text-[11px] text-slate-400 py-10 text-center">No approved briefs available for publishing.</p>}
    </div>
  )
}
