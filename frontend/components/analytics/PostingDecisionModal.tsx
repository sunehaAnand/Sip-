'use client'

import { useState } from 'react'
import {
  X, Check, ChevronLeft, ChevronRight, Youtube, Instagram, Facebook, Twitter,
  Linkedin, Music, MessageCircle, Send, Globe, ShieldAlert, Lock, ClipboardList,
} from 'lucide-react'
import {
  JUSTIFICATION_REASONS, PRIORITIES, OVERRIDE_TYPES, PLATFORMS, CLEARED_EPISODES,
  CURRENT_USER, EDITORIAL_LEAD, TODAY_LABEL, emptyOverride,
  type JustificationReason, type Priority, type Platform, type ClearedEpisode,
  type OverrideInfo, type PostingDecision, type DecisionStatus,
} from '@/lib/postingDecisions'

const PLATFORM_ICON: Record<Platform, React.ReactNode> = {
  'YouTube':          <Youtube className="w-3.5 h-3.5" />,
  'YouTube Shorts':   <Youtube className="w-3.5 h-3.5" />,
  'X (Twitter)':      <Twitter className="w-3.5 h-3.5" />,
  'Facebook':         <Facebook className="w-3.5 h-3.5" />,
  'Instagram':        <Instagram className="w-3.5 h-3.5" />,
  'Instagram Reels':  <Instagram className="w-3.5 h-3.5" />,
  'LinkedIn':         <Linkedin className="w-3.5 h-3.5" />,
  'Spotify':          <Music className="w-3.5 h-3.5" />,
  'WhatsApp Channel': <MessageCircle className="w-3.5 h-3.5" />,
  'Telegram Channel': <Send className="w-3.5 h-3.5" />,
  'Website':          <Globe className="w-3.5 h-3.5" />,
}
const PLATFORM_COLOR: Record<Platform, string> = {
  'YouTube':          'text-red-600 bg-red-50 border-red-200',
  'YouTube Shorts':   'text-red-600 bg-red-50 border-red-200',
  'X (Twitter)':      'text-slate-800 bg-slate-100 border-slate-300',
  'Facebook':         'text-blue-600 bg-blue-50 border-blue-200',
  'Instagram':        'text-pink-600 bg-pink-50 border-pink-200',
  'Instagram Reels':  'text-pink-600 bg-pink-50 border-pink-200',
  'LinkedIn':         'text-blue-700 bg-blue-50 border-blue-200',
  'Spotify':          'text-green-600 bg-green-50 border-green-200',
  'WhatsApp Channel': 'text-green-600 bg-green-50 border-green-200',
  'Telegram Channel': 'text-sky-600 bg-sky-50 border-sky-200',
  'Website':          'text-slate-600 bg-slate-100 border-slate-300',
}
const PRIORITY_STYLE: Record<Priority, string> = {
  Urgent: 'bg-red-600 text-white border-red-600',
  High:   'bg-amber-500 text-white border-amber-500',
  Normal: 'bg-slate-800 text-white border-slate-800',
  Low:    'bg-white text-slate-600 border-slate-300',
}

const STEPS = ['Decision', 'Override Check', 'Review & Submit'] as const

const inputCls = 'h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors w-full'
const selectCls = `${inputCls} bg-white appearance-none pr-8`
const textareaCls = 'border border-slate-200 rounded-lg px-3 py-2 text-[12px] text-slate-800 placeholder:text-slate-400 resize-none focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors leading-relaxed w-full'

export interface PostingDecisionModalProps {
  prefillEpisode?: ClearedEpisode
  onClose: () => void
  onSubmit: (decision: PostingDecision) => void
}

let seq = 0
function nextId() { seq += 1; return `pd-new-${Date.now()}-${seq}` }

export default function PostingDecisionModal({ prefillEpisode, onClose, onSubmit }: PostingDecisionModalProps) {
  const [step, setStep] = useState(0)
  const [episode, setEpisode] = useState<ClearedEpisode | null>(prefillEpisode ?? null)
  const [justification, setJustification] = useState<JustificationReason>('Editorial Value')
  const [otherText, setOtherText] = useState('')
  const [description, setDescription] = useState('')
  const [platforms, setPlatforms] = useState<Platform[]>([])
  const [priority, setPriority] = useState<Priority>('Normal')

  const [needsOverride, setNeedsOverride] = useState<boolean | null>(null)
  const [override, setOverride] = useState<OverrideInfo>(emptyOverride())

  function togglePlatform(p: Platform) {
    setPlatforms(cur => cur.includes(p) ? cur.filter(x => x !== p) : [...cur, p])
  }

  function canAdvance(): boolean {
    if (step === 0) {
      return !!episode && !!description.trim() && platforms.length > 0 &&
        (justification !== 'Other' || !!otherText.trim())
    }
    if (step === 1) {
      if (needsOverride === null) return false
      if (needsOverride === false) return true
      return !!override.reason.trim()
    }
    return true
  }

  function handleSubmit() {
    if (!episode) return
    const status: DecisionStatus = needsOverride ? 'Pending Override Approval' : 'Logged'
    const decision: PostingDecision = {
      id: nextId(),
      episodeId: episode.id,
      episodeTitle: episode.title,
      justification,
      otherJustificationText: justification === 'Other' ? otherText : undefined,
      description,
      platforms,
      priority,
      decidedBy: CURRENT_USER,
      decidedAt: 'just now',
      override: needsOverride ? { ...override, status: 'pending' } : undefined,
      status,
    }
    onSubmit(decision)
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'rgba(15,23,42,0.55)' }}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="bg-white rounded-2xl shadow-2xl w-[680px] flex flex-col overflow-hidden" style={{ maxHeight: '92vh' }}>

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ backgroundColor: '#723d46' }}>
              <ClipboardList className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-[15px] font-bold text-slate-900">New Posting Decision</h2>
              <p className="text-[10px] text-slate-400">M12 · required before an episode can be scheduled</p>
            </div>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Stepper */}
        <div className="flex items-center px-6 py-3 border-b border-slate-100 shrink-0 gap-1 overflow-x-auto">
          {STEPS.map((label, i) => (
            <div key={label} className="flex items-center gap-1 shrink-0">
              <button
                onClick={() => i < step && setStep(i)}
                disabled={i > step}
                className={`flex items-center gap-1.5 text-[10px] font-semibold px-2.5 py-1 rounded-full transition-colors ${
                  i === step ? 'text-white' : i < step ? 'text-emerald-700 bg-emerald-50 hover:bg-emerald-100' : 'text-slate-400 bg-slate-50'
                }`}
                style={i === step ? { backgroundColor: '#723d46' } : undefined}
              >
                {i < step ? <Check className="w-3 h-3" /> : <span>{i + 1}</span>}
                {label}
              </button>
              {i < STEPS.length - 1 && <span className="w-3 h-px bg-slate-200" />}
            </div>
          ))}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-6 py-5">

          {/* STEP 0 — Decision form */}
          {step === 0 && (
            <div className="flex flex-col gap-4">
              <div>
                <label className="text-[11px] font-semibold text-slate-700 block mb-1">Episode <span className="text-red-500">*</span></label>
                {prefillEpisode ? (
                  <div className="flex items-center gap-2 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-[11px] text-amber-800">
                    <Lock className="w-3.5 h-3.5 shrink-0" /> <strong>{prefillEpisode.title}</strong> ({prefillEpisode.id}) — pre-filled from Approval Board clearance.
                  </div>
                ) : (
                  <div className="relative">
                    <select value={episode?.id ?? ''} onChange={e => setEpisode(CLEARED_EPISODES.find(x => x.id === e.target.value) ?? null)} className={selectCls}>
                      <option value="">Select a cleared episode…</option>
                      {CLEARED_EPISODES.map(ep => <option key={ep.id} value={ep.id}>{ep.title} ({ep.id})</option>)}
                    </select>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-[11px] font-semibold text-slate-700 block mb-1">Decided By</label>
                  <input value={CURRENT_USER} disabled className={`${inputCls} bg-slate-50 text-slate-500`} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-700 block mb-1">Decision Date</label>
                  <input value={TODAY_LABEL} disabled className={`${inputCls} bg-slate-50 text-slate-500`} />
                </div>
              </div>

              <div>
                <label className="text-[11px] font-semibold text-slate-700 block mb-1">Justification Reason <span className="text-red-500">*</span></label>
                <div className="relative">
                  <select value={justification} onChange={e => setJustification(e.target.value as JustificationReason)} className={selectCls}>
                    {JUSTIFICATION_REASONS.map(r => <option key={r} value={r}>{r}</option>)}
                  </select>
                </div>
                {justification === 'Other' && (
                  <input value={otherText} onChange={e => setOtherText(e.target.value)} placeholder="Describe the reason…"
                    className={`${inputCls} mt-2`} />
                )}
              </div>

              <div>
                <label className="text-[11px] font-semibold text-slate-700 block mb-1">Reason Description <span className="text-red-500">*</span></label>
                <textarea rows={3} value={description} onChange={e => setDescription(e.target.value)}
                  placeholder="Explain why this episode is being published now…" className={textareaCls} />
              </div>

              <div>
                <label className="text-[11px] font-semibold text-slate-700 block mb-1">Platforms <span className="text-red-500">*</span></label>
                <div className="grid grid-cols-3 gap-2">
                  {PLATFORMS.map(p => {
                    const on = platforms.includes(p)
                    return (
                      <button key={p} type="button" onClick={() => togglePlatform(p)}
                        className={`flex items-center gap-2 px-2.5 py-2 rounded-lg border text-left transition-colors ${on ? PLATFORM_COLOR[p] : 'border-slate-200 text-slate-500 hover:bg-slate-50'}`}>
                        {PLATFORM_ICON[p]}
                        <span className="text-[10px] font-semibold flex-1">{p}</span>
                        {on && <Check className="w-3 h-3" />}
                      </button>
                    )
                  })}
                </div>
                <p className="text-[9px] text-slate-400 mt-1">{platforms.length} of {PLATFORMS.length} platforms selected</p>
              </div>

              <div>
                <label className="text-[11px] font-semibold text-slate-700 block mb-1">Priority <span className="text-red-500">*</span></label>
                <div className="flex items-center gap-2">
                  {PRIORITIES.map(p => (
                    <button key={p} type="button" onClick={() => setPriority(p)}
                      className={`text-[10px] font-bold px-3 py-1.5 rounded-lg border transition-colors ${priority === p ? PRIORITY_STYLE[p] : 'border-slate-200 text-slate-500 hover:bg-slate-50'}`}>
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 1 — Override check */}
          {step === 1 && (
            <div className="flex flex-col gap-4">
              <p className="text-[11px] text-slate-500">Is this an emergency override that bypasses the Broadcast Approval Board (M10)?</p>
              <div className="flex items-center gap-2">
                <button type="button" onClick={() => setNeedsOverride(false)}
                  className={`text-[11px] font-semibold px-4 py-2 rounded-lg border transition-colors ${needsOverride === false ? 'bg-slate-800 text-white border-slate-800' : 'border-slate-200 text-slate-600 hover:bg-slate-50'}`}>
                  No — normal flow
                </button>
                <button type="button" onClick={() => setNeedsOverride(true)}
                  className={`flex items-center gap-1.5 text-[11px] font-semibold px-4 py-2 rounded-lg border transition-colors ${needsOverride === true ? 'bg-red-600 text-white border-red-600' : 'border-red-200 text-red-600 hover:bg-red-50'}`}>
                  <ShieldAlert className="w-3.5 h-3.5" /> Yes — emergency override
                </button>
              </div>

              {needsOverride === false && (
                <div className="bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2 text-[11px] text-emerald-800">
                  No override needed — this decision will be logged and the episode moves straight to Broadcast Schedule once submitted.
                </div>
              )}

              {needsOverride === true && (
                <div className="flex flex-col gap-3">
                  <div className="bg-red-50 border border-red-200 rounded-lg px-3 py-2 text-[11px] text-red-700">
                    Overrides require secondary approval from the Editorial Lead ({EDITORIAL_LEAD}). An F2 notification fires to them immediately, and this decision is flagged in the F5 audit log.
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold text-slate-700 block mb-1">Override Type <span className="text-red-500">*</span></label>
                    <div className="relative">
                      <select value={override.type} onChange={e => setOverride(o => ({ ...o, type: e.target.value as typeof o.type }))} className={selectCls}>
                        {OVERRIDE_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                      </select>
                    </div>
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold text-slate-700 block mb-1">Override Reason <span className="text-red-500">*</span></label>
                    <textarea rows={3} value={override.reason} onChange={e => setOverride(o => ({ ...o, reason: e.target.value }))}
                      placeholder="Explain why the Approval Board is being bypassed…" className={textareaCls} />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* STEP 2 — Review & submit */}
          {step === 2 && episode && (
            <div className="flex flex-col gap-3">
              <div className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2.5">
                <p className="text-[12px] font-bold text-slate-800">{episode.title}</p>
                <p className="text-[9px] text-slate-400 mt-0.5">{episode.id} · {episode.type} · {episode.duration}</p>
              </div>
              <div className="grid grid-cols-2 gap-3 text-[11px]">
                <div><span className="text-slate-400">Justification: </span><span className="font-semibold text-slate-800">{justification}{justification === 'Other' ? ` — ${otherText}` : ''}</span></div>
                <div><span className="text-slate-400">Priority: </span><span className="font-semibold text-slate-800">{priority}</span></div>
                <div><span className="text-slate-400">Decided by: </span><span className="font-semibold text-slate-800">{CURRENT_USER}</span></div>
                <div><span className="text-slate-400">Date: </span><span className="font-semibold text-slate-800">{TODAY_LABEL}</span></div>
              </div>
              <div>
                <p className="text-[10px] text-slate-400 mb-1">Reason description</p>
                <p className="text-[11px] text-slate-700 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 leading-relaxed">{description}</p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400 mb-1">Platforms ({platforms.length})</p>
                <div className="flex flex-wrap gap-1.5">
                  {platforms.map(p => (
                    <span key={p} className={`flex items-center gap-1 text-[9px] font-semibold border rounded px-2 py-1 ${PLATFORM_COLOR[p]}`}>{PLATFORM_ICON[p]} {p}</span>
                  ))}
                </div>
              </div>
              {needsOverride && (
                <div className="bg-red-50 border border-red-200 rounded-lg px-3 py-2.5">
                  <p className="text-[10px] font-bold text-red-700 flex items-center gap-1.5"><ShieldAlert className="w-3.5 h-3.5" /> Emergency Override — {override.type}</p>
                  <p className="text-[10px] text-red-600 mt-1 leading-relaxed">{override.reason}</p>
                  <p className="text-[9px] text-red-500 mt-1.5">Awaiting secondary approval from {EDITORIAL_LEAD} before this decision is fully cleared.</p>
                </div>
              )}
              <p className="text-[9px] text-slate-400">
                Submitting writes an immutable F5 audit entry. This decision cannot be edited once logged{needsOverride ? '; the episode will move to Schedule once the override is approved.' : ', and the episode moves to Broadcast Schedule immediately.'}
              </p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-3.5 border-t border-slate-100 bg-slate-50 shrink-0">
          <button type="button" onClick={step === 0 ? onClose : () => setStep(s => s - 1)}
            className="h-8 px-4 rounded-lg text-[12px] font-medium text-slate-600 border border-slate-200 bg-white hover:bg-slate-50 transition-colors flex items-center gap-1">
            <ChevronLeft className="w-3.5 h-3.5" /> {step === 0 ? 'Cancel' : 'Back'}
          </button>
          {step < STEPS.length - 1 ? (
            <button type="button" disabled={!canAdvance()} onClick={() => setStep(s => s + 1)}
              className="h-8 px-5 rounded-lg text-[12px] font-semibold text-white hover:opacity-90 transition-opacity disabled:opacity-40 flex items-center gap-1"
              style={{ backgroundColor: '#723d46' }}>
              Next <ChevronRight className="w-3.5 h-3.5" />
            </button>
          ) : (
            <button type="button" onClick={handleSubmit}
              className="h-8 px-5 rounded-lg text-[12px] font-semibold text-white hover:opacity-90 transition-opacity"
              style={{ backgroundColor: '#723d46' }}>
              Submit Decision
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
