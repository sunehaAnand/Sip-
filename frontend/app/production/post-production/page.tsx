'use client'

import { useState } from 'react'
import { Upload, Download, CheckCircle2, XCircle, Clock, Shield } from 'lucide-react'
import { useShowBriefs } from '@/lib/api/showBriefs'
import { formatFullDate } from '@/lib/dataBank'
import {
  useEditVersions, useCreateEditVersion, useAdvanceEditVersion, useSignOffEditVersion, downloadEditVersion,
  EDIT_LEVEL_ORDER, type EditLevel,
} from '@/lib/api/editVersions'
import {
  useQCChecklist, useCreateQCChecklist, useSignOffQCItem, QC_ITEMS, type QCChecklistItem,
} from '@/lib/api/qcChecklist'

const QC_ITEM_LABELS: Record<QCChecklistItem, string> = {
  audio_levels: 'Audio Levels',
  color_grading: 'Color Grading',
  caption_accuracy: 'Caption Accuracy',
  lower_thirds_accuracy: 'Lower Thirds Accuracy',
  brand_guidelines_compliance: 'Brand Guidelines Compliance',
  duration_compliance: 'Duration Compliance',
  watermark_placement: 'Watermark Placement',
  transition_smoothness: 'Transition Smoothness',
  export_format_compliance: 'Export Format Compliance',
}

function QCPanel({ briefId, versionId }: { briefId: string; versionId: string }) {
  const { data: qc, isLoading } = useQCChecklist(briefId, versionId)
  const createMutation = useCreateQCChecklist(briefId, versionId)
  const signOffMutation = useSignOffQCItem(briefId, versionId)
  const [notes, setNotes] = useState<Record<string, string>>({})

  if (isLoading) return <p className="text-[11px] text-slate-400">Loading QC…</p>

  if (!qc) {
    return (
      <div className="border border-slate-200 rounded-lg p-3 flex flex-col items-start gap-2">
        <p className="text-[11px] text-slate-500">No QC checklist started for this Master version yet.</p>
        <button onClick={() => createMutation.mutate()} disabled={createMutation.isPending}
          className="text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
          {createMutation.isPending ? 'Starting…' : 'Start QC Checklist'}
        </button>
        {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}
      </div>
    )
  }

  return (
    <div className="border border-slate-200 rounded-lg p-3 flex flex-col gap-2">
      <div className={`flex items-center gap-2 rounded-lg px-3 py-2 border ${
        qc.status === 'passed' ? 'bg-green-50 border-green-200' : qc.status === 'failed' ? 'bg-red-50 border-red-200' : 'bg-amber-50 border-amber-200'
      }`}>
        {qc.status === 'passed' ? <CheckCircle2 className="w-4 h-4 text-green-600" /> : qc.status === 'failed' ? <XCircle className="w-4 h-4 text-red-500" /> : <Clock className="w-4 h-4 text-amber-500" />}
        <p className="text-[11px] font-bold">{qc.status.toUpperCase()} — QC score {qc.qc_score}</p>
      </div>
      <div className="flex flex-col gap-1.5">
        {QC_ITEMS.map(item => {
          const entry = qc.checklist[item]
          const decided = entry?.passed !== null && entry?.passed !== undefined
          return (
            <div key={item} className="flex items-center justify-between gap-2 bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5">
              <span className="text-[10px] font-medium text-slate-700">{QC_ITEM_LABELS[item]}</span>
              {decided ? (
                <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${entry.passed ? 'text-green-700 bg-green-50' : 'text-red-600 bg-red-50'}`}>
                  {entry.passed ? 'Pass' : 'Fail'}
                </span>
              ) : (
                <div className="flex items-center gap-1">
                  <input value={notes[item] ?? ''} onChange={e => setNotes(n => ({ ...n, [item]: e.target.value }))} placeholder="Notes…"
                    className="h-6 border border-slate-200 rounded px-1.5 text-[9px] w-28" />
                  <button onClick={() => signOffMutation.mutate({ item, passed: true, notes: notes[item] })} className="text-[9px] font-bold text-white bg-green-600 rounded px-1.5 py-0.5">Pass</button>
                  <button onClick={() => signOffMutation.mutate({ item, passed: false, notes: notes[item] })} className="text-[9px] font-bold text-white bg-red-600 rounded px-1.5 py-0.5">Fail</button>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default function PostProductionPage() {
  const { data: briefs, isLoading } = useShowBriefs({ status_filter: 'approved', limit: 100 })
  const [briefId, setBriefId] = useState('')
  const { data: versions, isLoading: versionsLoading, error } = useEditVersions(briefId || null)
  const createMutation = useCreateEditVersion(briefId)
  const advanceMutation = useAdvanceEditVersion(briefId)
  const signOffMutation = useSignOffEditVersion(briefId)
  const [advanceLevel, setAdvanceLevel] = useState<EditLevel>('rough')

  const latest = versions?.find(v => v.is_latest)

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">
      <div className="bg-white border-b border-slate-200 px-5 py-3 shrink-0">
        <h1 className="text-[15px] font-bold text-slate-900">Post-Production</h1>
        <p className="text-[10px] text-slate-400 mt-0.5">4-level edit tracker (raw → rough → fine → master) and QC for the Master version.</p>
        <select value={briefId} onChange={e => setBriefId(e.target.value)} className="mt-2 h-8 border border-slate-200 rounded px-2 text-[12px] bg-white w-full max-w-md">
          <option value="">{isLoading ? 'Loading approved briefs…' : 'Select an approved show brief…'}</option>
          {briefs?.map(b => <option key={b.id} value={b.id}>{b.title} — {b.topic} (Ep {b.episode_number})</option>)}
        </select>
      </div>

      {!briefId ? (
        <div className="flex-1 flex items-center justify-center text-[12px] text-slate-400">Select an approved show brief above to begin.</div>
      ) : (
        <div className="flex-1 overflow-y-auto p-4">
          <div className="max-w-3xl mx-auto flex flex-col gap-4">
            {versionsLoading && <p className="text-[11px] text-slate-400">Loading…</p>}
            {error && <p className="text-[11px] text-red-600">{(error as Error).message}</p>}

            {!versionsLoading && !error && (!versions || versions.length === 0) && (
              <div className="border border-slate-200 rounded-lg p-3 flex flex-col items-start gap-2">
                <p className="text-[11px] text-slate-500">No edit version yet — upload the initial RAW cut.</p>
                <input type="file" onChange={e => { const f = e.target.files?.[0]; if (f) createMutation.mutate(f) }} className="text-[10px]" />
                {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}
              </div>
            )}

            {versions && versions.length > 0 && (
              <>
                <div className="flex items-center gap-1 flex-wrap">
                  {EDIT_LEVEL_ORDER.map((lvl, i) => (
                    <span key={lvl} className={`text-[9px] font-bold px-2 py-1 rounded-full border ${
                      latest && EDIT_LEVEL_ORDER.indexOf(latest.level) >= i ? 'bg-green-50 text-green-700 border-green-200' : 'border-slate-200 text-slate-400'
                    }`}>{i + 1}. {lvl}</span>
                  ))}
                </div>

                <div className="border border-slate-200 rounded-lg p-3">
                  <p className="text-[9px] font-semibold text-slate-400 mb-1">CURRENT — v{latest?.version} · {latest?.level}</p>
                  <p className="text-[11px] text-slate-700">{latest?.file_name} · {latest?.content_type} · uploaded by {latest?.uploaded_by}</p>
                  {latest?.signed_off_by && (
                    <p className="text-[10px] text-green-700 mt-1 flex items-center gap-1"><Shield className="w-3 h-3" /> Signed off by {latest.signed_off_by} · {latest.signed_off_at ? formatFullDate(new Date(latest.signed_off_at).getTime()) : ''}</p>
                  )}
                  <div className="flex items-center gap-2 mt-2">
                    <button onClick={() => latest && downloadEditVersion(briefId, latest)} className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
                      <Download className="w-3 h-3" /> Download
                    </button>
                    {latest && !latest.signed_off_by && (
                      <button onClick={() => signOffMutation.mutate(latest.id)} disabled={signOffMutation.isPending}
                        className="text-[9px] font-semibold text-white bg-green-600 rounded px-2 py-1 disabled:opacity-40">
                        {signOffMutation.isPending ? 'Signing…' : 'Sign Off This Version'}
                      </button>
                    )}
                  </div>
                </div>

                {latest && latest.level !== 'master' && (
                  <div className="border border-slate-200 rounded-lg p-3 flex items-center gap-2">
                    <span className="text-[9px] font-semibold text-slate-400">ADVANCE TO:</span>
                    <select value={advanceLevel} onChange={e => setAdvanceLevel(e.target.value as EditLevel)} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
                      {EDIT_LEVEL_ORDER.filter(l => l !== 'raw').map(l => <option key={l} value={l}>{l}</option>)}
                    </select>
                    <label className="flex items-center gap-1.5 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2.5 py-1.5 hover:bg-slate-50 cursor-pointer">
                      <Upload className="w-3 h-3" /> Upload &amp; Advance
                      <input type="file" className="hidden" onChange={e => {
                        const f = e.target.files?.[0]
                        if (f) advanceMutation.mutate({ level: advanceLevel, file: f })
                      }} />
                    </label>
                    {advanceMutation.isError && <p className="text-[10px] text-red-600">{(advanceMutation.error as Error).message}</p>}
                  </div>
                )}

                {versions.length > 1 && (
                  <div>
                    <p className="text-[9px] font-semibold text-slate-400 mb-1">VERSION HISTORY</p>
                    <div className="flex flex-col gap-1">
                      {versions.slice().reverse().map(v => (
                        <p key={v.id} className="text-[10px] text-slate-500">v{v.version} · {v.level} · {v.uploaded_by} · {formatFullDate(new Date(v.created_at).getTime())}</p>
                      ))}
                    </div>
                  </div>
                )}

                {latest?.level === 'master' && (
                  <div>
                    <p className="text-[9px] font-semibold text-slate-400 mb-1.5">QC CHECKLIST (9-ITEM, MASTER VERSION ONLY)</p>
                    <QCPanel briefId={briefId} versionId={latest.id} />
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
