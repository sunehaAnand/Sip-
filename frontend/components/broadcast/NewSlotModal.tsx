'use client'

import { useState } from 'react'
import {
  X, Search, Lock, Check, Sparkles, Paperclip, ChevronDown, ChevronLeft, ChevronRight,
  Youtube, Instagram, Facebook, Twitter, Linkedin, Music, MessageCircle, Send, Globe,
  CalendarClock, ListChecks,
} from 'lucide-react'
import {
  PLATFORMS, PLATFORM_LIMITS, VISIBILITY_OPTIONS, CLEARED_EPISODES, AI_SUGGESTIONS,
  emptyDraft, SCHEDULE_TODAY_LABEL,
  type Platform, type PlatformDraft, type ClearedEpisode, type ScheduleEntry, type AuditEvent,
} from '@/lib/broadcastSchedule'

const PLATFORM_ICON: Record<Platform, React.ReactNode> = {
  'YouTube':          <Youtube className="w-4 h-4" />,
  'YouTube Shorts':   <Youtube className="w-4 h-4" />,
  'X (Twitter)':      <Twitter className="w-4 h-4" />,
  'Facebook':         <Facebook className="w-4 h-4" />,
  'Instagram':        <Instagram className="w-4 h-4" />,
  'Instagram Reels':  <Instagram className="w-4 h-4" />,
  'LinkedIn':         <Linkedin className="w-4 h-4" />,
  'Spotify':          <Music className="w-4 h-4" />,
  'WhatsApp Channel': <MessageCircle className="w-4 h-4" />,
  'Telegram Channel': <Send className="w-4 h-4" />,
  'Website':          <Globe className="w-4 h-4" />,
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

const STEPS = ['Episode', 'Platforms', 'Timing', 'Content', 'AI Optimize', 'Review'] as const

const inputCls = 'h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors w-full'
const selectCls = `${inputCls} bg-white appearance-none pr-8`

export interface NewSlotModalProps {
  /** Set when opened from the "cleared for publishing" notification (Way 1). Otherwise the publisher searches (Way 2). */
  prefillEpisode?: ClearedEpisode
  onClose: () => void
  onScheduled: (entries: ScheduleEntry[], audit: AuditEvent[]) => void
}

export default function NewSlotModal({ prefillEpisode, onClose, onScheduled }: NewSlotModalProps) {
  const [step, setStep] = useState(0)
  const [episode, setEpisode] = useState<ClearedEpisode | null>(prefillEpisode ?? null)
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<Platform[]>([])
  const [drafts, setDrafts] = useState<Record<string, PlatformDraft>>({})
  const [contentTab, setContentTab] = useState<Platform | null>(null)
  const [aiApplied, setAiApplied] = useState<Set<Platform>>(new Set())

  const matches = CLEARED_EPISODES.filter(e =>
    e.title.toLowerCase().includes(search.toLowerCase()) || e.id.toLowerCase().includes(search.toLowerCase()))

  function toggleEpisode(e: ClearedEpisode) {
    setEpisode(e)
  }

  function togglePlatform(p: Platform) {
    setSelected(cur => {
      const on = cur.includes(p)
      const next = on ? cur.filter(x => x !== p) : [...cur, p]
      setDrafts(d => {
        if (on) {
          const { [p]: _drop, ...rest } = d
          return rest
        }
        return { ...d, [p]: emptyDraft(p, todayIso(), episode?.title ?? '') }
      })
      if (!on && !contentTab) setContentTab(p)
      return next
    })
  }

  function updateDraft(p: Platform, patch: Partial<PlatformDraft>) {
    setDrafts(d => ({ ...d, [p]: { ...d[p], ...patch } }))
  }

  function applyAiSuggestion(p: Platform) {
    const s = AI_SUGGESTIONS[p]
    updateDraft(p, { time: s.bestTime, tags: s.hashtags.join(' ') })
    setAiApplied(cur => new Set(cur).add(p))
  }

  function applyAllAi() {
    selected.forEach(applyAiSuggestion)
  }

  function canAdvance(): boolean {
    if (step === 0) return !!episode
    if (step === 1) return selected.length > 0
    if (step === 2) return selected.every(p => drafts[p]?.time)
    if (step === 3) return selected.every(p => drafts[p]?.title?.trim())
    return true
  }

  function handleScheduleAll() {
    if (!episode) return
    const entries: ScheduleEntry[] = selected.map((p, i) => ({
      id: `new-${Date.now()}-${i}`,
      time: drafts[p].time,
      platform: p,
      episodeId: episode.id,
      episodeTitle: episode.title,
      type: episode.type,
      duration: episode.duration,
      viewers: '—',
      status: 'SCHEDULED',
    }))
    const audit: AuditEvent[] = [
      { event: `${entries.length} publish jobs queued in Celery beat scheduler for ${episode.title}`, by: 'System', at: 'just now', isSystem: true },
      { event: `F2: Notification sent to producer — "${episode.title} scheduled across ${entries.length} platform${entries.length > 1 ? 's' : ''}"`, by: 'System', at: 'just now', isSystem: true },
      { event: `F5 audit log entry written for ${episode.title} schedule creation`, by: 'System', at: 'just now', isSystem: true },
    ]
    onScheduled(entries, audit)
  }

  const priorityOrder = [...selected].sort((a, b) => AI_SUGGESTIONS[a].priorityRank - AI_SUGGESTIONS[b].priorityRank)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'rgba(15,23,42,0.55)' }}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="bg-white rounded-2xl shadow-2xl w-[760px] flex flex-col overflow-hidden" style={{ maxHeight: '92vh' }}>

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0" style={{ backgroundColor: '#723d46' }}>
              <CalendarClock className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-[15px] font-bold text-slate-900">New Publish Slot</h2>
              <p className="text-[10px] text-slate-400">M11 Publishing · schedule a cleared episode across distribution platforms</p>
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

          {/* STEP 0 — Episode */}
          {step === 0 && (
            <div className="flex flex-col gap-4">
              {prefillEpisode && (
                <div className="flex items-center gap-2 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 text-[11px] text-amber-800">
                  <Lock className="w-3.5 h-3.5 shrink-0" />
                  Opened from notification — form pre-filled with <strong>{prefillEpisode.title}</strong>.
                </div>
              )}
              {!prefillEpisode && (
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
                  <input value={search} onChange={e => setSearch(e.target.value)}
                    placeholder="Search cleared episodes by title or ID…"
                    className={`${inputCls} pl-9`} />
                </div>
              )}
              <div className="flex flex-col gap-2">
                {matches.map(e => (
                  <button key={e.id} onClick={() => toggleEpisode(e)}
                    className={`flex items-center justify-between text-left px-3 py-2.5 rounded-lg border transition-colors ${
                      episode?.id === e.id ? 'border-[#723d46] bg-[#723d46]/5' : 'border-slate-200 hover:bg-slate-50'
                    }`}>
                    <div>
                      <p className="text-[12px] font-semibold text-slate-800">{e.title}</p>
                      <p className="text-[9px] text-slate-400 mt-0.5">{e.id} · {e.type} · {e.duration} · Cleared {e.clearedAt}</p>
                    </div>
                    <span className="text-[9px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 rounded px-2 py-0.5">BROADCAST CLEARED</span>
                  </button>
                ))}
                {matches.length === 0 && (
                  <p className="text-[11px] text-slate-400 text-center py-6">No cleared episodes match your search.</p>
                )}
              </div>
            </div>
          )}

          {/* STEP 1 — Select Platforms */}
          {step === 1 && (
            <div className="flex flex-col gap-3">
              <p className="text-[11px] text-slate-500">Toggle on the platforms this episode should publish to.</p>
              <div className="grid grid-cols-3 gap-2.5">
                {PLATFORMS.map(p => {
                  const on = selected.includes(p)
                  return (
                    <button key={p} onClick={() => togglePlatform(p)}
                      className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg border text-left transition-colors ${
                        on ? PLATFORM_COLOR[p] : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                      }`}>
                      {PLATFORM_ICON[p]}
                      <span className="text-[11px] font-semibold flex-1">{p}</span>
                      {on && <Check className="w-3.5 h-3.5" />}
                    </button>
                  )
                })}
              </div>
              <p className="text-[10px] text-slate-400">{selected.length} of 11 platforms selected</p>
            </div>
          )}

          {/* STEP 2 — Set Publish Time per Platform */}
          {step === 2 && (
            <div className="flex flex-col gap-2">
              <p className="text-[11px] text-slate-500 mb-1">Each platform can publish at a different date/time (IST).</p>
              {selected.map(p => (
                <div key={p} className="grid grid-cols-[1fr_140px_120px] gap-2 items-center border border-slate-200 rounded-lg px-3 py-2">
                  <div className={`flex items-center gap-2 text-[11px] font-semibold ${PLATFORM_COLOR[p].split(' ')[0]}`}>
                    {PLATFORM_ICON[p]} {p}
                  </div>
                  <input type="date" value={drafts[p]?.date ?? ''} onChange={e => updateDraft(p, { date: e.target.value })} className={inputCls} />
                  <input type="time" value={drafts[p]?.time ?? ''} onChange={e => updateDraft(p, { time: e.target.value })} className={inputCls} />
                </div>
              ))}
              <p className="text-[9px] text-slate-400 mt-1">Times shown in IST.</p>
            </div>
          )}

          {/* STEP 3 — Per-Platform Content */}
          {step === 3 && contentTab && (
            <div className="flex flex-col gap-4">
              <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
                {selected.map(p => (
                  <button key={p} onClick={() => setContentTab(p)}
                    className={`flex items-center gap-1.5 text-[10px] font-semibold px-2.5 py-1.5 rounded-full border shrink-0 transition-colors ${
                      contentTab === p ? 'text-white border-transparent' : 'text-slate-500 border-slate-200 hover:bg-slate-50'
                    }`}
                    style={contentTab === p ? { backgroundColor: '#723d46' } : undefined}>
                    {PLATFORM_ICON[p]} {p}
                    {drafts[p]?.title?.trim() && <Check className="w-3 h-3" />}
                  </button>
                ))}
              </div>

              <div className="flex flex-col gap-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-[11px] font-semibold text-slate-700">Title <span className="text-red-500">*</span></label>
                    <span className={`text-[9px] ${(drafts[contentTab]?.title.length ?? 0) > PLATFORM_LIMITS[contentTab].title ? 'text-red-500' : 'text-slate-400'}`}>
                      {drafts[contentTab]?.title.length ?? 0} / {PLATFORM_LIMITS[contentTab].title}
                    </span>
                  </div>
                  <input value={drafts[contentTab]?.title ?? ''} onChange={e => updateDraft(contentTab, { title: e.target.value })} className={inputCls} />
                </div>

                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-[11px] font-semibold text-slate-700">Description / Caption</label>
                    <span className={`text-[9px] ${(drafts[contentTab]?.description.length ?? 0) > PLATFORM_LIMITS[contentTab].caption ? 'text-red-500' : 'text-slate-400'}`}>
                      {drafts[contentTab]?.description.length ?? 0} / {PLATFORM_LIMITS[contentTab].caption}
                    </span>
                  </div>
                  <textarea rows={3} value={drafts[contentTab]?.description ?? ''} onChange={e => updateDraft(contentTab, { description: e.target.value })}
                    className="border border-slate-200 rounded-lg px-3 py-2 text-[12px] text-slate-800 placeholder:text-slate-400 resize-none focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors leading-relaxed w-full" />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-[11px] font-semibold text-slate-700 block mb-1">Thumbnail Image</label>
                    <label className="h-8 flex items-center gap-1.5 border border-dashed border-slate-300 rounded-lg px-3 text-[11px] text-slate-500 cursor-pointer hover:bg-slate-50 transition-colors">
                      <Paperclip className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                      <span className="truncate">{drafts[contentTab]?.thumbnailName || 'Choose a file…'}</span>
                      <input type="file" accept="image/*" className="hidden"
                        onChange={e => updateDraft(contentTab, { thumbnailName: e.target.files?.[0]?.name ?? '' })} />
                    </label>
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold text-slate-700 block mb-1">Visibility</label>
                    <div className="relative">
                      <select value={drafts[contentTab]?.visibility} onChange={e => updateDraft(contentTab, { visibility: e.target.value as PlatformDraft['visibility'] })} className={selectCls}>
                        {VISIBILITY_OPTIONS.map(v => <option key={v}>{v}</option>)}
                      </select>
                      <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
                    </div>
                  </div>
                </div>

                <div>
                  <label className="text-[11px] font-semibold text-slate-700 block mb-1">Tags / Hashtags</label>
                  <input value={drafts[contentTab]?.tags ?? ''} onChange={e => updateDraft(contentTab, { tags: e.target.value })}
                    placeholder="#UrbanPulse #Politikos" className={inputCls} />
                </div>
              </div>
            </div>
          )}

          {/* STEP 4 — AI Optimize (optional) */}
          {step === 4 && (
            <div className="flex flex-col gap-4">
              <div className="flex items-center justify-between">
                <p className="text-[11px] text-slate-500">Optional — AI suggests best publish time, hashtags, and platform priority based on past performance.</p>
                <button onClick={applyAllAi}
                  className="flex items-center gap-1.5 text-[10px] font-semibold text-indigo-700 bg-indigo-50 border border-indigo-200 rounded px-3 py-1.5 hover:bg-indigo-100 shrink-0">
                  <Sparkles className="w-3 h-3" /> Apply to All
                </button>
              </div>

              <div className="flex flex-col gap-2">
                {selected.map(p => {
                  const s = AI_SUGGESTIONS[p]
                  const applied = aiApplied.has(p)
                  return (
                    <div key={p} className="flex items-center justify-between border border-slate-200 rounded-lg px-3 py-2.5">
                      <div className="flex items-center gap-2.5">
                        <span className={PLATFORM_COLOR[p].split(' ')[0]}>{PLATFORM_ICON[p]}</span>
                        <div>
                          <p className="text-[11px] font-semibold text-slate-800">{p}</p>
                          <p className="text-[9px] text-slate-400 mt-0.5">
                            Suggested {s.bestTime} IST{s.hashtags.length > 0 && <> · {s.hashtags.join(' ')}</>}
                          </p>
                        </div>
                      </div>
                      <button onClick={() => applyAiSuggestion(p)}
                        className={`text-[10px] font-semibold rounded px-2.5 py-1 border transition-colors ${
                          applied ? 'text-emerald-700 bg-emerald-50 border-emerald-200' : 'text-slate-600 border-slate-200 hover:bg-slate-50'
                        }`}>
                        {applied ? <span className="flex items-center gap-1"><Check className="w-3 h-3" /> Applied</span> : 'Accept'}
                      </button>
                    </div>
                  )
                })}
              </div>

              <div className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2.5">
                <div className="flex items-center gap-1.5 mb-1.5">
                  <ListChecks className="w-3.5 h-3.5 text-slate-500" />
                  <span className="text-[10px] font-bold text-slate-700">Recommended Platform Priority Order</span>
                </div>
                <div className="flex items-center gap-1.5 flex-wrap">
                  {priorityOrder.map((p, i) => (
                    <span key={p} className="text-[9px] font-semibold text-slate-600 bg-white border border-slate-200 rounded px-2 py-1">
                      {i + 1}. {p}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 5 — Review & Schedule */}
          {step === 5 && episode && (
            <div className="flex flex-col gap-3">
              <div className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2.5">
                <p className="text-[12px] font-bold text-slate-800">{episode.title}</p>
                <p className="text-[9px] text-slate-400 mt-0.5">{episode.id} · {episode.type} · {episode.duration}</p>
              </div>
              <div className="border border-slate-200 rounded-lg overflow-hidden">
                <div className="grid px-3 py-2 bg-slate-50 border-b border-slate-200 text-[9px] font-bold text-slate-400 tracking-wider"
                  style={{ gridTemplateColumns: '1.4fr 90px 70px 90px 1fr' }}>
                  {['Platform', 'Date', 'Time', 'Visibility', 'Title'].map(h => <span key={h}>{h}</span>)}
                </div>
                <div className="divide-y divide-slate-100">
                  {selected.map(p => (
                    <div key={p} className="grid items-center px-3 py-2" style={{ gridTemplateColumns: '1.4fr 90px 70px 90px 1fr' }}>
                      <span className={`flex items-center gap-1.5 text-[11px] font-semibold ${PLATFORM_COLOR[p].split(' ')[0]}`}>
                        {PLATFORM_ICON[p]} {p}
                      </span>
                      <span className="text-[10px] text-slate-600">{drafts[p]?.date || '—'}</span>
                      <span className="text-[10px] text-slate-600">{drafts[p]?.time || '—'}</span>
                      <span className="text-[10px] text-slate-600">{drafts[p]?.visibility}</span>
                      <span className="text-[10px] text-slate-600 truncate">{drafts[p]?.title}</span>
                    </div>
                  ))}
                </div>
              </div>
              <p className="text-[9px] text-slate-400">
                Scheduling will queue {selected.length} publish job{selected.length > 1 ? 's' : ''} in the Celery beat scheduler, notify the producer via F2, and write an F5 audit log entry.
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
            <button type="button" onClick={handleScheduleAll}
              className="h-8 px-5 rounded-lg text-[12px] font-semibold text-white hover:opacity-90 transition-opacity"
              style={{ backgroundColor: '#723d46' }}>
              Schedule All
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}
