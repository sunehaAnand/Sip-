'use client'

import { useState } from 'react'
import { X, Play, CheckCircle2, Flag, RotateCcw, PauseCircle, ShieldCheck } from 'lucide-react'
import {
  GATE_CHECKLISTS, GATE_LABEL, GATE_NUMBER,
  type EpisodeCard, type Gate,
} from '@/lib/approvalBoard'

export type Decision =
  | { type: 'approve' }
  | { type: 'reject'; reason: string; target?: 'legal' | 'postprod' }
  | { type: 'flag'; reason: string }
  | { type: 'request_changes'; reason: string }
  | { type: 'hold'; note: string }

interface Props {
  card: EpisodeCard
  onClose: () => void
  onDecision: (decision: Decision) => void
}

type PendingAction = 'reject' | 'flag' | 'request_changes' | 'hold' | null

const inputCls = 'border border-slate-200 rounded-lg px-3 py-2 text-[12px] text-slate-800 placeholder:text-slate-400 resize-none focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors leading-relaxed w-full'

export default function EpisodeReviewModal({ card, onClose, onDecision }: Props) {
  const gate: Gate = card.gate
  const items = GATE_CHECKLISTS[gate]
  const [checked, setChecked] = useState<Record<string, boolean>>(card.checklist)
  const [notes, setNotes] = useState(card.notes)
  const [pending, setPending] = useState<PendingAction>(null)
  const [reason, setReason] = useState('')
  const [rejectTarget, setRejectTarget] = useState<'legal' | 'postprod'>('legal')

  const allChecked = items.every(i => checked[i.id])

  function toggle(id: string) {
    setChecked(cur => ({ ...cur, [id]: !cur[id] }))
  }

  function confirmPending() {
    if (pending === 'reject') {
      if (!reason.trim()) return
      onDecision(gate === 'editorial' ? { type: 'reject', reason, target: rejectTarget } : { type: 'reject', reason })
    } else if (pending === 'flag') {
      if (!reason.trim()) return
      onDecision({ type: 'flag', reason })
    } else if (pending === 'request_changes') {
      if (!reason.trim()) return
      onDecision({ type: 'request_changes', reason })
    } else if (pending === 'hold') {
      onDecision({ type: 'hold', note: reason })
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'rgba(15,23,42,0.55)' }}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="bg-white rounded-2xl shadow-2xl w-[640px] flex flex-col overflow-hidden" style={{ maxHeight: '92vh' }}>

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ backgroundColor: '#723d46' }}>
              <ShieldCheck className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-[15px] font-bold text-slate-900">{card.ep} — {card.title}</h2>
              <p className="text-[10px] text-slate-400">{GATE_NUMBER[gate]} — {GATE_LABEL[gate]} review · {card.type} · {card.duration}</p>
            </div>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-4">

          {/* Video player (mock) */}
          <div className="relative rounded-xl overflow-hidden bg-gradient-to-br from-slate-800 via-slate-900 to-black aspect-video flex items-center justify-center">
            <button className="w-12 h-12 rounded-full bg-white/15 border border-white/30 flex items-center justify-center hover:bg-white/25 transition-colors">
              <Play className="w-5 h-5 text-white ml-0.5" fill="currentColor" />
            </button>
            <div className="absolute bottom-0 inset-x-0 bg-gradient-to-t from-black/80 to-transparent px-3 py-2">
              <p className="text-[10px] font-semibold text-white">{card.title} — Master Edit</p>
              <div className="h-1 bg-white/20 rounded-full mt-1.5 overflow-hidden">
                <div className="h-full bg-red-500 rounded-full" style={{ width: '38%' }} />
              </div>
            </div>
          </div>

          {card.flagReason && (
            <div className="bg-red-50 border border-red-200 rounded-lg px-3 py-2 text-[11px] text-red-700">
              <span className="font-bold">Flagged: </span>{card.flagReason}
            </div>
          )}

          {/* Checklist */}
          <div>
            <p className="text-[9px] font-bold text-slate-400 tracking-wider mb-2">{GATE_LABEL[gate].toUpperCase()} CHECKLIST</p>
            <div className="flex flex-col gap-1.5">
              {items.map(item => (
                <label key={item.id} className="flex items-center gap-2.5 border border-slate-200 rounded-lg px-3 py-2 cursor-pointer hover:bg-slate-50 transition-colors">
                  <input type="checkbox" checked={!!checked[item.id]} onChange={() => toggle(item.id)}
                    className="w-3.5 h-3.5 accent-emerald-600 shrink-0" />
                  <span className="text-[11px] text-slate-700">{item.label}</span>
                </label>
              ))}
            </div>
            {!allChecked && (
              <p className="text-[9px] text-amber-600 mt-1.5">All items must be checked before this gate can be approved.</p>
            )}
          </div>

          {/* Reviewer notes */}
          <div>
            <label className="text-[11px] font-semibold text-slate-700 block mb-1">Reviewer Notes</label>
            <textarea rows={3} value={notes} onChange={e => setNotes(e.target.value)} placeholder="Add notes for the next reviewer…" className={inputCls} />
          </div>

          {/* Pending action confirm panel */}
          {pending && (
            <div className="bg-slate-50 border border-slate-200 rounded-lg px-3.5 py-3 flex flex-col gap-2.5">
              {pending === 'reject' && gate === 'editorial' && (
                <div className="flex items-center gap-3 text-[11px] text-slate-700">
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input type="radio" checked={rejectTarget === 'legal'} onChange={() => setRejectTarget('legal')} className="accent-slate-800" />
                    Back to Gate 1 (Legal) with notes
                  </label>
                  <label className="flex items-center gap-1.5 cursor-pointer">
                    <input type="radio" checked={rejectTarget === 'postprod'} onChange={() => setRejectTarget('postprod')} className="accent-slate-800" />
                    Back to Fine Edit (content issue)
                  </label>
                </div>
              )}
              <label className="text-[10px] font-semibold text-slate-600">
                {pending === 'hold' ? 'Hold note (optional)' : 'Reason (mandatory)'}
              </label>
              <textarea rows={2} value={reason} onChange={e => setReason(e.target.value)}
                placeholder={pending === 'flag' ? 'Why does this need external legal opinion?' : pending === 'hold' ? 'e.g. hold until after election results…' : 'Explain the reason for this decision…'}
                className={inputCls} />
              <div className="flex items-center gap-2 justify-end">
                <button onClick={() => { setPending(null); setReason('') }} className="text-[10px] font-semibold text-slate-500 border border-slate-200 rounded px-3 py-1.5 hover:bg-white">
                  Cancel
                </button>
                <button
                  onClick={confirmPending}
                  disabled={pending !== 'hold' && !reason.trim()}
                  className="text-[10px] font-bold text-white bg-slate-800 rounded px-3 py-1.5 hover:bg-slate-900 disabled:opacity-40"
                >
                  Confirm
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Footer — gate-specific decisions */}
        {!pending && (
          <div className="flex items-center justify-between px-6 py-3.5 border-t border-slate-100 bg-slate-50 shrink-0 gap-2">
            {gate === 'legal' && (
              <>
                <button onClick={() => setPending('flag')}
                  className="flex items-center gap-1.5 text-[11px] font-bold text-red-600 border border-red-200 bg-white rounded-lg px-3 py-2 hover:bg-red-50">
                  <Flag className="w-3.5 h-3.5" /> Flag for Legal Opinion
                </button>
                <button onClick={() => setPending('reject')}
                  className="flex-1 text-[11px] font-semibold text-slate-600 border border-slate-200 bg-white rounded-lg px-3 py-2 hover:bg-slate-100">
                  Reject → Post-Production
                </button>
                <button onClick={() => onDecision({ type: 'approve' })} disabled={!allChecked}
                  className="flex items-center gap-1.5 text-[11px] font-bold text-white bg-green-600 rounded-lg px-4 py-2 hover:bg-green-700 disabled:opacity-40">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Approve → Gate 2
                </button>
              </>
            )}
            {gate === 'editorial' && (
              <>
                <button onClick={() => setPending('reject')}
                  className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 border border-slate-200 bg-white rounded-lg px-3 py-2 hover:bg-slate-100">
                  <RotateCcw className="w-3.5 h-3.5" /> Reject
                </button>
                <button onClick={() => setPending('request_changes')}
                  className="flex-1 text-[11px] font-bold text-amber-700 border border-amber-200 bg-amber-50 rounded-lg px-3 py-2 hover:bg-amber-100">
                  Request Changes → Post-Production
                </button>
                <button onClick={() => onDecision({ type: 'approve' })} disabled={!allChecked}
                  className="flex items-center gap-1.5 text-[11px] font-bold text-white bg-green-600 rounded-lg px-4 py-2 hover:bg-green-700 disabled:opacity-40">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Approve → Gate 3
                </button>
              </>
            )}
            {gate === 'management' && (
              <>
                <button onClick={() => setPending('reject')}
                  className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 border border-slate-200 bg-white rounded-lg px-3 py-2 hover:bg-slate-100">
                  Reject → Editorial
                </button>
                <button onClick={() => setPending('hold')}
                  className="flex-1 flex items-center justify-center gap-1.5 text-[11px] font-bold text-indigo-700 border border-indigo-200 bg-indigo-50 rounded-lg px-3 py-2 hover:bg-indigo-100">
                  <PauseCircle className="w-3.5 h-3.5" /> On Hold
                </button>
                <button onClick={() => onDecision({ type: 'approve' })} disabled={!allChecked}
                  className="flex items-center gap-1.5 text-[11px] font-bold text-white bg-green-600 rounded-lg px-4 py-2 hover:bg-green-700 disabled:opacity-40">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Final Approve → Broadcast Cleared
                </button>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
