'use client'

import { useState } from 'react'
import { FileText } from 'lucide-react'
import { useShowBriefs } from '@/lib/api/showBriefs'
import ScriptEditor from '@/components/production/ScriptEditor'

/* Real Script (backend model, via lib/api/showBriefScripts.ts) is text
   content with a fixed 7-stage pipeline (outline -> draft1 -> draft2 ->
   review -> approval -> final -> locked), one per show_brief_id — not the
   old mock's per-episode grid with attached research docs, linked guest
   question banks, or a separate "editorial sign-off" gate layered on top.
   Those cross-links have no backing field on the Script model itself (research
   docs and guest questions are separate resources under the same brief,
   already reachable from their own Pre-Production tabs) — dropped here to
   avoid fabricating a relationship that doesn't exist. Shares ScriptEditor
   with the Pre-Production page's Script tab; same resource, same rewrite. */
export default function ScriptsPage() {
  const { data: briefs, isLoading, error } = useShowBriefs({ status_filter: 'approved', limit: 30 })
  const [briefId, setBriefId] = useState('')

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">
      <div className="bg-white border-b border-slate-200 px-5 py-3 shrink-0">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-slate-500" />
          <h1 className="text-[15px] font-bold text-slate-900">Scripts</h1>
        </div>
        <p className="text-[10px] text-slate-400 mt-0.5">7-stage script pipeline (outline → draft1 → draft2 → review → approval → final → locked) per show brief.</p>
        <select value={briefId} onChange={e => setBriefId(e.target.value)} className="mt-2 h-8 border border-slate-200 rounded px-2 text-[12px] bg-white w-full max-w-md">
          <option value="">{isLoading ? 'Loading approved briefs…' : 'Select a show brief…'}</option>
          {briefs?.map(b => <option key={b.id} value={b.id}>{b.title} — {b.topic} (Ep {b.episode_number})</option>)}
        </select>
        {error && <p className="text-[10px] text-red-600 mt-1">{(error as Error).message}</p>}
      </div>

      {!briefId ? (
        <div className="flex-1 flex items-center justify-center text-[12px] text-slate-400">Select a show brief above to view or edit its script.</div>
      ) : (
        <div className="flex-1 overflow-y-auto p-4">
          <div className="max-w-3xl mx-auto">
            <ScriptEditor briefId={briefId} />
          </div>
        </div>
      )}
    </div>
  )
}
