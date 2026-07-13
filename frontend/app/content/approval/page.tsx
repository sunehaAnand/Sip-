'use client'

import { useState } from 'react'
import {
  CheckCircle2, XCircle, MessageSquare,
  ChevronDown, ChevronUp, Shield, Check, X,
  ArrowRight, History, RotateCcw,
} from 'lucide-react'
import {
  useShowBriefs, useShowBriefApprovals, useApproveStage, useRejectStage,
  type ApiShowBrief, type ApiShowApproval, type ApiApprovalStage, type ApiApprovalStatus,
} from '@/lib/api/showBriefs'
import { formatFullDate } from '@/lib/dataBank'

/* ── Stage config ───────────────────────────────────────────── */
const STAGE_ORDER: ApiApprovalStage[] = ['content', 'editorial', 'management']

const STAGE_CFG: Record<ApiApprovalStage, {
  label: string; short: string; role: string
  checks: string[]
}> = {
  content: {
    label: 'Content Stage', short: 'Content', role: 'content_lead',
    checks: ['Topic is relevant and timely', 'Angle is clear and defensible', 'Audience fit confirmed'],
  },
  editorial: {
    label: 'Editorial Stage', short: 'Editorial', role: 'executive_producer',
    checks: ['Editorial value is strong', 'Legal and defamation risks assessed', 'Tone meets broadcast standards'],
  },
  management: {
    label: 'Management Stage', short: 'Management', role: 'executive_producer',
    checks: ['Strategic fit with show portfolio', 'Resources and crew availability confirmed', 'Budget approved'],
  },
}

const STAGE_STATUS_COLOR: Record<ApiApprovalStatus, { dot: string; label: string; text: string }> = {
  pending:  { dot: 'bg-blue-500',  label: 'Pending',  text: 'text-blue-700' },
  approved: { dot: 'bg-green-500', label: 'Approved', text: 'text-green-700' },
  rejected: { dot: 'bg-red-500',   label: 'Rejected', text: 'text-red-700' },
}

/* ── 3-stage pipeline visual ────────────────────────────────── */
function StagePipeline({ approvals }: { approvals: ApiShowApproval[] }) {
  return (
    <div className="flex items-center gap-0">
      {STAGE_ORDER.map((stage, i) => {
        const approval = approvals.find(a => a.stage === stage)
        const status = approval?.status ?? 'pending'
        return (
          <div key={stage} className="flex items-center">
            <div className="flex flex-col items-center gap-0.5">
              <div className={`w-6 h-6 rounded-full border-2 flex items-center justify-center transition-all ${
                status === 'approved' ? 'bg-green-500 border-green-500 text-white' :
                status === 'rejected' ? 'bg-red-500 border-red-500 text-white' :
                'bg-white border-slate-200 text-slate-400'
              }`}>
                {status === 'approved' ? <Check className="w-3 h-3" /> : status === 'rejected' ? <X className="w-3 h-3" /> : <span className="text-[9px] font-bold">{i + 1}</span>}
              </div>
              <span className="text-[7px] font-bold leading-none text-slate-700">{STAGE_CFG[stage].short}</span>
            </div>
            {i < 2 && <div className={`w-8 h-[2px] mb-3 ${status === 'approved' ? 'bg-green-300' : 'bg-slate-100'}`} />}
          </div>
        )
      })}
    </div>
  )
}

/* ── Past stage decision (collapsed) ────────────────────────── */
function StageDecisionBlock({ stage, approval }: { stage: ApiApprovalStage; approval: ApiShowApproval }) {
  const [open, setOpen] = useState(false)
  const cfg = STAGE_STATUS_COLOR[approval.status]
  const note = typeof approval.checklist_snapshot?.note === 'string' ? approval.checklist_snapshot.note : null

  return (
    <div className="border border-slate-100 rounded-lg overflow-hidden">
      <button onClick={() => setOpen(o => !o)} className="w-full flex items-center justify-between px-3 py-2 bg-slate-50 hover:bg-slate-100 transition-colors">
        <div className="flex items-center gap-2">
          <div className={`w-2 h-2 rounded-full shrink-0 ${cfg.dot}`} />
          <span className="text-[10px] font-bold text-slate-600">{STAGE_CFG[stage].label}</span>
          <span className={`text-[8px] font-bold px-1.5 py-0.5 rounded ${cfg.text} bg-white border border-slate-200`}>{cfg.label}</span>
          {approval.approved_by && <span className="text-[9px] text-slate-400">by {approval.approved_by} · {approval.approved_at ? formatFullDate(new Date(approval.approved_at).getTime()) : ''}</span>}
        </div>
        {open ? <ChevronUp className="w-3 h-3 text-slate-400" /> : <ChevronDown className="w-3 h-3 text-slate-400" />}
      </button>
      {open && (
        <div className="px-3 py-2.5 border-t border-slate-100 flex flex-col gap-2">
          {note ? (
            <p className="text-[10px] text-slate-700 italic border-l-2 border-slate-300 pl-2.5">&quot;{note}&quot;</p>
          ) : (
            <p className="text-[10px] text-slate-400 italic">No decision note recorded.</p>
          )}
        </div>
      )}
    </div>
  )
}

/* ── Active stage action section ────────────────────────────── */
function ActiveStageSection({
  brief, stage, onApprove, onReject, busy,
}: {
  brief: ApiShowBrief
  stage: ApiApprovalStage
  onApprove: (checks: Record<string, boolean>, note: string) => void
  onReject: (checks: Record<string, boolean>, note: string) => void
  busy: boolean
}) {
  const cfg = STAGE_CFG[stage]
  const [checks, setChecks] = useState<boolean[]>(cfg.checks.map(() => false))
  const [action, setAction] = useState<null | 'approve' | 'reject'>(null)
  const [note, setNote] = useState('')
  const [error, setError] = useState('')

  const allChecked = checks.every(Boolean)
  const stageIdx = STAGE_ORDER.indexOf(stage)

  const checksAsObject = () => Object.fromEntries(cfg.checks.map((c, i) => [c, checks[i]]))

  const handleConfirm = () => {
    if (!note.trim()) { setError('A decision note is required.'); return }
    if (action === 'approve') onApprove(checksAsObject(), note)
    if (action === 'reject') onReject(checksAsObject(), note)
    setAction(null); setNote(''); setError('')
  }

  return (
    <div className="border rounded-xl overflow-hidden border-blue-200 bg-blue-50/20">
      <div className="flex items-center justify-between px-3 py-2.5 border-b border-current border-opacity-20">
        <div className="flex items-center gap-2">
          <div className="w-5 h-5 rounded-full bg-blue-600 flex items-center justify-center text-[9px] font-bold text-white shrink-0">{stageIdx + 1}</div>
          <div>
            <span className="text-[11px] font-bold text-slate-800">{cfg.label}</span>
            <span className="text-[9px] text-slate-500 ml-2">→ requires {cfg.role} role</span>
          </div>
        </div>
      </div>

      <div className="px-3 py-3 flex flex-col gap-3">
        <div className="flex flex-col gap-1.5">
          <span className="text-[8px] font-bold text-slate-400 tracking-widest">REVIEW CHECKLIST</span>
          {cfg.checks.map((label, i) => (
            <label key={i} className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={checks[i]}
                onChange={() => setChecks(prev => prev.map((v, j) => j === i ? !v : v))}
                className="w-3.5 h-3.5 rounded accent-blue-600 shrink-0" />
              <span className={`text-[10px] leading-snug transition-colors ${checks[i] ? 'line-through text-slate-400' : 'text-slate-700'}`}>{label}</span>
            </label>
          ))}
          {allChecked && (
            <div className="flex items-center gap-1.5 text-[9px] font-bold text-green-700 bg-green-50 border border-green-200 rounded px-2 py-1 mt-0.5">
              <Check className="w-3 h-3" /> All checks complete
            </div>
          )}
        </div>

        {!action && (
          <div className="flex items-center gap-2 pt-1 border-t border-slate-200/60">
            <span className="text-[8px] font-bold text-slate-400 tracking-wider mr-1">DECISION:</span>
            <button onClick={() => setAction('approve')} className="flex items-center gap-1 text-[10px] font-bold text-white bg-green-600 hover:bg-green-700 rounded-lg px-3 py-1.5 transition-colors">
              <CheckCircle2 className="w-3 h-3" /> Approve <ArrowRight className="w-3 h-3 opacity-60" /> {stageIdx < 2 ? STAGE_CFG[STAGE_ORDER[stageIdx + 1]].label : 'APPROVED'}
            </button>
            <button onClick={() => setAction('reject')} className="flex items-center gap-1 text-[10px] font-bold text-red-600 bg-red-50 border border-red-200 hover:bg-red-100 rounded-lg px-3 py-1.5 transition-colors">
              <XCircle className="w-3 h-3" /> Reject <span className="text-[8px] opacity-60 ml-0.5">→ Brief rejected, full stop</span>
            </button>
          </div>
        )}

        {action && (
          <div className={`border rounded-xl overflow-hidden ${action === 'approve' ? 'border-green-200 bg-green-50/40' : 'border-red-200 bg-red-50/40'}`}>
            <div className="px-3 py-2 border-b border-current border-opacity-20 flex items-center gap-2">
              {action === 'approve' ? (
                <><CheckCircle2 className="w-3.5 h-3.5 text-green-600" /><span className="text-[10px] font-bold text-green-800">Approving {cfg.label}</span></>
              ) : (
                <><XCircle className="w-3.5 h-3.5 text-red-600" /><span className="text-[10px] font-bold text-red-800">Rejecting — brief returns to rejected, no further stages act</span></>
              )}
            </div>
            <div className="px-3 py-2.5 flex flex-col gap-2.5">
              {stage === 'management' && action === 'approve' && (
                <div className="flex items-center gap-1.5 text-[9px] text-green-700 bg-green-100 border border-green-200 rounded px-2.5 py-1.5">
                  <Shield className="w-3 h-3 shrink-0" /> This is the final stage. Approval marks the brief Approved.
                </div>
              )}
              <div>
                <label className="text-[8px] font-bold text-slate-400 tracking-widest block mb-1">
                  DECISION NOTE <span className="text-red-400">*</span>
                  <span className="font-normal text-slate-300 ml-1">— stored in checklist_snapshot, F5-audited server-side</span>
                </label>
                <textarea value={note} onChange={e => setNote(e.target.value)}
                  placeholder={action === 'approve' ? 'What was reviewed and why it was approved…' : 'Reason for rejection…'}
                  rows={2}
                  className="w-full border border-slate-200 rounded-lg px-2.5 py-1.5 text-[10px] text-slate-700 placeholder:text-slate-300 resize-none focus:outline-none focus:border-slate-400 bg-white" />
              </div>
              {error && <p className="text-[9px] text-red-600">{error}</p>}
              <div className="flex gap-2">
                <button onClick={handleConfirm} disabled={busy}
                  className={`flex items-center gap-1.5 text-[10px] font-bold text-white rounded-lg px-3 py-1.5 transition-colors disabled:opacity-50 ${action === 'approve' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'}`}>
                  <Shield className="w-3 h-3" /> {busy ? 'Saving…' : 'Confirm'}
                </button>
                <button onClick={() => { setAction(null); setNote(''); setError('') }} className="text-[10px] text-slate-500 hover:text-slate-700 px-3 py-1.5">Cancel</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

/* ── Brief approval card ────────────────────────────────────── */
function BriefApprovalCard({ brief }: { brief: ApiShowBrief }) {
  const [auditOpen, setAuditOpen] = useState(false)
  const { data: approvals, isLoading } = useShowBriefApprovals(brief.id)
  const approveMutation = useApproveStage()
  const rejectMutation = useRejectStage()

  if (isLoading || !approvals) {
    return <div className="bg-white border border-slate-200 rounded-xl p-4 text-[11px] text-slate-400">Loading approval stages…</div>
  }

  const activeStage = STAGE_ORDER.find(s => approvals.find(a => a.stage === s)?.status === 'pending')
  const rejectedApproval = approvals.find(a => a.status === 'rejected')
  const isApproved = brief.status === 'approved'
  const isRejected = brief.status === 'rejected'

  const handleApprove = (stage: ApiApprovalStage) => (checks: Record<string, boolean>, note: string) => {
    approveMutation.mutate({ briefId: brief.id, stage, checklistSnapshot: { checks, note } })
  }
  const handleReject = (stage: ApiApprovalStage) => (checks: Record<string, boolean>, note: string) => {
    rejectMutation.mutate({ briefId: brief.id, stage, checklistSnapshot: { checks, note } })
  }

  return (
    <div className={`bg-white border rounded-xl overflow-hidden ${
      isApproved ? 'border-l-4 border-l-green-400 border-slate-200' :
      isRejected ? 'border-l-4 border-l-red-300 border-slate-200' : 'border-slate-200'
    }`}>
      <div className="px-4 pt-4 pb-3 flex flex-col gap-3">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[8px] font-mono font-semibold text-slate-400">{brief.id.slice(0, 8)}</span>
            <span className="text-[9px] text-slate-400">by {brief.created_by}</span>
          </div>
          <span className={`inline-flex items-center gap-1.5 text-[9px] font-bold border rounded-full px-2.5 py-0.5 shrink-0 ${
            isApproved ? 'bg-green-50 text-green-700 border-green-200' : isRejected ? 'bg-red-50 text-red-700 border-red-200' : 'bg-amber-50 text-amber-700 border-amber-200'
          }`}>
            {isApproved ? 'Approved' : isRejected ? 'Rejected' : 'Pending Approval'}
          </span>
        </div>

        <div>
          <h3 className={`text-[14px] font-bold leading-snug mb-1 ${isRejected ? 'text-slate-400' : 'text-slate-900'}`}>{brief.title}</h3>
          <p className="text-[10px] text-slate-500 leading-snug mb-2">{brief.topic} — {brief.angle}</p>
          <span className="text-[8px] text-slate-400">Episode {brief.episode_number}</span>
        </div>

        <StagePipeline approvals={approvals} />

        {isApproved && (
          <div className="flex items-center gap-2 bg-green-50 border border-green-200 rounded-xl px-3 py-2.5">
            <CheckCircle2 className="w-4 h-4 text-green-600 shrink-0" />
            <p className="text-[11px] font-bold text-green-800">Brief Approved — All 3 Stages Cleared</p>
          </div>
        )}
        {isRejected && (
          <div className="flex items-start gap-2 bg-red-50 border border-red-200 rounded-xl px-3 py-2.5">
            <XCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
            <div>
              <p className="text-[11px] font-bold text-red-700">Brief Rejected at {rejectedApproval ? STAGE_CFG[rejectedApproval.stage].label : 'unknown stage'}</p>
              {rejectedApproval && typeof rejectedApproval.checklist_snapshot?.note === 'string' && (
                <p className="text-[9px] text-red-600 mt-0.5">{rejectedApproval.checklist_snapshot.note as string}</p>
              )}
            </div>
          </div>
        )}

        {approvals.filter(a => a.stage !== activeStage && a.status !== 'pending').map(a => (
          <StageDecisionBlock key={a.stage} stage={a.stage} approval={a} />
        ))}

        {(approveMutation.isError || rejectMutation.isError) && (
          <p className="text-[10px] text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
            {(approveMutation.error ?? rejectMutation.error) instanceof Error
              ? (approveMutation.error ?? rejectMutation.error as Error).message
              : 'Action failed'}
          </p>
        )}

        {activeStage && !isRejected && (
          <ActiveStageSection
            brief={brief} stage={activeStage}
            onApprove={handleApprove(activeStage)} onReject={handleReject(activeStage)}
            busy={approveMutation.isPending || rejectMutation.isPending}
          />
        )}

        <div className="border border-slate-100 rounded-lg overflow-hidden">
          <button onClick={() => setAuditOpen(o => !o)} className="w-full flex items-center justify-between px-3 py-2 bg-slate-50 hover:bg-slate-100 transition-colors">
            <span className="flex items-center gap-1.5 text-[9px] font-bold text-slate-500">
              <History className="w-3 h-3" /> Stage Record <span className="font-normal text-slate-400">· from GET /approvals · F5-audited server-side</span>
            </span>
            {auditOpen ? <ChevronUp className="w-3 h-3 text-slate-400" /> : <ChevronDown className="w-3 h-3 text-slate-400" />}
          </button>
          {auditOpen && (
            <div className="divide-y divide-slate-50">
              {approvals.map(a => (
                <div key={a.stage} className="flex items-start gap-2.5 px-3 py-2">
                  <div className={`w-1.5 h-1.5 rounded-full mt-1.5 shrink-0 ${STAGE_STATUS_COLOR[a.status].dot}`} />
                  <div className="flex-1 min-w-0">
                    <span className="text-[9px] font-semibold text-slate-700">{STAGE_CFG[a.stage].label} — {STAGE_STATUS_COLOR[a.status].label}</span>
                    {a.approved_by && <p className="text-[8px] text-slate-400">{a.approved_by} · {a.approved_at ? formatFullDate(new Date(a.approved_at).getTime()) : ''}</p>}
                    <MessageSquare className="hidden" />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

/* ── Main Page ──────────────────────────────────────────────── */
type FilterTab = 'pending_approval' | 'approved' | 'rejected'
const PAGE_LIMIT = 30

export default function ApprovalsPage() {
  const [filter, setFilter] = useState<FilterTab>('pending_approval')
  // Capped fetch, server-filtered by tab — see the M05 checkpoint: this
  // table can have thousands of rows, and each visible card triggers its
  // own GET /approvals call, so the list stays intentionally small here.
  const { data: briefs, isLoading, error } = useShowBriefs({ status_filter: filter, limit: PAGE_LIMIT })

  const visible = briefs ?? []

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">
      <div className="bg-white border-b border-slate-200 px-5 py-3 shrink-0">
        <div>
          <h1 className="text-[15px] font-bold text-slate-900">Show Brief Approvals</h1>
          <p className="text-[10px] text-slate-400 mt-0.5">
            3-stage sequential approval · Editorial requires Content · Management requires Editorial · Any rejection returns the brief to Rejected
          </p>
        </div>
      </div>

      <div className="bg-white border-b border-slate-200 px-4 py-2 mt-3 flex items-center gap-1 shrink-0">
        {([
          { f: 'pending_approval', label: 'Pending Approval' },
          { f: 'approved', label: 'Approved' },
          { f: 'rejected', label: 'Rejected' },
        ] as { f: FilterTab; label: string }[]).map(({ f, label }) => (
          <button key={f} onClick={() => setFilter(f)}
            className={`text-[10px] font-semibold px-3 py-1 rounded-full border transition-colors shrink-0 ${
              filter === f ? 'bg-slate-900 text-white border-slate-900' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
            }`}>
            {label}
          </button>
        ))}
        <button onClick={() => setFilter('pending_approval')}
          className="ml-auto flex items-center gap-1.5 text-[9px] font-semibold text-slate-400 border border-slate-200 rounded px-2.5 py-1 hover:bg-slate-50 transition-colors">
          <RotateCcw className="w-2.5 h-2.5" /> Reset
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 pb-20">
        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 py-6 text-center">Couldn&apos;t load briefs: {error instanceof Error ? error.message : 'unknown error'}</p>}
        {!isLoading && !error && (
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
            {visible.length === 0 && (
              <div className="col-span-full py-20 text-center text-slate-400 text-[12px]">No briefs match the selected filter.</div>
            )}
            {visible.map(brief => <BriefApprovalCard key={brief.id} brief={brief} />)}
          </div>
        )}
      </div>

      <div className="fixed bottom-4 left-4 right-4 z-30 pointer-events-none">
        <div className="max-w-6xl mx-auto pointer-events-auto flex items-center gap-3 bg-white border border-slate-200 rounded-xl shadow-lg px-4 py-2">
          <Shield className="w-3.5 h-3.5 text-slate-400 shrink-0" />
          <div className="flex items-center gap-3 flex-wrap">
            <span className="text-[9px] text-slate-400 font-semibold">Approval rules:</span>
            <span className="text-[9px] text-slate-500">Stages are sequential — Editorial cannot act until Content approves</span>
            <span className="text-slate-200">·</span>
            <span className="text-[9px] text-slate-500">Any rejection, at any stage, moves the whole brief to Rejected</span>
            <span className="text-slate-200">·</span>
            <span className="text-[9px] text-slate-500">All decisions are F5-audited server-side</span>
          </div>
        </div>
      </div>
    </div>
  )
}
