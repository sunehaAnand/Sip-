'use client'

import { useState } from 'react'
import { ClipboardList, ShieldAlert, CheckCircle2, XCircle } from 'lucide-react'
import { useShowBriefs, type ApiShowBrief } from '@/lib/api/showBriefs'
import { usePublishTargets } from '@/lib/api/publishTargets'
import {
  usePostingDecisions, useCreatePostingDecision, useApproveOverride, useRejectOverride,
  POSTING_JUSTIFICATIONS, type PostingJustification, type PostingDecisionStatus,
} from '@/lib/api/postingDecisions'
import { formatFullDate } from '@/lib/dataBank'

/* Real PostingDecision is one-decision-per-platform-target (a single
   publish_target_id FK), not the mock's multi-platform picker in one
   decision — log one decision per platform you're posting to. There's also
   no "priority" field (Urgent/High/Normal/Low) or a separate "override
   type" on the model — is_override is a plain bool and `reason` covers
   both the justification text and the override rationale. Statuses are
   approved | pending_override | override_approved | override_rejected. */

const STATUS_STYLE: Record<PostingDecisionStatus, string> = {
  approved: 'bg-green-50 text-green-700 border-green-200',
  pending_override: 'bg-amber-50 text-amber-700 border-amber-200',
  override_approved: 'bg-green-50 text-green-700 border-green-200',
  override_rejected: 'bg-red-50 text-red-600 border-red-200',
}

function BriefPostingDecisions({ brief }: { brief: ApiShowBrief }) {
  const { data: targets } = usePublishTargets()
  const { data: decisions, isLoading, error } = usePostingDecisions(brief.id)
  const createMutation = useCreatePostingDecision(brief.id)
  const approveMutation = useApproveOverride(brief.id)
  const rejectMutation = useRejectOverride(brief.id)
  const [showNew, setShowNew] = useState(false)
  const [targetId, setTargetId] = useState('')
  const [justification, setJustification] = useState<PostingJustification>('trending_topic')
  const [reason, setReason] = useState('')
  const [plannedAt, setPlannedAt] = useState('')
  const [isOverride, setIsOverride] = useState(false)

  const handleCreate = () => {
    if (!targetId || !reason.trim() || !plannedAt) return
    createMutation.mutate(
      { publish_target_id: targetId, justification, reason, planned_post_time: new Date(plannedAt).toISOString(), is_override: isOverride },
      { onSuccess: () => { setShowNew(false); setTargetId(''); setReason(''); setPlannedAt(''); setIsOverride(false) } }
    )
  }

  if (isLoading) return <div className="bg-white border border-slate-200 rounded-xl p-4 text-[11px] text-slate-400">Loading…</div>
  if (error) return <div className="bg-white border border-slate-200 rounded-xl p-4 text-[11px] text-red-600">{(error as Error).message}</div>

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-2.5">
      <div className="flex items-center justify-between">
        <h3 className="text-[13px] font-bold text-slate-900">{brief.title} — {brief.topic}</h3>
        <button onClick={() => setShowNew(s => !s)} className="text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
          {showNew ? 'Cancel' : '+ New Posting Decision'}
        </button>
      </div>

      {showNew && (
        <div className="border border-slate-200 rounded-lg p-3 flex flex-col gap-2 bg-slate-50">
          <select value={targetId} onChange={e => setTargetId(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
            <option value="">Select platform target…</option>
            {targets?.map(t => <option key={t.id} value={t.id}>{t.name} ({t.platform})</option>)}
          </select>
          <select value={justification} onChange={e => setJustification(e.target.value as PostingJustification)} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
            {POSTING_JUSTIFICATIONS.map(j => <option key={j} value={j}>{j.replace(/_/g, ' ')}</option>)}
          </select>
          <input value={reason} onChange={e => setReason(e.target.value)} placeholder="Reason…" className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <input type="datetime-local" value={plannedAt} onChange={e => setPlannedAt(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <label className="flex items-center gap-1.5 text-[10px] text-slate-600">
            <input type="checkbox" checked={isOverride} onChange={e => setIsOverride(e.target.checked)} /> This is an emergency override (requires executive_producer approval)
          </label>
          <button onClick={handleCreate} disabled={createMutation.isPending} className="self-start text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
            {createMutation.isPending ? 'Logging…' : 'Log Decision'}
          </button>
          {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}
        </div>
      )}

      <div className="flex flex-col gap-1.5">
        {decisions?.map(d => {
          const target = targets?.find(t => t.id === d.publish_target_id)
          return (
            <div key={d.id} className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-[11px] font-semibold text-slate-800">{target?.name ?? d.publish_target_id.slice(0, 8)} <span className="text-slate-400 font-normal">({target?.platform})</span></p>
                  <p className="text-[9px] text-slate-400">{d.justification.replace(/_/g, ' ')} · {d.reason} · planned {formatFullDate(new Date(d.planned_post_time).getTime())}</p>
                  <p className="text-[9px] text-slate-400">Decided by {d.decided_by}{d.override_reviewed_by && ` · reviewed by ${d.override_reviewed_by}`}</p>
                </div>
                <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${STATUS_STYLE[d.status]}`}>{d.status.replace(/_/g, ' ')}</span>
              </div>
              {d.status === 'pending_override' && (
                <div className="flex items-center gap-2 mt-2 pt-2 border-t border-slate-200">
                  <ShieldAlert className="w-3.5 h-3.5 text-amber-500" />
                  <button onClick={() => approveMutation.mutate(d.id)} disabled={approveMutation.isPending} className="flex items-center gap-1 text-[9px] font-bold text-white bg-green-600 rounded px-2 py-1 disabled:opacity-40">
                    <CheckCircle2 className="w-3 h-3" /> Approve Override
                  </button>
                  <button onClick={() => rejectMutation.mutate(d.id)} disabled={rejectMutation.isPending} className="flex items-center gap-1 text-[9px] font-semibold border border-red-200 text-red-600 rounded px-2 py-1 disabled:opacity-40">
                    <XCircle className="w-3 h-3" /> Reject
                  </button>
                </div>
              )}
            </div>
          )
        })}
        {(approveMutation.isError || rejectMutation.isError) && (
          <p className="text-[9px] text-red-600">{((approveMutation.error ?? rejectMutation.error) as Error).message}</p>
        )}
        {decisions?.length === 0 && !showNew && <p className="text-[10px] text-slate-400 py-2 text-center">No posting decisions logged for this brief yet.</p>}
      </div>
    </div>
  )
}

export default function PostingDecisionsPage() {
  const { data: briefs, isLoading, error } = useShowBriefs({ status_filter: 'approved', limit: 20 })

  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-4">
      <div className="max-w-4xl mx-auto flex flex-col gap-4">
        <div className="bg-white border border-slate-200 rounded-xl px-5 py-3 flex items-center gap-2">
          <ClipboardList className="w-4 h-4 text-slate-500" />
          <div>
            <h1 className="text-[15px] font-bold text-slate-900">Posting Decisions</h1>
            <p className="text-[10px] text-slate-400 mt-0.5">M12 — justification required before an episode is scheduled on a platform.</p>
          </div>
        </div>

        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 py-6 text-center">{(error as Error).message}</p>}
        {briefs?.map(b => <BriefPostingDecisions key={b.id} brief={b} />)}
        {briefs?.length === 0 && <p className="text-[11px] text-slate-400 py-10 text-center">No approved briefs available.</p>}
      </div>
    </div>
  )
}
