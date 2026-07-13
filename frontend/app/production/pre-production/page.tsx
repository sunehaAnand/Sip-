'use client'

import { useMemo, useState } from 'react'
import {
  FileText, Users, ClipboardList, Upload, Download, Plus, Trash2, Video,
} from 'lucide-react'
import { useShowBriefs, type ApiShowBrief } from '@/lib/api/showBriefs'
import { formatFullDate } from '@/lib/dataBank'
import {
  useResearchDocs, useUploadResearchDoc, useUploadResearchDocVersion, downloadResearchDoc,
} from '@/lib/api/researchDocs'
import {
  useCrewAssignments, useCreateCrewAssignment, useDeleteCrewAssignment, downloadCallSheet,
  CREW_ROLES, type ApiCrewRole,
} from '@/lib/api/crewAssignments'
import EquipmentBookingsPanel from '@/components/production/EquipmentBookingsPanel'
import ScriptEditor from '@/components/production/ScriptEditor'
import {
  useGuestProfiles, useCreateGuestProfile, useRequestGuestConfirmation,
  useGuestQuestions, useCreateGuestQuestion, QUESTION_CATEGORIES, type QuestionCategory,
} from '@/lib/api/guests'
import type { OnCameraComfort } from '@/lib/api/guests'

/* This page previously simulated a Show → Season → Episode drill-down with
   entirely hardcoded shows/episodes — there is no such grouping entity in
   the backend (ShowBrief is the only unit, one row per episode, no parent
   "Show"). Replaced with a direct ShowBrief picker. Makeup/Costume plans and
   the generic phase-progress checklist are dropped entirely: neither has a
   backing model anywhere near ShowBrief. */

type Tab = 'research' | 'script' | 'guests' | 'crew' | 'equipment'

/* ── Research Docs tab ──────────────────────────────────────── */
function ResearchDocsTab({ brief }: { brief: ApiShowBrief }) {
  const { data: docs, isLoading, error } = useResearchDocs(brief.id)
  const uploadMutation = useUploadResearchDoc(brief.id)
  const versionMutation = useUploadResearchDocVersion(brief.id)
  const [title, setTitle] = useState('')
  const [file, setFile] = useState<File | null>(null)

  const handleUpload = () => {
    if (!title.trim() || !file) return
    uploadMutation.mutate({ title, file }, { onSuccess: () => { setTitle(''); setFile(null) } })
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-end gap-2 bg-slate-50 border border-slate-200 rounded-lg p-3">
        <div className="flex-1">
          <label className="text-[9px] font-semibold text-slate-400 block mb-1">TITLE</label>
          <input value={title} onChange={e => setTitle(e.target.value)} placeholder="Document title…"
            className="w-full h-8 border border-slate-200 rounded px-2 text-[11px]" />
        </div>
        <div>
          <label className="text-[9px] font-semibold text-slate-400 block mb-1">FILE</label>
          <input type="file" onChange={e => setFile(e.target.files?.[0] ?? null)} className="text-[10px]" />
        </div>
        <button onClick={handleUpload} disabled={!title.trim() || !file || uploadMutation.isPending}
          className="flex items-center gap-1 text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
          <Upload className="w-3 h-3" /> {uploadMutation.isPending ? 'Uploading…' : 'Upload'}
        </button>
      </div>
      {uploadMutation.isError && <p className="text-[10px] text-red-600">{(uploadMutation.error as Error).message}</p>}

      {isLoading && <p className="text-[11px] text-slate-400">Loading…</p>}
      {error && <p className="text-[11px] text-red-600">{(error as Error).message}</p>}
      <div className="flex flex-col gap-1.5">
        {docs?.map(doc => (
          <div key={doc.id} className="flex items-center justify-between bg-white border border-slate-200 rounded-lg px-3 py-2">
            <div className="min-w-0">
              <p className="text-[11px] font-semibold text-slate-800">{doc.title} <span className="text-slate-400 font-normal">v{doc.version}{doc.is_latest ? ' (latest)' : ''}</span></p>
              <p className="text-[9px] text-slate-400">{doc.file_name} · {doc.content_type} · {doc.uploaded_by} · {formatFullDate(new Date(doc.created_at).getTime())}</p>
            </div>
            <div className="flex items-center gap-1.5 shrink-0">
              <button onClick={() => downloadResearchDoc(brief.id, doc)} className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
                <Download className="w-3 h-3" /> Download
              </button>
              <label className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50 cursor-pointer">
                <Upload className="w-3 h-3" /> New version
                <input type="file" className="hidden" onChange={e => {
                  const f = e.target.files?.[0]
                  if (f) versionMutation.mutate({ docId: doc.id, file: f })
                }} />
              </label>
            </div>
          </div>
        ))}
        {docs?.length === 0 && <p className="text-[11px] text-slate-400 py-4 text-center">No research docs uploaded yet.</p>}
      </div>
    </div>
  )
}

/* ── Guests tab ─────────────────────────────────────────────── */
function GuestQuestionBank({ guestId }: { guestId: string }) {
  const { data: questions } = useGuestQuestions(guestId)
  const createMutation = useCreateGuestQuestion(guestId)
  const [text, setText] = useState('')
  const [category, setCategory] = useState<QuestionCategory>('icebreaker')

  return (
    <div className="pl-3 border-l-2 border-slate-100 mt-2 flex flex-col gap-1.5">
      {questions?.map(q => (
        <p key={q.id} className="text-[10px] text-slate-600"><span className="font-semibold text-slate-400">[{q.category}]</span> {q.text}</p>
      ))}
      <div className="flex items-center gap-1.5 mt-1">
        <select value={category} onChange={e => setCategory(e.target.value as QuestionCategory)} className="h-7 border border-slate-200 rounded px-1.5 text-[9px] bg-white">
          {QUESTION_CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <input value={text} onChange={e => setText(e.target.value)} placeholder="Question text…" className="flex-1 h-7 border border-slate-200 rounded px-2 text-[10px]" />
        <button onClick={() => { if (text.trim()) createMutation.mutate({ category, text }, { onSuccess: () => setText('') }) }}
          className="text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">Add</button>
      </div>
    </div>
  )
}

function GuestsTab({ brief }: { brief: ApiShowBrief }) {
  const { data: guests, isLoading, error } = useGuestProfiles()
  const createMutation = useCreateGuestProfile()
  const confirmMutation = useRequestGuestConfirmation()
  const [expanded, setExpanded] = useState<string | null>(null)
  const [showNew, setShowNew] = useState(false)
  const [form, setForm] = useState({ name: '', title: '', domain_expertise: '', social_presence: '', on_camera_comfort: 'medium' as OnCameraComfort, language_preference: 'English' })

  return (
    <div className="flex flex-col gap-3">
      <p className="text-[10px] text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
        The guest roster is global (not per-episode) — the backend has no persisted &quot;guests confirmed for this brief&quot; list, only a confirmation-request trigger. Requesting confirmation sends a real notification but doesn&apos;t come back as a visible status here.
      </p>

      {!showNew ? (
        <button onClick={() => setShowNew(true)} className="self-start flex items-center gap-1 text-[10px] font-semibold text-slate-600 border border-slate-200 rounded px-2.5 py-1.5 hover:bg-slate-50">
          <Plus className="w-3 h-3" /> New Guest Profile
        </button>
      ) : (
        <div className="border border-slate-200 rounded-lg p-3 grid grid-cols-2 gap-2">
          <input placeholder="Name" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <input placeholder="Title" value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <input placeholder="Domain expertise (comma-separated)" value={form.domain_expertise} onChange={e => setForm(f => ({ ...f, domain_expertise: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px] col-span-2" />
          <input placeholder="Social presence" value={form.social_presence} onChange={e => setForm(f => ({ ...f, social_presence: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <input placeholder="Language preference" value={form.language_preference} onChange={e => setForm(f => ({ ...f, language_preference: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
          <select value={form.on_camera_comfort} onChange={e => setForm(f => ({ ...f, on_camera_comfort: e.target.value as OnCameraComfort }))} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
            {(['low', 'medium', 'high'] as OnCameraComfort[]).map(c => <option key={c} value={c}>{c}</option>)}
          </select>
          <div className="col-span-2 flex gap-2">
            <button onClick={() => {
              createMutation.mutate({ ...form, domain_expertise: form.domain_expertise.split(',').map(s => s.trim()).filter(Boolean) },
                { onSuccess: () => { setShowNew(false); setForm({ name: '', title: '', domain_expertise: '', social_presence: '', on_camera_comfort: 'medium', language_preference: 'English' }) } })
            }} disabled={!form.name.trim() || createMutation.isPending} className="text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">Save</button>
            <button onClick={() => setShowNew(false)} className="text-[10px] text-slate-500 px-3 py-1.5">Cancel</button>
          </div>
          {createMutation.isError && <p className="text-[10px] text-red-600 col-span-2">{(createMutation.error as Error).message}</p>}
        </div>
      )}

      {isLoading && <p className="text-[11px] text-slate-400">Loading…</p>}
      {error && <p className="text-[11px] text-red-600">{(error as Error).message}</p>}
      <div className="flex flex-col gap-1.5">
        {guests?.map(g => (
          <div key={g.id} className="bg-white border border-slate-200 rounded-lg px-3 py-2">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[11px] font-semibold text-slate-800">{g.name} <span className="text-slate-400 font-normal">— {g.title}</span></p>
                <p className="text-[9px] text-slate-400">{g.domain_expertise.join(', ')} · {g.on_camera_comfort} comfort · {g.language_preference}</p>
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                <button onClick={() => confirmMutation.mutate({ briefId: brief.id, guestId: g.id })} disabled={confirmMutation.isPending}
                  className="text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50 disabled:opacity-40">
                  Request Confirmation
                </button>
                <button onClick={() => setExpanded(e => e === g.id ? null : g.id)} className="text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
                  Questions
                </button>
              </div>
            </div>
            {expanded === g.id && <GuestQuestionBank guestId={g.id} />}
          </div>
        ))}
        {confirmMutation.isSuccess && <p className="text-[10px] text-green-700">Confirmation request sent.</p>}
        {confirmMutation.isError && <p className="text-[10px] text-red-600">{(confirmMutation.error as Error).message}</p>}
      </div>
    </div>
  )
}

/* ── Crew tab ───────────────────────────────────────────────── */
function CrewTab({ brief }: { brief: ApiShowBrief }) {
  const { data: crew, isLoading, error } = useCrewAssignments(brief.id)
  const createMutation = useCreateCrewAssignment(brief.id)
  const deleteMutation = useDeleteCrewAssignment(brief.id)
  const [form, setForm] = useState({ crew_member_name: '', crew_member_contact: '', role: 'director' as ApiCrewRole, call_time: '', wrap_time: '', location: '' })

  const handleAdd = () => {
    if (!form.crew_member_name.trim() || !form.call_time || !form.wrap_time) return
    createMutation.mutate({ ...form, call_time: new Date(form.call_time).toISOString(), wrap_time: new Date(form.wrap_time).toISOString() })
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <p className="text-[9px] font-semibold text-slate-400">CREW ASSIGNMENTS</p>
        <button onClick={() => downloadCallSheet(brief.id)} className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
          <Download className="w-3 h-3" /> Download Call Sheet (PDF)
        </button>
      </div>

      <div className="border border-slate-200 rounded-lg p-3 grid grid-cols-3 gap-2">
        <input placeholder="Name" value={form.crew_member_name} onChange={e => setForm(f => ({ ...f, crew_member_name: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <input placeholder="Contact" value={form.crew_member_contact} onChange={e => setForm(f => ({ ...f, crew_member_contact: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <select value={form.role} onChange={e => setForm(f => ({ ...f, role: e.target.value as ApiCrewRole }))} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
          {CREW_ROLES.map(r => <option key={r} value={r}>{r}</option>)}
        </select>
        <input type="datetime-local" value={form.call_time} onChange={e => setForm(f => ({ ...f, call_time: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <input type="datetime-local" value={form.wrap_time} onChange={e => setForm(f => ({ ...f, wrap_time: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <input placeholder="Location" value={form.location} onChange={e => setForm(f => ({ ...f, location: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <button onClick={handleAdd} disabled={createMutation.isPending} className="col-span-3 text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 self-start disabled:opacity-40">
          {createMutation.isPending ? 'Adding…' : 'Add Crew Member'}
        </button>
        {createMutation.isError && <p className="text-[10px] text-red-600 col-span-3">{(createMutation.error as Error).message}</p>}
      </div>

      {isLoading && <p className="text-[11px] text-slate-400">Loading…</p>}
      {error && <p className="text-[11px] text-red-600">{(error as Error).message}</p>}
      <div className="flex flex-col gap-1.5">
        {crew?.map(c => (
          <div key={c.id} className="flex items-center justify-between bg-white border border-slate-200 rounded-lg px-3 py-2">
            <div>
              <p className="text-[11px] font-semibold text-slate-800">{c.crew_member_name} <span className="text-slate-400 font-normal">— {c.role}</span></p>
              <p className="text-[9px] text-slate-400">{c.location} · {formatFullDate(new Date(c.call_time).getTime())} → {formatFullDate(new Date(c.wrap_time).getTime())}</p>
            </div>
            <button onClick={() => deleteMutation.mutate(c.id)} className="text-slate-300 hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button>
          </div>
        ))}
      </div>
    </div>
  )
}

/* ── Main page ──────────────────────────────────────────────── */
const TABS: { t: Tab; label: string; icon: React.ReactNode }[] = [
  { t: 'research', label: 'Research Docs', icon: <FileText className="w-3.5 h-3.5" /> },
  { t: 'script', label: 'Script', icon: <ClipboardList className="w-3.5 h-3.5" /> },
  { t: 'guests', label: 'Guests', icon: <Users className="w-3.5 h-3.5" /> },
  { t: 'crew', label: 'Crew', icon: <Video className="w-3.5 h-3.5" /> },
  { t: 'equipment', label: 'Equipment', icon: <ClipboardList className="w-3.5 h-3.5" /> },
]

export default function PreProductionPage() {
  const { data: briefs, isLoading } = useShowBriefs({ status_filter: 'approved', limit: 100 })
  const [briefId, setBriefId] = useState<string>('')
  const [tab, setTab] = useState<Tab>('research')

  const brief = briefs?.find(b => b.id === briefId)

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">
      <div className="bg-white border-b border-slate-200 px-5 py-3 shrink-0">
        <h1 className="text-[15px] font-bold text-slate-900">Pre-Production</h1>
        <p className="text-[10px] text-slate-400 mt-0.5">Research, script, guests, crew, and equipment — for an approved show brief.</p>
        <select value={briefId} onChange={e => setBriefId(e.target.value)} className="mt-2 h-8 border border-slate-200 rounded px-2 text-[12px] bg-white w-full max-w-md">
          <option value="">{isLoading ? 'Loading approved briefs…' : 'Select an approved show brief…'}</option>
          {briefs?.map(b => <option key={b.id} value={b.id}>{b.title} — {b.topic} (Ep {b.episode_number})</option>)}
        </select>
      </div>

      {!brief ? (
        <div className="flex-1 flex items-center justify-center text-[12px] text-slate-400">Select an approved show brief above to begin pre-production.</div>
      ) : (
        <>
          <div className="bg-white border-b border-slate-200 px-4 py-2 flex items-center gap-1 shrink-0">
            {TABS.map(({ t, label, icon }) => (
              <button key={t} onClick={() => setTab(t)}
                className={`flex items-center gap-1.5 text-[10px] font-semibold px-3 py-1.5 rounded-full border transition-colors ${
                  tab === t ? 'bg-slate-900 text-white border-slate-900' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                }`}>
                {icon} {label}
              </button>
            ))}
          </div>
          <div className="flex-1 overflow-y-auto p-4">
            <div className="max-w-4xl mx-auto">
              {tab === 'research' && <ResearchDocsTab brief={brief} />}
              {tab === 'script' && <ScriptEditor briefId={brief.id} />}
              {tab === 'guests' && <GuestsTab brief={brief} />}
              {tab === 'crew' && <CrewTab brief={brief} />}
              {tab === 'equipment' && <EquipmentBookingsPanel briefId={brief.id} />}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
