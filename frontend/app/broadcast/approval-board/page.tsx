'use client'

import { useState } from 'react'
import {
  CheckCircle2, XCircle, ChevronDown, ChevronUp, Shield, Check, X, ArrowRight, History, Scale, Pencil, UserCheck,
} from 'lucide-react'
import {
  useShowBriefs, type ApiShowBrief,
} from '@/lib/api/showBriefs'
import {
  useBroadcastApprovals, useStartBroadcastApproval, useClearBroadcastGate, useRejectBroadcastGate,
  BROADCAST_GATE_ORDER, type BroadcastGate, type ApiBroadcastApproval, type BroadcastApprovalStatus,
} from '@/lib/api/broadcastApproval'
import { formatFullDate } from '@/lib/dataBank'

/* Real BroadcastApproval semantics (checked services/broadcast_approval.py
   directly, not assumed from the old mock): rejecting a gate is terminal —
   it does NOT bounce back to a different destination per-gate ("Legal
   reject → Post-Production", "Editorial reject → Fine Edit or Legal", etc.
   were all invented). A later gate's prior-cleared check simply fails
   forever once any earlier gate is REJECTED. There's also no SLA tracking,
   flag-for-legal-opinion, hold, reassignment, or comments — only
   checklist_snapshot (freeform JSON) exists as a sidecar. Also: clearing
   all 3 gates does NOT change ShowBrief.status (no "broadcast_cleared"
   state exists on that model) — "cleared for broadcast" is derived purely
   from the gates themselves. */

const GATE_CFG: Record<BroadcastGate, { label: string; role: string; icon: React.ReactNode }> = {
  legal: { label: 'Legal', role: 'legal_team', icon: <Scale className="w-3.5 h-3.5" /> },
  editorial: { label: 'Editorial', role: 'executive_producer', icon: <Pencil className="w-3.5 h-3.5" /> },
  management: { label: 'Management', role: 'executive_producer', icon: <UserCheck className="w-3.5 h-3.5" /> },
}

const STATUS_COLOR: Record<BroadcastApprovalStatus, { dot: string; text: string }> = {
  pending: { dot: 'bg-blue-500', text: 'text-blue-700' },
  cleared: { dot: 'bg-green-500', text: 'text-green-700' },
  rejected: { dot: 'bg-red-500', text: 'text-red-700' },
}

function GatePipeline({ gates }: { gates: ApiBroadcastApproval[] }) {
  return (
    <div className="flex items-center gap-0">
      {BROADCAST_GATE_ORDER.map((gate, i) => {
        const approval = gates.find(g => g.gate === gate)
        const status = approval?.status ?? 'pending'
        return (
          <div key={gate} className="flex items-center">
            <div className="flex flex-col items-center gap-0.5">
              <div className={`w-6 h-6 rounded-full border-2 flex items-center justify-center ${
                status === 'cleared' ? 'bg-green-500 border-green-500 text-white' : status === 'rejected' ? 'bg-red-500 border-red-500 text-white' : 'bg-white border-slate-200 text-slate-400'
              }`}>
                {status === 'cleared' ? <Check className="w-3 h-3" /> : status === 'rejected' ? <X className="w-3 h-3" /> : <span className="text-[9px] font-bold">{i + 1}</span>}
              </div>
              <span className="text-[7px] font-bold text-slate-700">{GATE_CFG[gate].label}</span>
            </div>
            {i < 2 && <div className={`w-8 h-[2px] mb-3 ${status === 'cleared' ? 'bg-green-300' : 'bg-slate-100'}`} />}
          </div>
        )
      })}
    </div>
  )
}

function ActiveGateSection({ briefId, gate, busy, onClear, onReject }: {
  briefId: string; gate: BroadcastGate; busy: boolean
  onClear: (checks: Record<string, boolean>, note: string) => void
  onReject: (checks: Record<string, boolean>, note: string) => void
}) {
  const [action, setAction] = useState<null | 'clear' | 'reject'>(null)
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  const cfg = GATE_CFG[gate]

  const handleConfirm = () => {
    if (!note.trim()) { setError('A decision note is required.'); return }
    if (action === 'clear') onClear({}, note)
    if (action === 'reject') onReject({}, note)
    setAction(null); setNote(''); setError('')
  }

  return (
    <div className="border rounded-xl overflow-hidden border-blue-200 bg-blue-50/20">
      <div className="flex items-center gap-2 px-3 py-2.5 border-b border-current border-opacity-20">
        {cfg.icon}
        <span className="text-[11px] font-bold text-slate-800">{cfg.label} Gate</span>
        <span className="text-[9px] text-slate-500">→ requires {cfg.role} role</span>
      </div>
      <div className="px-3 py-3 flex flex-col gap-2">
        {!action && (
          <div className="flex items-center gap-2">
            <button onClick={() => setAction('clear')} className="flex items-center gap-1 text-[10px] font-bold text-white bg-green-600 hover:bg-green-700 rounded-lg px-3 py-1.5">
              <CheckCircle2 className="w-3 h-3" /> Clear <ArrowRight className="w-3 h-3 opacity-60" /> {BROADCAST_GATE_ORDER.indexOf(gate) < 2 ? GATE_CFG[BROADCAST_GATE_ORDER[BROADCAST_GATE_ORDER.indexOf(gate) + 1]].label : 'BROADCAST CLEARED'}
            </button>
            <button onClick={() => setAction('reject')} className="flex items-center gap-1 text-[10px] font-bold text-red-600 bg-red-50 border border-red-200 hover:bg-red-100 rounded-lg px-3 py-1.5">
              <XCircle className="w-3 h-3" /> Reject <span className="text-[8px] opacity-60 ml-0.5">→ halts the pipeline, terminal</span>
            </button>
          </div>
        )}
        {action && (
          <div className={`border rounded-xl overflow-hidden ${action === 'clear' ? 'border-green-200 bg-green-50/40' : 'border-red-200 bg-red-50/40'}`}>
            <div className="px-3 py-2 flex items-center gap-2 border-b border-current border-opacity-20">
              {action === 'clear' ? <CheckCircle2 className="w-3.5 h-3.5 text-green-600" /> : <XCircle className="w-3.5 h-3.5 text-red-600" />}
              <span className={`text-[10px] font-bold ${action === 'clear' ? 'text-green-800' : 'text-red-800'}`}>{action === 'clear' ? `Clearing ${cfg.label}` : `Rejecting at ${cfg.label} — terminal`}</span>
            </div>
            <div className="px-3 py-2.5 flex flex-col gap-2">
              <textarea value={note} onChange={e => setNote(e.target.value)} rows={2} placeholder="Decision note…"
                className="w-full border border-slate-200 rounded-lg px-2.5 py-1.5 text-[10px] resize-none" />
              {error && <p className="text-[9px] text-red-600">{error}</p>}
              <div className="flex gap-2">
                <button onClick={handleConfirm} disabled={busy} className={`flex items-center gap-1.5 text-[10px] font-bold text-white rounded-lg px-3 py-1.5 disabled:opacity-50 ${action === 'clear' ? 'bg-green-600' : 'bg-red-600'}`}>
                  <Shield className="w-3 h-3" /> {busy ? 'Saving…' : 'Confirm'}
                </button>
                <button onClick={() => { setAction(null); setNote(''); setError('') }} className="text-[10px] text-slate-500 px-3 py-1.5">Cancel</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function BriefBroadcastCard({ brief }: { brief: ApiShowBrief }) {
  const { data: gates, isLoading } = useBroadcastApprovals(brief.id)
  const startMutation = useStartBroadcastApproval()
  const clearMutation = useClearBroadcastGate()
  const rejectMutation = useRejectBroadcastGate()
  const [auditOpen, setAuditOpen] = useState(false)

  if (isLoading) return <div className="bg-white border border-slate-200 rounded-xl p-4 text-[11px] text-slate-400">Loading…</div>

  if (!gates || gates.length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-2">
        <h3 className="text-[13px] font-bold text-slate-900">{brief.title}</h3>
        <p className="text-[10px] text-slate-500">{brief.topic} — {brief.angle}</p>
        <button onClick={() => startMutation.mutate(brief.id)} disabled={startMutation.isPending}
          className="self-start text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
          {startMutation.isPending ? 'Starting…' : 'Start Broadcast Approval'}
        </button>
        {startMutation.isError && <p className="text-[10px] text-red-600">{(startMutation.error as Error).message}</p>}
      </div>
    )
  }

  const activeGate = BROADCAST_GATE_ORDER.find(g => gates.find(x => x.gate === g)?.status === 'pending')
  const rejected = gates.find(g => g.status === 'rejected')
  const allCleared = gates.every(g => g.status === 'cleared')

  return (
    <div className={`bg-white border rounded-xl overflow-hidden ${allCleared ? 'border-l-4 border-l-green-400 border-slate-200' : rejected ? 'border-l-4 border-l-red-300 border-slate-200' : 'border-slate-200'}`}>
      <div className="px-4 pt-4 pb-3 flex flex-col gap-3">
        <div>
          <h3 className="text-[14px] font-bold text-slate-900">{brief.title}</h3>
          <p className="text-[10px] text-slate-500">{brief.topic} — {brief.angle}</p>
        </div>
        <GatePipeline gates={gates} />

        {allCleared && (
          <div className="flex items-center gap-2 bg-green-50 border border-green-200 rounded-xl px-3 py-2.5">
            <CheckCircle2 className="w-4 h-4 text-green-600" /><p className="text-[11px] font-bold text-green-800">Broadcast Cleared — all 3 gates passed</p>
          </div>
        )}
        {rejected && (
          <div className="bg-red-50 border border-red-200 rounded-xl px-3 py-2.5">
            <p className="text-[11px] font-bold text-red-700">Rejected at {GATE_CFG[rejected.gate].label}</p>
            {typeof rejected.checklist_snapshot?.note === 'string' && <p className="text-[9px] text-red-600 mt-0.5">{rejected.checklist_snapshot.note as string}</p>}
          </div>
        )}
        {(clearMutation.isError || rejectMutation.isError) && (
          <p className="text-[10px] text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
            {((clearMutation.error ?? rejectMutation.error) as Error).message}
          </p>
        )}

        {activeGate && (
          <ActiveGateSection
            briefId={brief.id} gate={activeGate} busy={clearMutation.isPending || rejectMutation.isPending}
            onClear={(_c, note) => clearMutation.mutate({ briefId: brief.id, gate: activeGate, checklistSnapshot: { note } })}
            onReject={(_c, note) => rejectMutation.mutate({ briefId: brief.id, gate: activeGate, checklistSnapshot: { note } })}
          />
        )}

        <div className="border border-slate-100 rounded-lg overflow-hidden">
          <button onClick={() => setAuditOpen(o => !o)} className="w-full flex items-center justify-between px-3 py-2 bg-slate-50 hover:bg-slate-100">
            <span className="flex items-center gap-1.5 text-[9px] font-bold text-slate-500"><History className="w-3 h-3" /> Gate Record</span>
            {auditOpen ? <ChevronUp className="w-3 h-3 text-slate-400" /> : <ChevronDown className="w-3 h-3 text-slate-400" />}
          </button>
          {auditOpen && (
            <div className="divide-y divide-slate-50">
              {gates.map(g => (
                <div key={g.gate} className="flex items-start gap-2.5 px-3 py-2">
                  <div className={`w-1.5 h-1.5 rounded-full mt-1.5 shrink-0 ${STATUS_COLOR[g.status].dot}`} />
                  <div>
                    <span className="text-[9px] font-semibold text-slate-700">{GATE_CFG[g.gate].label} — {g.status}</span>
                    {g.cleared_by && <p className="text-[8px] text-slate-400">{g.cleared_by} · {g.cleared_at ? formatFullDate(new Date(g.cleared_at).getTime()) : ''}</p>}
                    {g.escalated_at && <p className="text-[8px] text-amber-600">Escalated {formatFullDate(new Date(g.escalated_at).getTime())}</p>}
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

export default function BroadcastApprovalBoardPage() {
  const { data: briefs, isLoading, error } = useShowBriefs({ status_filter: 'approved', limit: 30 })

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">
      <div className="bg-white border-b border-slate-200 px-5 py-3 shrink-0">
        <h1 className="text-[15px] font-bold text-slate-900">Broadcast Approval Board</h1>
        <p className="text-[10px] text-slate-400 mt-0.5">3-gate sequential clearance (Legal → Editorial → Management) for approved show briefs, before publishing.</p>
      </div>
      <div className="flex-1 overflow-y-auto p-4">
        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 py-6 text-center">{(error as Error).message}</p>}
        {!isLoading && !error && (
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
            {briefs?.map(brief => <BriefBroadcastCard key={brief.id} brief={brief} />)}
            {briefs?.length === 0 && <div className="col-span-full py-20 text-center text-slate-400 text-[12px]">No approved briefs to review.</div>}
          </div>
        )}
      </div>
    </div>
  )
}
