'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import {
  Plus, X, Sparkles, Check, Eye, Pencil,
  Users, Calendar, Layers,
  AlertCircle, CheckCircle2, XCircle,
  ChevronDown, ChevronUp, ArrowRight, RotateCcw,
} from 'lucide-react'
import { DATABANK_TO_BRIEF_KEY } from '@/lib/dataBank'
import { TRENDS_TO_BRIEF_KEY } from '@/lib/trends'
import { FORMAT_TO_BRIEF_KEY } from '@/lib/formatLibrary'
import { formatFullDate } from '@/lib/dataBank'
import { useContentItems, type ApiContentItem } from '@/lib/api/contentItems'
import { useShowFormats, type ApiShowFormat } from '@/lib/api/showFormats'
import {
  useShowBriefs, useCreateShowBrief, useUpdateShowBrief, useSubmitShowBrief,
  useGenerateBriefDraft, useShowBriefApprovals,
  type ApiShowBrief, type ApiShowBriefStatus, type ApiShowBriefSegment,
} from '@/lib/api/showBriefs'
import { useRecommendGuests } from '@/lib/api/guests'

/* ── Config ─────────────────────────────────────────────────── */
const STATUS_CFG: Record<ApiShowBriefStatus, {
  badge: string; dot: string; label: string; description: string; icon: React.ReactNode
}> = {
  draft:            { badge: 'bg-slate-100 text-slate-600 border-slate-200', dot: 'bg-slate-400',  label: 'Draft',            description: 'Created, not yet submitted',             icon: <Pencil className="w-3 h-3" /> },
  pending_approval: { badge: 'bg-amber-50 text-amber-700 border-amber-200',  dot: 'bg-amber-400',  label: 'Pending Approval', description: 'Submitted to Content stage of approval', icon: <ArrowRight className="w-3 h-3" /> },
  approved:         { badge: 'bg-green-50 text-green-700 border-green-200', dot: 'bg-green-500',  label: 'Approved',         description: 'Passed all 3 approval gates',            icon: <CheckCircle2 className="w-3 h-3" /> },
  rejected:         { badge: 'bg-red-50 text-red-600 border-red-200',       dot: 'bg-red-500',    label: 'Rejected',         description: 'Returned — edit and resubmit',           icon: <XCircle className="w-3 h-3" /> },
}

/* ── Brief Card ─────────────────────────────────────────────── */
function BriefCard({
  brief, contentItem, format, onSubmit, onEdit, onView,
}: {
  brief: ApiShowBrief
  contentItem?: ApiContentItem
  format?: ApiShowFormat
  onSubmit: (id: string) => void
  onEdit: (b: ApiShowBrief) => void
  onView: (b: ApiShowBrief) => void
}) {
  const [expanded, setExpanded] = useState(false)
  const cfg = STATUS_CFG[brief.status]

  return (
    <div className={`bg-white border border-slate-200 rounded-xl overflow-hidden ${
      brief.status === 'rejected' ? 'border-l-4 border-l-red-400' :
      brief.status === 'pending_approval' ? 'border-l-4 border-l-amber-400' : ''
    }`}>
      <div className="px-4 pt-4 pb-3">

        {/* Top row */}
        <div className="flex items-start justify-between gap-3 mb-2">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[9px] font-mono text-slate-400">{brief.id.slice(0, 8)}</span>
            {contentItem && (
              <span className="inline-flex items-center gap-1 text-[8px] font-semibold bg-blue-50 text-blue-600 border border-blue-200 rounded px-1.5 py-0.5">
                Sourced from Data Bank
              </span>
            )}
          </div>
          <span className={`inline-flex items-center gap-1 text-[9px] font-bold border rounded-full px-2.5 py-0.5 shrink-0 ${cfg.badge}`}>
            {cfg.icon} {cfg.label}
          </span>
        </div>

        {/* Title */}
        <h3 className="text-[14px] font-bold text-slate-900 leading-snug mb-1">{brief.title}</h3>
        <p className="text-[11px] text-slate-500 leading-snug mb-3">{brief.topic} — {brief.angle}</p>

        {/* Meta row */}
        <div className="flex items-center gap-3 flex-wrap mb-3">
          <span className="inline-flex items-center gap-1 text-[10px] text-slate-500">
            <Layers className="w-3 h-3 text-slate-400" /> {format?.name ?? 'Unknown format'}
          </span>
          <span className="inline-flex items-center gap-1 text-[10px] text-slate-500">
            <Layers className="w-3 h-3 text-transparent" /> Episode {brief.episode_number}
          </span>
          <span className="inline-flex items-center gap-1 text-[10px] text-slate-500">
            <Users className="w-3 h-3 text-slate-400" /> {brief.audience_profile}
          </span>
        </div>

        {/* Expandable 5-question detail */}
        <button
          onClick={() => setExpanded(e => !e)}
          className="flex items-center gap-1 text-[9px] font-semibold text-slate-400 hover:text-slate-600 transition-colors mb-2"
        >
          {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          WHY THIS SHOW
        </button>
        {expanded && (
          <div className="flex flex-col gap-1.5 border-l-2 border-slate-200 pl-3 mb-3">
            {[
              ['Why selected', brief.why_selected], ['Why now', brief.why_now], ['Why important', brief.why_important],
              ['What impact', brief.what_impact], ['What awareness', brief.what_awareness],
            ].map(([label, value]) => (
              <p key={label} className="text-[10px] text-slate-600 leading-relaxed">
                <span className="font-semibold text-slate-500">{label}:</span> {value}
              </p>
            ))}
          </div>
        )}

        {/* Footer */}
        <div className="flex items-center justify-between pt-2 border-t border-slate-100">
          <span className="text-[9px] text-slate-400">
            By <span className="font-semibold text-slate-600">{brief.created_by}</span>
            {' '}· Created {formatFullDate(new Date(brief.created_at).getTime())}
          </span>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => onView(brief)}
              className="flex items-center gap-1 text-[9px] font-semibold text-slate-500 border border-slate-200 rounded px-2.5 py-1 hover:bg-slate-50 transition-colors"
            >
              <Eye className="w-3 h-3" /> View
            </button>

            {brief.status === 'draft' && (
              <>
                <button
                  onClick={() => onEdit(brief)}
                  className="flex items-center gap-1 text-[9px] font-semibold text-slate-500 border border-slate-200 rounded px-2.5 py-1 hover:bg-slate-50 transition-colors"
                >
                  <Pencil className="w-3 h-3" /> Edit
                </button>
                <button
                  onClick={() => onSubmit(brief.id)}
                  className="flex items-center gap-1 text-[9px] font-bold text-white rounded px-2.5 py-1 transition-colors"
                  style={{ backgroundColor: '#723d46' }}
                >
                  Submit <ArrowRight className="w-3 h-3" />
                </button>
              </>
            )}

            {brief.status === 'rejected' && (
              <button
                onClick={() => onEdit(brief)}
                className="flex items-center gap-1 text-[9px] font-bold text-white bg-slate-700 hover:bg-slate-800 rounded px-2.5 py-1 transition-colors"
              >
                <RotateCcw className="w-3 h-3" /> Revise & Resubmit
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

/* ── View Modal ─────────────────────────────────────────────── */
function ViewModal({
  brief, contentItem, format, onClose, onEdit,
}: { brief: ApiShowBrief; contentItem?: ApiContentItem; format?: ApiShowFormat; onClose: () => void; onEdit: () => void }) {
  const cfg = STATUS_CFG[brief.status]
  const { data: approvals } = useShowBriefApprovals(brief.status === 'rejected' ? brief.id : null)
  const rejectedStage = approvals?.find(a => a.status === 'rejected')

  return (
    <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-lg max-h-[90vh] flex flex-col overflow-hidden">
        <div className="flex items-start justify-between px-6 py-4 border-b border-slate-200 shrink-0">
          <div>
            <span className="text-[9px] font-mono text-slate-400">{brief.id.slice(0, 8)}</span>
            <h2 className="text-[16px] font-bold text-slate-900 mt-0.5">{brief.title}</h2>
            <span className={`inline-flex items-center gap-1 text-[9px] font-bold border rounded-full px-2 py-0.5 mt-1 ${cfg.badge}`}>
              {cfg.icon} {cfg.label}
            </span>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-4 h-4 text-slate-400" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-4 flex flex-col gap-4">
          {[
            ['Topic', brief.topic], ['Angle', brief.angle],
            ['Why Selected', brief.why_selected], ['Why Now', brief.why_now], ['Why Important', brief.why_important],
            ['What Impact', brief.what_impact], ['What Awareness', brief.what_awareness],
            ['Target Audience', brief.audience_profile],
            ['Format', format?.name ?? brief.format_id],
            ['Episode', `Episode ${brief.episode_number}`],
          ].map(([label, value]) => (
            <div key={label}>
              <p className="text-[9px] font-bold text-slate-400 tracking-widest mb-1">{label.toUpperCase()}</p>
              <p className="text-[12px] text-slate-700 leading-relaxed">{value}</p>
            </div>
          ))}

          {contentItem && (
            <div>
              <p className="text-[9px] font-bold text-slate-400 tracking-widest mb-1">SOURCE CONTENT ITEM</p>
              <p className="text-[11px] text-slate-600">{contentItem.title ?? contentItem.body.slice(0, 80)}</p>
            </div>
          )}

          {brief.segments && brief.segments.length > 0 && (
            <div>
              <p className="text-[9px] font-bold text-slate-400 tracking-widest mb-1.5">SEGMENTS</p>
              <div className="flex flex-col gap-1">
                {brief.segments.map((s, i) => (
                  <div key={i} className="text-[10px] text-slate-600 bg-slate-50 border border-slate-200 rounded px-2 py-1.5">
                    <span className="font-semibold">{s.name}</span> ({s.duration_min} min) — {s.description}
                  </div>
                ))}
              </div>
            </div>
          )}

          {brief.status === 'rejected' && (
            <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3">
              <p className="text-[9px] font-bold text-red-500 tracking-widest mb-1">REJECTED AT STAGE</p>
              {!approvals && <p className="text-[11px] text-red-700">Loading…</p>}
              {rejectedStage ? (
                <p className="text-[11px] text-red-700 leading-relaxed">
                  {rejectedStage.stage} stage · {rejectedStage.checklist_snapshot ? JSON.stringify(rejectedStage.checklist_snapshot) : 'no checklist notes recorded'}
                </p>
              ) : approvals && (
                <p className="text-[11px] text-red-700">No rejected approval stage found.</p>
              )}
            </div>
          )}

          <p className="text-[9px] text-slate-400 pt-1 border-t border-slate-100">
            Created {formatFullDate(new Date(brief.created_at).getTime())} by {brief.created_by}
          </p>
        </div>

        <div className="flex items-center justify-end gap-2 px-6 py-3 border-t border-slate-100 shrink-0">
          <button onClick={onClose} className="text-[11px] text-slate-500 hover:text-slate-700 px-3 py-1.5">Close</button>
          {(brief.status === 'draft' || brief.status === 'rejected') && (
            <button onClick={onEdit} className="flex items-center gap-1.5 text-[11px] font-semibold text-white px-4 py-1.5 rounded hover:opacity-90" style={{ backgroundColor: '#723d46' }}>
              <Pencil className="w-3 h-3" /> Edit Brief
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

/* ── New / Edit Modal ───────────────────────────────────────── */
interface BriefFormState {
  contentItemId: string; formatId: string
  title: string; topic: string; angle: string; episodeNumber: string
  whySelected: string; whyNow: string; whyImportant: string; whatImpact: string; whatAwareness: string
  audienceProfile: string
  segments: ApiShowBriefSegment[]
}
const EMPTY_BRIEF_FORM: BriefFormState = {
  contentItemId: '', formatId: '', title: '', topic: '', angle: '', episodeNumber: '1',
  whySelected: '', whyNow: '', whyImportant: '', whatImpact: '', whatAwareness: '', audienceProfile: '', segments: [],
}

function BriefModal({
  initial, prefill, contentItems, formats, onSaveDraft, onSubmit, onClose, saving,
}: {
  initial?: ApiShowBrief
  prefill?: Partial<BriefFormState>
  contentItems: ApiContentItem[]
  formats: ApiShowFormat[]
  onSaveDraft: (data: BriefFormState) => void
  onSubmit: (data: BriefFormState) => void
  onClose: () => void
  saving: boolean
}) {
  const [form, setForm] = useState<BriefFormState>(initial ? {
    contentItemId: initial.content_item_id, formatId: initial.format_id,
    title: initial.title, topic: initial.topic, angle: initial.angle, episodeNumber: String(initial.episode_number),
    whySelected: initial.why_selected, whyNow: initial.why_now, whyImportant: initial.why_important,
    whatImpact: initial.what_impact, whatAwareness: initial.what_awareness, audienceProfile: initial.audience_profile,
    segments: initial.segments ?? [],
  } : { ...EMPTY_BRIEF_FORM, ...prefill })

  const draftMutation = useGenerateBriefDraft()
  const guestMutation = useRecommendGuests()

  const set = <K extends keyof BriefFormState>(k: K, v: BriefFormState[K]) => setForm(f => ({ ...f, [k]: v }))

  const selectedContentItem = contentItems.find(c => c.id === form.contentItemId)

  const handleAiGenerate = () => {
    if (!form.contentItemId || !form.formatId || !form.angle.trim()) return
    draftMutation.mutate(
      { content_item_id: form.contentItemId, format_id: form.formatId, angle: form.angle },
      {
        onSuccess: (draft) => {
          setForm(f => ({
            ...f,
            title: f.title || draft.title,
            whySelected: draft.why_selected, whyNow: draft.why_now, whyImportant: draft.why_important,
            whatImpact: draft.what_impact, whatAwareness: draft.what_awareness,
            audienceProfile: draft.audience_profile, segments: draft.segments,
          }))
        },
      }
    )
  }

  const handleGuestSuggest = () => {
    const topic = selectedContentItem?.topic || selectedContentItem?.category || form.topic
    if (!topic || !form.angle.trim()) return
    guestMutation.mutate({ topic, episode_number: Number(form.episodeNumber) || 1, angle: form.angle })
  }

  const isValid = form.contentItemId && form.formatId && form.title.trim() && form.topic.trim() && form.angle.trim()
    && form.whySelected.trim() && form.whyNow.trim() && form.whyImportant.trim()
    && form.whatImpact.trim() && form.whatAwareness.trim() && form.audienceProfile.trim()

  return (
    <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl max-h-[92vh] flex flex-col overflow-hidden">

        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 shrink-0">
          <div>
            <h2 className="text-[15px] font-bold text-slate-900">{initial ? 'Edit Show Brief' : 'New Show Brief'}</h2>
            <p className="text-[9px] text-slate-400 mt-0.5">M05 · sip.brief_generate_v1 · sip.guest_recommend_v1</p>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-4 h-4 text-slate-400" />
          </button>
        </div>

        <div className="px-6 py-2.5 bg-slate-50 border-b border-slate-200 shrink-0">
          <div className="flex items-center gap-1.5 text-[9px] text-slate-400 font-semibold tracking-wide">
            <span className="text-blue-600">Data Bank item</span>
            <ArrowRight className="w-3 h-3" />
            <span className="text-amber-600 font-bold">Brief form</span>
            <ArrowRight className="w-3 h-3" />
            <span>Save as Draft</span>
            <ArrowRight className="w-3 h-3" />
            <span>Submit → 3-Gate Approval</span>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-5">

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
                SOURCE CONTENT ITEM <span className="text-red-400">*</span>
              </label>
              <select
                value={form.contentItemId}
                onChange={e => set('contentItemId', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 bg-white focus:outline-none focus:border-amber-400 appearance-none"
              >
                <option value="">Select content item…</option>
                {contentItems.map(c => (
                  <option key={c.id} value={c.id}>{(c.title ?? c.body.slice(0, 60))}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
                FORMAT <span className="text-red-400">*</span>
              </label>
              <select
                value={form.formatId}
                onChange={e => set('formatId', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 bg-white focus:outline-none focus:border-amber-400 appearance-none"
              >
                <option value="">Select format…</option>
                {formats.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
              SHOW TITLE <span className="text-red-400">*</span>
            </label>
            <input
              value={form.title}
              onChange={e => set('title', e.target.value)}
              placeholder="e.g. Tech Tomorrow"
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[13px] font-semibold text-slate-800 placeholder:text-slate-300 focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/20"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
                TOPIC <span className="text-red-400">*</span>
              </label>
              <input
                value={form.topic}
                onChange={e => set('topic', e.target.value)}
                placeholder="e.g. AI regulation"
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 placeholder:text-slate-300 focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/20"
              />
            </div>
            <div>
              <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">EPISODE NUMBER</label>
              <input
                type="number" min={1}
                value={form.episodeNumber}
                onChange={e => set('episodeNumber', e.target.value)}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 focus:outline-none focus:border-amber-400"
              />
            </div>
          </div>

          <div>
            <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
              ANGLE — WHAT&apos;S THE STORY? <span className="text-red-400">*</span>
            </label>
            <textarea
              value={form.angle}
              onChange={e => set('angle', e.target.value)}
              placeholder="The specific angle this episode takes on the topic…"
              rows={2}
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 placeholder:text-slate-300 resize-none focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/20"
            />
          </div>

          {/* AI Assist */}
          <div className="border border-indigo-200 rounded-xl p-4 bg-indigo-50/50">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
              <span className="text-[11px] font-bold text-indigo-700">AI Assist</span>
              <span className="text-[9px] text-indigo-400 font-normal">calls the real sip.brief_generate_v1 / sip.guest_recommend_v1 endpoints</span>
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleAiGenerate}
                disabled={draftMutation.isPending || !form.contentItemId || !form.formatId || !form.angle.trim()}
                className={`flex-1 flex items-center justify-center gap-1.5 text-[10px] font-semibold rounded-lg py-2 border transition-colors ${
                  draftMutation.isSuccess ? 'bg-green-50 text-green-700 border-green-200'
                  : (!form.contentItemId || !form.formatId || !form.angle.trim()) ? 'bg-white text-slate-300 border-slate-200 cursor-not-allowed'
                  : 'bg-white text-indigo-700 border-indigo-200 hover:bg-indigo-50'
                }`}
              >
                {draftMutation.isPending ? (<><span className="animate-pulse">●</span> Generating…</>)
                  : draftMutation.isSuccess ? (<><Check className="w-3.5 h-3.5" /> Draft Generated</>)
                  : (<><Sparkles className="w-3.5 h-3.5" /> Generate Draft Brief</>)}
              </button>
              <button
                onClick={handleGuestSuggest}
                disabled={guestMutation.isPending || !form.angle.trim()}
                className={`flex-1 flex items-center justify-center gap-1.5 text-[10px] font-semibold rounded-lg py-2 border transition-colors ${
                  guestMutation.isSuccess ? 'bg-green-50 text-green-700 border-green-200'
                  : !form.angle.trim() ? 'bg-white text-slate-300 border-slate-200 cursor-not-allowed'
                  : 'bg-white text-indigo-700 border-indigo-200 hover:bg-indigo-50'
                }`}
              >
                {guestMutation.isPending ? (<><span className="animate-pulse">●</span> Suggesting…</>)
                  : guestMutation.isSuccess ? (<><Check className="w-3.5 h-3.5" /> Guests Suggested</>)
                  : (<><Users className="w-3.5 h-3.5" /> Suggest Guests</>)}
              </button>
            </div>
            {draftMutation.isError && (
              <p className="text-[9px] text-red-500 mt-2">
                Draft generation failed: {draftMutation.error instanceof Error ? draftMutation.error.message : 'unknown error'}
              </p>
            )}
            {guestMutation.isError && (
              <p className="text-[9px] text-red-500 mt-2">
                Guest recommendation failed: {guestMutation.error instanceof Error ? guestMutation.error.message : 'unknown error'}
              </p>
            )}
            {guestMutation.data && (
              <div className="mt-3 pt-3 border-t border-indigo-200">
                <p className="text-[9px] font-semibold text-indigo-500 tracking-widest mb-1.5">RANKED GUESTS — {guestMutation.data.confidence}% confidence</p>
                <div className="flex flex-col gap-1">
                  {guestMutation.data.ranked_guests.map((g, i) => (
                    <p key={i} className="text-[10px] text-indigo-700 bg-white border border-indigo-200 rounded px-2 py-1">
                      <span className="font-semibold">{g.guest.name}</span> ({g.match_score}% match) — {g.justification}
                    </p>
                  ))}
                  {guestMutation.data.ranked_guests.length === 0 && (
                    <p className="text-[10px] text-indigo-400">No guest profiles in the system yet to recommend from.</p>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Five-question brief body */}
          {([
            ['whySelected', 'Why Selected'], ['whyNow', 'Why Now'], ['whyImportant', 'Why Important'],
            ['whatImpact', 'What Impact'], ['whatAwareness', 'What Awareness'],
          ] as [keyof BriefFormState, string][]).map(([key, label]) => (
            <div key={key}>
              <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
                {label.toUpperCase()} <span className="text-red-400">*</span>
              </label>
              <textarea
                value={form[key] as string}
                onChange={e => set(key, e.target.value)}
                rows={2}
                className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 placeholder:text-slate-300 resize-none focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/20"
              />
            </div>
          ))}

          <div>
            <label className="text-[9px] font-semibold text-slate-400 tracking-widest block mb-1.5">
              TARGET AUDIENCE <span className="text-red-400">*</span>
            </label>
            <input
              value={form.audienceProfile}
              onChange={e => set('audienceProfile', e.target.value)}
              placeholder="e.g. Urban professionals 25–40, Telugu-speaking, tech-curious"
              className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] text-slate-700 placeholder:text-slate-300 focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/20"
            />
          </div>
        </div>

        <div className="flex items-center justify-between px-6 py-3 border-t border-slate-100 bg-slate-50 shrink-0">
          <button onClick={onClose} className="text-[11px] text-slate-500 hover:text-slate-700 font-medium">Cancel</button>
          <div className="flex items-center gap-2">
            <button
              onClick={() => onSaveDraft(form)}
              disabled={saving}
              className="text-[11px] font-semibold text-slate-700 border border-slate-300 rounded-lg px-4 py-1.5 hover:bg-white transition-colors disabled:opacity-50"
            >
              Save as Draft
            </button>
            <button
              onClick={() => onSubmit(form)}
              disabled={!isValid || saving}
              className={`flex items-center gap-1.5 text-[11px] font-bold rounded-lg px-4 py-1.5 transition-colors ${
                isValid && !saving ? 'text-white hover:opacity-90' : 'bg-slate-200 text-slate-400 cursor-not-allowed'
              }`}
              style={isValid && !saving ? { backgroundColor: '#723d46' } : {}}
            >
              Submit for Review <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

/* ── Main Page ──────────────────────────────────────────────── */
type FilterTab = 'All' | ApiShowBriefStatus

const BRIEFS_PAGE_LIMIT = 100

export default function ShowBriefPage() {
  const [filter, setFilter] = useState<FilterTab>('draft')
  // Server-filtered by the active tab, capped at BRIEFS_PAGE_LIMIT — this
  // table has 9000+ real rows in practice, and fetching+rendering all of
  // them at once froze the browser tab during verification. No cursor
  // pagination on the backend yet, just a flat limit; if a status has more
  // than the cap, only the newest ones show (see the "showing latest N" note).
  const { data: briefs, isLoading, error } = useShowBriefs({
    status_filter: filter === 'All' ? undefined : filter,
    limit: BRIEFS_PAGE_LIMIT,
  })
  const { data: contentItemsData } = useContentItems({ limit: 100 })
  const { data: formats } = useShowFormats(true)
  const contentItems = useMemo(() => contentItemsData?.items ?? [], [contentItemsData])

  const createMutation = useCreateShowBrief()
  const updateMutation = useUpdateShowBrief()
  const submitMutation = useSubmitShowBrief()
  const [modal, setModal] = useState<'new' | 'edit' | null>(null)
  const [editing, setEditing] = useState<ApiShowBrief | undefined>()
  const [viewing, setViewing] = useState<ApiShowBrief | null>(null)
  const [prefill, setPrefill] = useState<Partial<BriefFormState> | undefined>()
  const router = useRouter()
  const searchParams = useSearchParams()

  // "New Show" (dashboard PipelineBar) hands off here via ?new=1 instead of
  // duplicating this form — ShowBrief requires a real content_item_id and
  // format_id, which that lightweight modal has no way to pick.
  useEffect(() => {
    if (searchParams.get('new') === '1') {
      setEditing(undefined)
      setPrefill(undefined)
      setModal('new')
      router.replace('/content/briefs')
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams])

  // Pick up a content item handed off from Data Bank, a topic from Trends,
  // or a format from Format Library. Trends hands off an aggregate topic
  // (no single content_item_id), so that path still requires picking a
  // specific item manually — only Data Bank and Format Library hand-offs
  // can prefill a real FK.
  useEffect(() => {
    try {
      const fromDataBank = localStorage.getItem(DATABANK_TO_BRIEF_KEY)
      if (fromDataBank) {
        const item = JSON.parse(fromDataBank)
        setPrefill({ contentItemId: item.id, title: item.title, topic: item.category ?? '' })
        setEditing(undefined)
        setModal('new')
        localStorage.removeItem(DATABANK_TO_BRIEF_KEY)
        return
      }
      const fromTrends = localStorage.getItem(TRENDS_TO_BRIEF_KEY)
      if (fromTrends) {
        const topic = JSON.parse(fromTrends)
        setPrefill({ title: topic.topicName, topic: topic.category ?? '' })
        setEditing(undefined)
        setModal('new')
        localStorage.removeItem(TRENDS_TO_BRIEF_KEY)
        return
      }
      const fromFormatLibrary = localStorage.getItem(FORMAT_TO_BRIEF_KEY)
      if (fromFormatLibrary) {
        const { formatName, topicName } = JSON.parse(fromFormatLibrary)
        setPrefill({ title: topicName ?? '' })
        // formatId is resolved once `formats` loads — see effect below.
        sessionStorage.setItem('sip_pending_format_name', formatName ?? '')
        setEditing(undefined)
        setModal('new')
        localStorage.removeItem(FORMAT_TO_BRIEF_KEY)
      }
    } catch {
      // ignore parse errors
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    const pendingName = sessionStorage.getItem('sip_pending_format_name')
    if (pendingName && formats) {
      const match = formats.find(f => f.name === pendingName)
      if (match) setPrefill(p => ({ ...p, formatId: match.id }))
      sessionStorage.removeItem('sip_pending_format_name')
    }
  }, [formats])

  const contentItemById = useMemo(() => new Map(contentItems.map(c => [c.id, c])), [contentItems])
  const formatById = useMemo(() => new Map((formats ?? []).map(f => [f.id, f])), [formats])

  const handleSaveDraft = async (data: BriefFormState) => {
    const payload = {
      content_item_id: data.contentItemId, format_id: data.formatId,
      title: data.title, topic: data.topic, angle: data.angle,
      why_selected: data.whySelected, why_now: data.whyNow, why_important: data.whyImportant,
      what_impact: data.whatImpact, what_awareness: data.whatAwareness, audience_profile: data.audienceProfile,
      episode_number: Number(data.episodeNumber) || 1, segments: data.segments,
    }
    if (editing) {
      await updateMutation.mutateAsync({ briefId: editing.id, ...payload })
    } else {
      await createMutation.mutateAsync(payload)
    }
    setModal(null); setEditing(undefined); setPrefill(undefined)
  }

  const handleSubmit = async (data: BriefFormState) => {
    const payload = {
      content_item_id: data.contentItemId, format_id: data.formatId,
      title: data.title, topic: data.topic, angle: data.angle,
      why_selected: data.whySelected, why_now: data.whyNow, why_important: data.whyImportant,
      what_impact: data.whatImpact, what_awareness: data.whatAwareness, audience_profile: data.audienceProfile,
      episode_number: Number(data.episodeNumber) || 1, segments: data.segments,
    }
    const brief = editing
      ? await updateMutation.mutateAsync({ briefId: editing.id, ...payload })
      : await createMutation.mutateAsync(payload)
    await submitMutation.mutateAsync(brief.id)
    setModal(null); setEditing(undefined); setPrefill(undefined)
  }

  const handleSubmitExisting = (id: string) => submitMutation.mutate(id)

  const visible = briefs ?? []
  const truncated = visible.length >= BRIEFS_PAGE_LIMIT

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">

      <div className="bg-white border-b border-slate-200 px-5 py-3 flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-[15px] font-bold text-slate-900">Show Brief</h1>
          <p className="text-[10px] text-slate-400 mt-0.5">
            Content item + Format → Brief → Draft → Pending Approval → 3-gate Approval
          </p>
        </div>
        <button
          onClick={() => { setEditing(undefined); setPrefill(undefined); setModal('new') }}
          className="flex items-center gap-1.5 text-[11px] font-bold text-white px-3.5 py-2 rounded-lg hover:opacity-90 transition-opacity"
          style={{ backgroundColor: '#723d46' }}
        >
          <Plus className="w-3.5 h-3.5" /> New Brief
        </button>
      </div>

      <div className="bg-white border-b border-slate-200 px-5 py-2.5 flex items-center gap-1 shrink-0 overflow-x-auto">
        {(['draft', 'pending_approval', 'approved', 'rejected'] as ApiShowBriefStatus[]).map((s, i) => (
          <div key={s} className="flex items-center gap-1 shrink-0">
            {i > 0 && <ArrowRight className="w-3 h-3 text-slate-300" />}
            <button
              onClick={() => setFilter(s)}
              className={`flex items-center gap-1.5 text-[10px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                filter === s ? STATUS_CFG[s].badge + ' font-bold' : 'border-transparent text-slate-500 hover:bg-slate-50'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${STATUS_CFG[s].dot}`} />
              {STATUS_CFG[s].label}
            </button>
          </div>
        ))}
        <button
          onClick={() => setFilter('All')}
          className={`ml-auto text-[10px] font-semibold px-2.5 py-1 rounded-full border transition-colors shrink-0 ${
            filter === 'All' ? 'bg-slate-900 text-white border-slate-900' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
          }`}
        >
          All
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading briefs…</p>}
        {error && (
          <p className="text-[11px] text-red-600 py-6 text-center">
            Couldn&apos;t load briefs: {error instanceof Error ? error.message : 'unknown error'}
          </p>
        )}
        {!isLoading && !error && truncated && (
          <p className="text-[10px] text-amber-600 text-center mb-2">
            Showing the latest {BRIEFS_PAGE_LIMIT} briefs in this view — there may be more. No pagination UI yet for this list.
          </p>
        )}
        {!isLoading && !error && (
          <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
            {visible.length === 0 && (
              <div className="col-span-full py-20 text-center text-slate-400 text-[12px] flex flex-col items-center gap-2">
                <AlertCircle className="w-5 h-5 text-slate-300" />
                No briefs in this stage.
              </div>
            )}
            {visible.map(brief => (
              <BriefCard
                key={brief.id}
                brief={brief}
                contentItem={contentItemById.get(brief.content_item_id)}
                format={formatById.get(brief.format_id)}
                onSubmit={handleSubmitExisting}
                onEdit={b => { setEditing(b); setModal('edit') }}
                onView={b => setViewing(b)}
              />
            ))}
          </div>
        )}
      </div>

      {(modal === 'new' || modal === 'edit') && (
        <BriefModal
          initial={editing}
          prefill={modal === 'new' ? prefill : undefined}
          contentItems={contentItems}
          formats={formats ?? []}
          onSaveDraft={handleSaveDraft}
          onSubmit={handleSubmit}
          onClose={() => { setModal(null); setEditing(undefined); setPrefill(undefined) }}
          saving={createMutation.isPending || updateMutation.isPending || submitMutation.isPending}
        />
      )}
      {viewing && (
        <ViewModal
          brief={viewing}
          contentItem={contentItemById.get(viewing.content_item_id)}
          format={formatById.get(viewing.format_id)}
          onClose={() => setViewing(null)}
          onEdit={() => { setEditing(viewing); setViewing(null); setModal('edit') }}
        />
      )}
    </div>
  )
}
