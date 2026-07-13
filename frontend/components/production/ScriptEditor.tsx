'use client'

import { useState } from 'react'
import { formatFullDate } from '@/lib/dataBank'
import {
  useScriptVersions, useCreateScript, useAdvanceScript, SCRIPT_STAGE_ORDER, type ApiScriptStage,
} from '@/lib/api/showBriefScripts'

/* Shared by /production/pre-production (Script tab) and /content/scripts —
   both are the same real Script resource (scoped to one show_brief_id, 7
   fixed stages: outline -> draft1 -> draft2 -> review -> approval -> final
   -> locked), just reached from two different nav sections. */
export default function ScriptEditor({ briefId }: { briefId: string }) {
  const { data: versions, isLoading, error } = useScriptVersions(briefId)
  const createMutation = useCreateScript(briefId)
  const advanceMutation = useAdvanceScript(briefId)
  const [content, setContent] = useState('')
  const [nextStage, setNextStage] = useState<ApiScriptStage>('draft1')

  const latest = versions?.find(v => v.is_latest)

  if (isLoading) return <p className="text-[11px] text-slate-400">Loading…</p>
  if (error) return <p className="text-[11px] text-red-600">{(error as Error).message}</p>

  if (!versions || versions.length === 0) {
    return (
      <div className="flex flex-col gap-2">
        <p className="text-[11px] text-slate-500">No script yet — create the initial outline.</p>
        <textarea value={content} onChange={e => setContent(e.target.value)} rows={4} placeholder="Outline content…"
          className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] resize-none" />
        <button onClick={() => createMutation.mutate(content, { onSuccess: () => setContent('') })} disabled={!content.trim() || createMutation.isPending}
          className="self-start text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
          {createMutation.isPending ? 'Creating…' : 'Create Outline'}
        </button>
        {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-1 flex-wrap">
        {SCRIPT_STAGE_ORDER.map((s, i) => (
          <span key={s} className={`text-[9px] font-bold px-2 py-1 rounded-full border ${
            latest && SCRIPT_STAGE_ORDER.indexOf(latest.stage) >= i ? 'bg-green-50 text-green-700 border-green-200' : 'border-slate-200 text-slate-400'
          }`}>{i + 1}. {s}</span>
        ))}
      </div>
      <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
        <p className="text-[9px] font-semibold text-slate-400 mb-1">CURRENT — v{latest?.version} · {latest?.stage} · by {latest?.author}</p>
        <p className="text-[11px] text-slate-700 whitespace-pre-wrap">{latest?.content}</p>
      </div>

      {latest?.stage !== 'locked' && (
        <div className="border border-slate-200 rounded-lg p-3 flex flex-col gap-2">
          <p className="text-[9px] font-semibold text-slate-400">ADVANCE / REVISE</p>
          <textarea value={content} onChange={e => setContent(e.target.value)} rows={3} placeholder="Updated content…"
            className="w-full border border-slate-200 rounded-lg px-3 py-2 text-[11px] resize-none" />
          <div className="flex items-center gap-2">
            <select value={nextStage} onChange={e => setNextStage(e.target.value as ApiScriptStage)}
              className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
              {SCRIPT_STAGE_ORDER.map(s => <option key={s} value={s}>{s}</option>)}
            </select>
            <button onClick={() => advanceMutation.mutate({ content, stage: nextStage }, { onSuccess: () => setContent('') })}
              disabled={!content.trim() || advanceMutation.isPending}
              className="text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
              {advanceMutation.isPending ? 'Saving…' : 'Save New Version'}
            </button>
          </div>
          {advanceMutation.isError && <p className="text-[10px] text-red-600">{(advanceMutation.error as Error).message}</p>}
        </div>
      )}

      <div>
        <p className="text-[9px] font-semibold text-slate-400 mb-1">VERSION HISTORY</p>
        <div className="flex flex-col gap-1">
          {versions.slice().reverse().map(v => (
            <p key={v.id} className="text-[10px] text-slate-500">v{v.version} · {v.stage} · {v.author} · {formatFullDate(new Date(v.created_at).getTime())}</p>
          ))}
        </div>
      </div>
    </div>
  )
}
