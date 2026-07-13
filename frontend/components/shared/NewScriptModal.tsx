'use client'

import { useState } from 'react'
import {
  FileText, X, ChevronDown, Paperclip, Lock,
} from 'lucide-react'
import {
  STAGES, STATUS_OPTIONS, DOCUMENT_TYPES, FORMAT_TYPES, LANGUAGES, WRITERS, EDITORS,
  EMPTY_SCRIPT_FORM, makeAutoFields,
  type ScriptFormInput, type ScriptAutoFields, type DocumentType,
} from '@/lib/scripts'

export interface NewScriptModalProps {
  /** Total scripts already in the list this modal is creating into — drives the auto Script ID. */
  existingCount: number
  /** When arriving from an episode already in context, these three fields are locked (read-only). */
  lockedContext?: { showName: string; episodeNumber: string; seasonNumber: string }
  onClose: () => void
  onCreate: (input: ScriptFormInput, auto: ScriptAutoFields) => void
}

function Field({ label, required, children }: { label: string; required?: boolean; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-[11px] font-semibold text-slate-700">
        {label} {required && <span className="text-red-500">*</span>}
      </label>
      {children}
    </div>
  )
}

const inputCls = 'h-8 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors'
const selectCls = `${inputCls} bg-white appearance-none pr-8 w-full`

export default function NewScriptModal({ existingCount, lockedContext, onClose, onCreate }: NewScriptModalProps) {
  const [form, setForm] = useState<ScriptFormInput>({
    ...EMPTY_SCRIPT_FORM,
    ...(lockedContext ?? {}),
  })
  const [auto, setAuto] = useState<ScriptAutoFields>(() => makeAutoFields(existingCount))
  const [error, setError] = useState('')

  function set<K extends keyof ScriptFormInput>(key: K, value: ScriptFormInput[K]) {
    setForm(f => ({ ...f, [key]: value }))
  }

  function setAutoField<K extends keyof ScriptAutoFields>(key: K, value: ScriptAutoFields[K]) {
    setAuto(a => ({ ...a, [key]: value }))
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!form.scriptName.trim()) return setError('Script Name is required.')
    if (!lockedContext && !form.showName.trim()) return setError('Show Name is required.')
    if (!lockedContext && !form.episodeNumber.trim()) return setError('Episode Number is required.')
    if (!form.formatType) return setError('Select a Format Type.')
    if (!form.assignedWriter) return setError('Assign a writer.')
    setError('')
    onCreate(form, auto)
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
              <FileText className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-[15px] font-bold text-slate-900">New Script</h2>
              <p className="text-[10px] text-slate-400">Script ID, version, and timestamps are prefilled automatically — edit if needed</p>
            </div>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-5">

          {/* Auto fields — prefilled, still editable */}
          <div className="grid grid-cols-3 gap-3 bg-slate-50 border border-slate-200 rounded-lg px-3 py-3">
            <Field label="Script ID">
              <input value={auto.id} onChange={e => setAutoField('id', e.target.value)} className={`${inputCls} bg-white`} />
            </Field>
            <Field label="Created By">
              <input value={auto.createdBy} onChange={e => setAutoField('createdBy', e.target.value)} className={`${inputCls} bg-white`} />
            </Field>
            <Field label="Created On">
              <input value={auto.createdOn} onChange={e => setAutoField('createdOn', e.target.value)} className={`${inputCls} bg-white`} />
            </Field>
            <Field label="Version">
              <input value={auto.version} onChange={e => setAutoField('version', e.target.value)} className={`${inputCls} bg-white`} />
            </Field>
            <Field label="Last Updated">
              <input value={auto.lastUpdated} onChange={e => setAutoField('lastUpdated', e.target.value)} className={`${inputCls} bg-white`} />
            </Field>
            <Field label="Word Count">
              <input
                type="number" min={0} value={auto.wordCount}
                onChange={e => setAutoField('wordCount', Math.max(0, Number(e.target.value) || 0))}
                className={`${inputCls} bg-white`}
              />
            </Field>
          </div>

          {/* Identity */}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Script Name" required>
              <input required value={form.scriptName} onChange={e => set('scriptName', e.target.value)}
                placeholder="e.g. Water Crisis Episode" className={inputCls} />
            </Field>
            <Field label="Show Name" required>
              {lockedContext ? (
                <div className="h-8 flex items-center gap-1.5 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-500 bg-slate-50">
                  <Lock className="w-3 h-3 text-slate-400" /> {lockedContext.showName}
                </div>
              ) : (
                <input required value={form.showName} onChange={e => set('showName', e.target.value)}
                  placeholder="e.g. Body Lab Show" className={inputCls} />
              )}
            </Field>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Field label="Episode Number" required>
              {lockedContext ? (
                <div className="h-8 flex items-center gap-1.5 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-500 bg-slate-50">
                  <Lock className="w-3 h-3 text-slate-400" /> {lockedContext.episodeNumber}
                </div>
              ) : (
                <input required value={form.episodeNumber} onChange={e => set('episodeNumber', e.target.value)}
                  placeholder="e.g. EP.006" className={inputCls} />
              )}
            </Field>
            <Field label="Season Number">
              {lockedContext ? (
                <div className="h-8 flex items-center gap-1.5 border border-slate-200 rounded-lg px-3 text-[12px] text-slate-500 bg-slate-50">
                  <Lock className="w-3 h-3 text-slate-400" /> {lockedContext.seasonNumber}
                </div>
              ) : (
                <input value={form.seasonNumber} onChange={e => set('seasonNumber', e.target.value)}
                  placeholder="e.g. Season 2" className={inputCls} />
              )}
            </Field>
          </div>

          {/* Content */}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Language">
              <div className="relative">
                <select value={form.language} onChange={e => set('language', e.target.value)} className={selectCls}>
                  {LANGUAGES.map(l => <option key={l}>{l}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
            <Field label="Format Type" required>
              <div className="relative">
                <select required value={form.formatType} onChange={e => set('formatType', e.target.value)} className={selectCls}>
                  <option value="">Select format…</option>
                  {FORMAT_TYPES.map(f => <option key={f}>{f}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
          </div>

          <Field label="Concept">
            <input value={form.concept} onChange={e => set('concept', e.target.value)}
              placeholder="One-line description" className={inputCls} />
          </Field>

          <Field label="Total Duration (minutes)">
            <input type="number" min={1} value={form.totalDurationMin} onChange={e => set('totalDurationMin', e.target.value)}
              placeholder="e.g. 28" className={`${inputCls} w-32`} />
          </Field>

          <Field label="Director's Notes">
            <textarea rows={3} value={form.directorsNotes} onChange={e => set('directorsNotes', e.target.value)}
              placeholder="Free text — tone, pacing, staging notes for the director…"
              className="border border-slate-200 rounded-lg px-3 py-2 text-[12px] text-slate-800 placeholder:text-slate-400 resize-none focus:outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-400/30 transition-colors leading-relaxed" />
          </Field>

          {/* Assignment */}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Assigned Writer" required>
              <div className="relative">
                <select required value={form.assignedWriter} onChange={e => set('assignedWriter', e.target.value)} className={selectCls}>
                  <option value="">Select writer…</option>
                  {WRITERS.map(w => <option key={w}>{w}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
            <Field label="Assigned Editor">
              <div className="relative">
                <select value={form.assignedEditor} onChange={e => set('assignedEditor', e.target.value)} className={selectCls}>
                  <option value="">Select editor…</option>
                  {EDITORS.map(ed => <option key={ed}>{ed}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Field label="Current Stage">
              <div className="relative">
                <select value={form.currentStage} onChange={e => set('currentStage', e.target.value as ScriptFormInput['currentStage'])} className={selectCls}>
                  {STAGES.map(s => <option key={s}>{s}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
            <Field label="Status">
              <div className="relative">
                <select value={form.status} onChange={e => set('status', e.target.value as ScriptFormInput['status'])} className={selectCls}>
                  {STATUS_OPTIONS.map(s => <option key={s}>{s}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
          </div>

          {/* Document */}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Document Upload">
              <label className="h-8 flex items-center gap-1.5 border border-dashed border-slate-300 rounded-lg px-3 text-[11px] text-slate-500 cursor-pointer hover:bg-slate-50 transition-colors">
                <Paperclip className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span className="truncate">{form.documentFileName || 'Choose a file…'}</span>
                <input
                  type="file" className="hidden"
                  onChange={e => set('documentFileName', e.target.files?.[0]?.name ?? '')}
                />
              </label>
            </Field>
            <Field label="Document Type">
              <div className="relative">
                <select value={form.documentType} onChange={e => set('documentType', e.target.value as DocumentType)} className={selectCls}>
                  <option value="">Select type…</option>
                  {DOCUMENT_TYPES.map(d => <option key={d}>{d}</option>)}
                </select>
                <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 pointer-events-none" />
              </div>
            </Field>
          </div>

          {/* Dates */}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Script Due Date">
              <input type="date" value={form.scriptDueDate} onChange={e => set('scriptDueDate', e.target.value)} className={inputCls} />
            </Field>
            <Field label="Air Date">
              <input type="date" value={form.airDate} onChange={e => set('airDate', e.target.value)} className={inputCls} />
            </Field>
          </div>

          {error && <p className="text-[10px] text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">{error}</p>}
        </form>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-3.5 border-t border-slate-100 bg-slate-50 shrink-0">
          <p className="text-[10px] text-slate-400">Fields marked <span className="text-red-500">*</span> are required</p>
          <div className="flex items-center gap-2">
            <button type="button" onClick={onClose}
              className="h-8 px-4 rounded-lg text-[12px] font-medium text-slate-600 border border-slate-200 bg-white hover:bg-slate-50 transition-colors">
              Cancel
            </button>
            <button type="submit" onClick={handleSubmit}
              className="h-8 px-5 rounded-lg text-[12px] font-semibold text-white hover:opacity-90 transition-opacity"
              style={{ backgroundColor: '#723d46' }}>
              Create Script
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
