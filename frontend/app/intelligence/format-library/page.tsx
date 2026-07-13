'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  Plus, Search, Sparkles, X, Layers, Clock, Hash, FileText,
  GripVertical, History, Archive, ArrowUpRight, Pencil, Users,
} from 'lucide-react'
import FormatCard from '@/components/intelligence/FormatCard'
import {
  loadAuditLog, appendAuditEntries, FORMAT_TO_BRIEF_KEY,
  type FormatAuditEntry,
} from '@/lib/formatLibrary'
import { TRENDS_ACTIVE_TOPIC_KEY } from '@/lib/trends'
import { formatFullDate } from '@/lib/dataBank'
import {
  useShowFormats, useShowFormatHistory, useCreateShowFormat, useUpdateShowFormat,
  useDeactivateShowFormat, useSuggestShowFormat,
  type ApiShowFormat, type ApiShowFormatSegment,
} from '@/lib/api/showFormats'

const DURATION_FILTERS = ['All', '≤ 15min', '15-30min', '30min+']
const BEST_FOR_OPTIONS = [
  'Breaking news', 'Policy debate', 'Expert interview', 'Multi-perspective',
  'Evergreen content', 'Investigative story', 'Field reporting', 'Live coverage',
  'Educational explainer', 'Cultural feature',
]

// No icon field on the backend model — derive a reasonable one from
// format_type/name so cards don't all look identical.
const ICON_KEYWORDS: [RegExp, string][] = [
  [/interview/i, '🎤'], [/panel/i, '💬'], [/debate/i, '🗣️'], [/breaking|news/i, '⚡'],
  [/documentary/i, '📖'], [/explainer/i, '🎯'], [/magazine/i, '📰'],
]
function iconFor(formatType: string, name: string): string {
  const hay = `${formatType} ${name}`
  for (const [re, icon] of ICON_KEYWORDS) if (re.test(hay)) return icon
  return '🎬'
}

function bestForChips(bestFor: string): string[] {
  return bestFor.split(',').map(s => s.trim()).filter(Boolean)
}

function matchesDuration(fmt: ApiShowFormat, filter: string): boolean {
  if (filter === 'All') return true
  if (filter === '≤ 15min') return fmt.ideal_duration_max <= 15
  if (filter === '15-30min') return fmt.ideal_duration_min < 30 && fmt.ideal_duration_max >= 15
  if (filter === '30min+') return fmt.ideal_duration_max > 30
  return true
}

/* ── Drag-reorder segment editor ─────────────────────────── */
interface EditableSegment extends ApiShowFormatSegment { key: string }

function SegmentEditor({ segments, onChange }: { segments: EditableSegment[]; onChange: (s: EditableSegment[]) => void }) {
  const [dragIndex, setDragIndex] = useState<number | null>(null)

  const handleDrop = (index: number) => {
    if (dragIndex === null || dragIndex === index) return
    const next = [...segments]
    const [moved] = next.splice(dragIndex, 1)
    next.splice(index, 0, moved)
    onChange(next)
    setDragIndex(null)
  }
  const update = (key: string, patch: Partial<EditableSegment>) => onChange(segments.map(s => s.key === key ? { ...s, ...patch } : s))
  const remove = (key: string) => onChange(segments.filter(s => s.key !== key))
  const add = () => onChange([...segments, { key: `seg-new-${Date.now()}`, name: '', duration_min: 5, description: '' }])

  return (
    <div className="flex flex-col gap-1.5">
      {segments.map((s, i) => (
        <div
          key={s.key}
          draggable
          onDragStart={() => setDragIndex(i)}
          onDragOver={e => e.preventDefault()}
          onDrop={() => handleDrop(i)}
          className="flex items-start gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5 cursor-move"
        >
          <GripVertical className="w-3.5 h-3.5 text-slate-300 shrink-0 mt-1.5" />
          <span className="text-[9px] text-slate-400 w-4 shrink-0 mt-1.5">{i + 1}</span>
          <div className="flex-1 flex flex-col gap-1">
            <div className="flex items-center gap-2">
              <input
                value={s.name}
                onChange={e => update(s.key, { name: e.target.value })}
                placeholder="Segment name"
                className="flex-1 h-7 border border-slate-200 rounded px-2 text-[11px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500"
              />
              <input
                type="number" min={1} max={60}
                value={s.duration_min}
                onChange={e => update(s.key, { duration_min: Math.max(1, Number(e.target.value) || 1) })}
                className="w-14 h-7 border border-slate-200 rounded px-2 text-[11px] text-slate-800 focus:outline-none focus:border-amber-500"
              />
              <span className="text-[9px] text-slate-400 shrink-0">min</span>
              <button type="button" onClick={() => remove(s.key)} className="text-slate-300 hover:text-red-500 shrink-0">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
            <input
              value={s.description}
              onChange={e => update(s.key, { description: e.target.value })}
              placeholder="What happens in this segment…"
              className="h-6 border border-slate-200 rounded px-2 text-[10px] text-slate-600 placeholder:text-slate-400 focus:outline-none focus:border-amber-500"
            />
          </div>
        </div>
      ))}
      <button type="button" onClick={add} className="flex items-center justify-center gap-1 text-[10px] font-semibold text-slate-500 border border-dashed border-slate-300 rounded-lg py-1.5 hover:bg-slate-50">
        <Plus className="w-3 h-3" /> Add Segment
      </button>
      <p className="text-[9px] text-slate-400 flex items-center gap-1">
        Total: {segments.reduce((s, x) => s + x.duration_min, 0)} min · drag <GripVertical className="w-2.5 h-2.5" /> to reorder
      </p>
    </div>
  )
}

/* ── New / Edit Format modal ─────────────────────────────── */
interface FormatFormState {
  name: string; purpose: string; formatType: string
  durationMin: string; durationMax: string; guestMin: string; guestMax: string
  segments: EditableSegment[]; bestFor: string[]
}
const EMPTY_FORMAT_FORM: FormatFormState = {
  name: '', purpose: '', formatType: '', durationMin: '', durationMax: '', guestMin: '0', guestMax: '1',
  segments: [], bestFor: [],
}

function FormatModal({
  mode, initial, onClose, onSave, saving,
}: {
  mode: 'new' | 'edit'
  initial?: ApiShowFormat
  onClose: () => void
  onSave: (form: FormatFormState) => void
  saving: boolean
}) {
  const [form, setForm] = useState<FormatFormState>(initial ? {
    name: initial.name, purpose: initial.purpose, formatType: initial.format_type,
    durationMin: String(initial.ideal_duration_min), durationMax: String(initial.ideal_duration_max),
    guestMin: String(initial.guest_count_min), guestMax: String(initial.guest_count_max),
    segments: initial.segments.map((s, i) => ({ ...s, key: `seg-${i}` })),
    bestFor: bestForChips(initial.best_for),
  } : EMPTY_FORMAT_FORM)

  const toggleBestFor = (item: string) =>
    setForm(f => ({ ...f, bestFor: f.bestFor.includes(item) ? f.bestFor.filter(x => x !== item) : [...f.bestFor, item] }))

  const isValid = form.name.trim() && form.purpose.trim() && form.formatType.trim() && form.durationMin && form.durationMax && form.segments.length > 0

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!isValid) return
    onSave(form)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ backgroundColor: 'rgba(15,23,42,0.6)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white rounded-xl shadow-2xl w-[620px] max-h-[90vh] flex flex-col overflow-hidden">
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 shrink-0">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-slate-900 flex items-center justify-center">
              <Layers className="w-3.5 h-3.5 text-white" />
            </div>
            <div>
              <h2 className="text-[14px] font-semibold text-slate-900">{mode === 'edit' ? `Edit ${initial?.name}` : 'New Format'}</h2>
              <p className="text-[11px] text-slate-400">
                {mode === 'edit' ? `Current version v${initial?.version} — saving bumps the version` : 'Add a show format to the library'}
              </p>
            </div>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto px-5 py-4 flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-semibold text-slate-700">Format Name <span className="text-red-500">*</span></label>
            <input
              required type="text" placeholder="e.g. Live Debate"
              value={form.name}
              onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
              className="h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500/30"
            />
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-semibold text-slate-700 flex items-center gap-1.5">
              <FileText className="w-3 h-3 text-slate-400" /> Purpose <span className="text-red-500">*</span>
            </label>
            <input
              required type="text" placeholder="One-line description of this format…"
              value={form.purpose}
              onChange={e => setForm(f => ({ ...f, purpose: e.target.value }))}
              className="h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500/30"
            />
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-semibold text-slate-700">Format Type <span className="text-red-500">*</span></label>
            <input
              required type="text" placeholder="e.g. interview, panel, breaking-news…"
              value={form.formatType}
              onChange={e => setForm(f => ({ ...f, formatType: e.target.value }))}
              className="h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500/30"
            />
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-semibold text-slate-700 flex items-center gap-1.5">
              <Clock className="w-3 h-3 text-slate-400" /> Duration Range (minutes) <span className="text-red-500">*</span>
            </label>
            <div className="flex items-center gap-2">
              <input required type="number" min={1} placeholder="Min" value={form.durationMin}
                onChange={e => setForm(f => ({ ...f, durationMin: e.target.value }))}
                className="w-24 h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500" />
              <span className="text-[12px] text-slate-400">to</span>
              <input required type="number" min={1} placeholder="Max" value={form.durationMax}
                onChange={e => setForm(f => ({ ...f, durationMax: e.target.value }))}
                className="w-24 h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500" />
              <span className="text-[11px] text-slate-400">min</span>
            </div>
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-semibold text-slate-700 flex items-center gap-1.5">
              <Users className="w-3 h-3 text-slate-400" /> Guest Count Range
            </label>
            <div className="flex items-center gap-2">
              <input type="number" min={0} placeholder="Min" value={form.guestMin}
                onChange={e => setForm(f => ({ ...f, guestMin: e.target.value }))}
                className="w-24 h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500" />
              <span className="text-[12px] text-slate-400">to</span>
              <input type="number" min={0} placeholder="Max" value={form.guestMax}
                onChange={e => setForm(f => ({ ...f, guestMax: e.target.value }))}
                className="w-24 h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500" />
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-semibold text-slate-700 flex items-center gap-1.5">
              <Hash className="w-3 h-3 text-slate-400" /> Segment Schema <span className="text-red-500">*</span>
            </label>
            <SegmentEditor segments={form.segments} onChange={s => setForm(f => ({ ...f, segments: s }))} />
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-semibold text-slate-700">Best For</label>
            <div className="flex flex-wrap gap-1.5">
              {BEST_FOR_OPTIONS.map(opt => (
                <button key={opt} type="button" onClick={() => toggleBestFor(opt)}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-medium border transition-colors ${
                    form.bestFor.includes(opt) ? 'bg-slate-900 border-slate-900 text-white' : 'bg-slate-50 border-slate-200 text-slate-500 hover:border-slate-400 hover:text-slate-700'
                  }`}>
                  {opt}
                </button>
              ))}
            </div>
            <p className="text-[9px] text-slate-400">Stored as a single field on the backend — selections are joined into one comma-separated string.</p>
          </div>
        </form>

        <div className="flex items-center justify-between px-5 py-3.5 border-t border-slate-100 bg-slate-50 shrink-0">
          <p className="text-[10px] text-slate-400">Fields marked <span className="text-red-500">*</span> are required</p>
          <div className="flex items-center gap-2">
            <button type="button" onClick={onClose} className="h-8 px-4 rounded-lg text-[12px] font-medium text-slate-600 border border-slate-200 bg-white hover:bg-slate-50">Cancel</button>
            <button type="button" onClick={handleSubmit} disabled={!isValid || saving}
              className={`h-8 px-4 rounded-lg text-[12px] font-semibold transition-colors ${isValid && !saving ? 'text-white bg-slate-900 hover:bg-slate-700' : 'bg-slate-200 text-slate-400 cursor-not-allowed'}`}>
              {saving ? 'Saving…' : mode === 'edit' ? 'Save New Version' : 'Save Format'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

/* ── Detail drawer ───────────────────────────────────────── */
function FormatDetailDrawer({
  format, onClose, onEdit, onArchive, onUseInBrief,
}: {
  format: ApiShowFormat
  onClose: () => void
  onEdit: () => void
  onArchive: () => void
  onUseInBrief: () => void
}) {
  const { data: history } = useShowFormatHistory(format.id)

  return (
    <div className="fixed inset-0 z-50 flex justify-end" style={{ backgroundColor: 'rgba(15,23,42,0.4)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white w-[480px] h-full shadow-2xl flex flex-col">
        <div className="flex items-start justify-between px-5 py-4 border-b border-slate-200 shrink-0">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-lg bg-slate-100 flex items-center justify-center text-xl shrink-0">{iconFor(format.format_type, format.name)}</div>
            <div>
              <div className="flex items-center gap-1.5 flex-wrap">
                <h2 className="text-[15px] font-bold text-slate-900">{format.name}</h2>
                <span className="text-[9px] font-bold bg-slate-800 text-white px-1.5 py-0.5 rounded">v{format.version}</span>
                {!format.active && <span className="text-[9px] font-bold bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded">Archived</span>}
              </div>
              <p className="text-[11px] text-slate-400 mt-0.5">{format.purpose}</p>
            </div>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded hover:bg-slate-100 shrink-0">
            <X className="w-4 h-4 text-slate-400" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 flex flex-col gap-5">
          {/* Meta */}
          <div className="flex flex-wrap gap-2">
            <span className="text-[10px] font-medium text-slate-600 bg-slate-100 rounded px-2 py-1">{format.format_type}</span>
            <span className="text-[10px] font-medium text-slate-600 bg-slate-100 rounded px-2 py-1">{format.guest_count_min}–{format.guest_count_max} guests</span>
            {bestForChips(format.best_for).map(b => (
              <span key={b} className="text-[10px] font-medium text-slate-600 bg-slate-100 rounded px-2 py-1">{b}</span>
            ))}
          </div>

          {/* Segments */}
          <div>
            <p className="text-[9px] font-bold text-slate-400 tracking-widest mb-2">
              SEGMENT LIST · {format.segments.reduce((s, x) => s + x.duration_min, 0)} MIN TOTAL
            </p>
            <div className="flex flex-col gap-1">
              {format.segments.map((s, i) => (
                <div key={i} className="flex flex-col gap-0.5 text-[11px] text-slate-700 bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5">
                  <div className="flex items-center gap-2">
                    <span className="text-[9px] text-slate-400 w-4">{i + 1}</span>
                    <span className="flex-1 font-medium">{s.name}</span>
                    <span className="text-[10px] font-semibold text-slate-500">{s.duration_min} min</span>
                  </div>
                  {s.description && <p className="text-[10px] text-slate-500 pl-6">{s.description}</p>}
                </div>
              ))}
            </div>
          </div>

          {/* Version history — real snapshots from GET /show-formats/{id}/history */}
          <div>
            <p className="text-[9px] font-bold text-slate-400 tracking-widest mb-2 flex items-center gap-1">
              <History className="w-3 h-3" /> VERSION HISTORY — FROM BACKEND
            </p>
            {!history && <p className="text-[10px] text-slate-400">Loading…</p>}
            <div className="flex flex-col gap-2">
              {history?.slice().reverse().map((v) => (
                <div key={v.id} className="border-l-2 border-slate-200 pl-3">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-bold text-slate-700">v{v.version}</span>
                    <span className="text-[9px] text-slate-400">{formatFullDate(new Date(v.updated_at).getTime())}</span>
                  </div>
                  <p className="text-[10px] text-slate-500 mt-0.5">{v.purpose} · {v.segments.length} segments · {v.ideal_duration_min}-{v.ideal_duration_max} min</p>
                </div>
              ))}
            </div>
            <p className="text-[9px] text-slate-400 mt-1.5">No change-reason field exists on the backend model — each version only records what changed, not why.</p>
          </div>
        </div>

        <div className="flex items-center justify-between px-5 py-3.5 border-t border-slate-100 bg-slate-50 shrink-0">
          <div className="flex items-center gap-2">
            <button onClick={onEdit} className="flex items-center gap-1 text-[11px] font-semibold text-slate-600 border border-slate-200 rounded-lg px-3 py-1.5 hover:bg-white">
              <Pencil className="w-3 h-3" /> Edit
            </button>
            {format.active && (
              <button
                onClick={onArchive}
                className="flex items-center gap-1 text-[11px] font-semibold rounded-lg px-3 py-1.5 border text-red-600 border-red-200 hover:bg-red-50"
              >
                <Archive className="w-3 h-3" /> Archive
              </button>
            )}
          </div>
          <button
            onClick={onUseInBrief}
            disabled={!format.active}
            className={`flex items-center gap-1.5 text-[11px] font-bold rounded-lg px-4 py-1.5 transition-colors ${
              !format.active ? 'bg-slate-200 text-slate-400 cursor-not-allowed' : 'text-white hover:opacity-90'
            }`}
            style={!format.active ? {} : { backgroundColor: '#723d46' }}
          >
            Use in Brief <ArrowUpRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  )
}

/* ── Audit drawer ────────────────────────────────────────── */
function AuditDrawer({ entries, onClose }: { entries: FormatAuditEntry[]; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex justify-end" style={{ backgroundColor: 'rgba(15,23,42,0.4)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white w-[440px] h-full shadow-2xl flex flex-col">
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 shrink-0">
          <div>
            <h2 className="text-[13px] font-bold text-slate-900">F5 Audit Log</h2>
            <p className="text-[9px] text-slate-400">Same-session view — the backend F5-audits every write itself; there's no read endpoint yet to pull full history back.</p>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-4 h-4 text-slate-400" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-4 flex flex-col gap-2.5">
          {entries.length === 0 && <p className="text-[11px] text-slate-400 text-center py-12">No format changes recorded yet this session.</p>}
          {entries.slice().reverse().map(e => (
            <div key={e.id} className="border border-slate-200 rounded-lg px-3 py-2.5">
              <p className="text-[11px] font-semibold text-slate-800 leading-snug mb-1">{e.formatName}</p>
              <p className="text-[10px] text-slate-500">
                <span className="font-semibold text-slate-600">{e.action}</span>{e.note && <> — {e.note}</>}
              </p>
              <p className="text-[9px] text-slate-400 mt-1">{e.actor} · {formatFullDate(e.at)}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

/* ── Page ────────────────────────────────────────────────── */
export default function FormatLibraryPage() {
  const router = useRouter()
  const [search, setSearch] = useState('')
  const [duration, setDuration] = useState('All')
  const [showArchived, setShowArchived] = useState(false)
  const [activeTopic, setActiveTopic] = useState<{ name: string; category: string } | null>(null)
  const [detailFormat, setDetailFormat] = useState<ApiShowFormat | null>(null)
  const [modal, setModal] = useState<{ mode: 'new' } | { mode: 'edit'; format: ApiShowFormat } | null>(null)
  const [auditLog, setAuditLog] = useState<FormatAuditEntry[]>([])
  const [auditOpen, setAuditOpen] = useState(false)

  const { data: formats, isLoading, error } = useShowFormats(false)
  const createMutation = useCreateShowFormat()
  const updateMutation = useUpdateShowFormat()
  const deactivateMutation = useDeactivateShowFormat()
  const suggestMutation = useSuggestShowFormat()

  useEffect(() => {
    setAuditLog(loadAuditLog())
    try {
      const raw = localStorage.getItem(TRENDS_ACTIVE_TOPIC_KEY)
      if (raw) setActiveTopic(JSON.parse(raw))
    } catch {
      // ignore parse errors
    }
  }, [])

  // Real AI suggestion — the backend picks ONE recommended format with a
  // justification, not a fit% for every card (that heuristic was client-only
  // mock behavior; sip.format_select_v1 doesn't rank the whole library).
  useEffect(() => {
    if (activeTopic) {
      suggestMutation.mutate({ topic: activeTopic.name, category: activeTopic.category, target_audience: 'general audience' })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTopic])

  const handleClearTopic = () => {
    setActiveTopic(null)
    try {
      localStorage.removeItem(TRENDS_ACTIVE_TOPIC_KEY)
    } catch {
      // ignore storage errors
    }
  }

  const handleOpen = (fmt: ApiShowFormat) => setDetailFormat(fmt)

  const handleUseInBrief = (fmt: ApiShowFormat) => {
    try {
      localStorage.setItem(FORMAT_TO_BRIEF_KEY, JSON.stringify({ formatName: fmt.name, topicName: activeTopic?.name }))
    } catch {
      // ignore storage errors
    }
    router.push('/content/briefs?fromFormatLibrary=1')
  }

  const handleArchive = async (fmt: ApiShowFormat) => {
    await deactivateMutation.mutateAsync(fmt.id)
    const at = Date.now()
    appendAuditEntries([{ id: `a-${at}`, formatId: fmt.id, formatName: fmt.name, action: 'Archived', actor: 'You', at }])
    setAuditLog(loadAuditLog())
    setDetailFormat(null)
  }

  const handleSaveFormat = async (form: FormatFormState) => {
    const at = Date.now()
    const payload = {
      name: form.name, purpose: form.purpose, format_type: form.formatType,
      ideal_duration_min: Number(form.durationMin), ideal_duration_max: Number(form.durationMax),
      guest_count_min: Number(form.guestMin) || 0, guest_count_max: Number(form.guestMax) || 1,
      best_for: form.bestFor.join(', '),
      segments: form.segments.map(({ key, ...s }) => s),
    }
    if (modal?.mode === 'edit') {
      const existing = modal.format
      const updated = await updateMutation.mutateAsync({ formatId: existing.id, ...payload })
      appendAuditEntries([{ id: `a-${at}`, formatId: existing.id, formatName: existing.name, action: 'Version bump', actor: 'You', note: `v${existing.version} → v${updated.version}`, at }])
      setDetailFormat(prev => prev && prev.id === existing.id ? updated : prev)
    } else {
      const created = await createMutation.mutateAsync(payload)
      appendAuditEntries([{ id: `a-${at}`, formatId: created.id, formatName: created.name, action: 'Created', actor: 'You', at }])
    }
    setAuditLog(loadAuditLog())
    setModal(null)
  }

  const filtered = useMemo(() => (formats ?? [])
    .filter(f => showArchived ? !f.active : f.active)
    .filter(f => f.name.toLowerCase().includes(search.toLowerCase()) || f.purpose.toLowerCase().includes(search.toLowerCase()))
    .filter(f => matchesDuration(f, duration)),
  [formats, showArchived, search, duration])

  const recommended = suggestMutation.data?.format
  const sorted = useMemo(() => {
    if (!recommended) return [...filtered].sort((a, b) => a.name.localeCompare(b.name))
    // Pin the AI-recommended format first; everything else stays alphabetical.
    return [...filtered].sort((a, b) => {
      if (a.id === recommended.id) return -1
      if (b.id === recommended.id) return 1
      return a.name.localeCompare(b.name)
    })
  }, [filtered, recommended])

  return (
    <>
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="bg-white border-b border-slate-200 px-4 py-2.5 flex items-center gap-3 shrink-0 flex-wrap">
        <button
          onClick={() => setModal({ mode: 'new' })}
          className="flex items-center gap-1.5 bg-slate-900 text-white text-[11px] font-semibold px-3 py-1.5 rounded hover:bg-slate-700 transition-colors shrink-0"
        >
          <Plus className="w-3 h-3" /> New Format
        </button>

        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3 h-3 text-slate-400" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search formats..."
            className="w-full h-7 bg-slate-50 border border-slate-200 rounded pl-7 pr-3 text-[11px] text-slate-700 placeholder:text-slate-400 focus:outline-none focus:border-slate-400 focus:bg-white transition-colors"
          />
        </div>

        <div className="flex items-center gap-1 shrink-0">
          <span className="text-[10px] text-slate-400 font-semibold tracking-wider mr-1">DURATION:</span>
          {DURATION_FILTERS.map((d) => (
            <button key={d} onClick={() => setDuration(d)}
              className={`text-[10px] font-medium px-2.5 py-1 rounded transition-colors ${
                duration === d ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-500 hover:bg-slate-200'
              }`}>
              {d}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 ml-auto shrink-0">
          <span className="text-[10px] text-slate-400">{filtered.length} formats</span>
          <button
            onClick={() => setShowArchived(a => !a)}
            className={`flex items-center gap-1.5 text-[10px] font-semibold rounded px-2.5 py-1 border transition-colors ${
              showArchived ? 'bg-slate-700 text-white border-slate-700' : 'text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            <Archive className="w-3 h-3" /> {showArchived ? 'Viewing Archived' : 'Show Archived'}
          </button>
          <button
            onClick={() => setAuditOpen(true)}
            className="flex items-center gap-1.5 text-[10px] font-semibold text-slate-600 border border-slate-200 rounded px-2.5 py-1 hover:bg-slate-50"
          >
            <History className="w-3 h-3" /> Audit Log
            {auditLog.length > 0 && <span className="text-[8px] font-bold bg-slate-700 text-white rounded-full px-1.5">{auditLog.length}</span>}
          </button>
        </div>
      </div>

      {/* AI Topic Banner — only when a topic arrived from Trends */}
      {activeTopic && (
        <div className="bg-amber-50 border-b border-amber-200 px-4 py-2 flex items-center gap-2 shrink-0">
          <Sparkles className="w-3.5 h-3.5 text-amber-600 shrink-0" />
          <p className="text-[11px] text-slate-600 flex-1">
            {suggestMutation.isPending && <>Asking AI for the best format for topic: <span className="text-amber-700 font-semibold">{activeTopic.name}</span>…</>}
            {suggestMutation.isError && <>Couldn&apos;t get an AI recommendation for <span className="font-semibold">{activeTopic.name}</span> — {suggestMutation.error instanceof Error ? suggestMutation.error.message : 'unknown error'}. Showing the full library instead.</>}
            {recommended && <>AI-recommended format for topic: <span className="text-amber-700 font-semibold">{activeTopic.name}</span>{' '}— ranked by{' '}<span className="font-mono text-[10px] bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded">sip.format_select_v1</span></>}
          </p>
          <button
            onClick={handleClearTopic}
            className="text-[10px] text-slate-500 border border-slate-200 bg-white rounded px-2.5 py-1 hover:bg-slate-50 transition-colors flex items-center gap-1 shrink-0"
          >
            <X className="w-2.5 h-2.5" /> Clear Topic
          </button>
        </div>
      )}
      {!activeTopic && (
        <div className="bg-slate-50 border-b border-slate-200 px-4 py-1.5 shrink-0">
          <p className="text-[10px] text-slate-400">No topic context — browsing the full library, unranked. Arrive via Trends&apos; &quot;Find Formats →&quot; for an AI recommendation.</p>
        </div>
      )}

      {/* Cards grid */}
      <div className="flex-1 overflow-y-auto p-4">
        {isLoading && <p className="text-[11px] text-slate-400 py-6">Loading formats…</p>}
        {error && (
          <p className="text-[11px] text-red-600 py-6">
            Couldn&apos;t load formats: {error instanceof Error ? error.message : 'unknown error'}
          </p>
        )}
        {!isLoading && !error && (
          <div className="grid grid-cols-3 gap-4">
            {sorted.map((fmt) => (
              <FormatCard
                key={fmt.id}
                icon={iconFor(fmt.format_type, fmt.name)} name={fmt.name} description={fmt.purpose} formatType={fmt.format_type}
                version={`v${fmt.version}`}
                duration={`${fmt.ideal_duration_min}-${fmt.ideal_duration_max} min`} segments={fmt.segments.length}
                archived={!fmt.active}
                onOpen={() => handleOpen(fmt)}
                aiRecommended={recommended?.id === fmt.id}
                aiJustification={recommended?.id === fmt.id ? suggestMutation.data?.justification : undefined}
                aiConfidence={recommended?.id === fmt.id ? suggestMutation.data?.confidence : undefined}
              />
            ))}
          </div>
        )}
        {!isLoading && !error && sorted.length === 0 && (
          <div className="py-16 text-center text-slate-400 text-[12px]">No formats match this filter.</div>
        )}
      </div>
    </div>

    {detailFormat && (
      <FormatDetailDrawer
        format={detailFormat}
        onClose={() => setDetailFormat(null)}
        onEdit={() => setModal({ mode: 'edit', format: detailFormat })}
        onArchive={() => handleArchive(detailFormat)}
        onUseInBrief={() => handleUseInBrief(detailFormat)}
      />
    )}

    {modal && (
      <FormatModal
        mode={modal.mode}
        initial={modal.mode === 'edit' ? modal.format : undefined}
        onClose={() => setModal(null)}
        onSave={handleSaveFormat}
        saving={createMutation.isPending || updateMutation.isPending}
      />
    )}

    {auditOpen && <AuditDrawer entries={auditLog} onClose={() => setAuditOpen(false)} />}
    </>
  )
}
