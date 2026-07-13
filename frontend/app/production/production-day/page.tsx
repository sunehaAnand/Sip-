'use client'

import { useState } from 'react'
import { CheckCircle2, XCircle, Clock, ClipboardCheck } from 'lucide-react'
import { useShowBriefs } from '@/lib/api/showBriefs'
import EquipmentBookingsPanel from '@/components/production/EquipmentBookingsPanel'
import {
  useGoNoGoCheck, useCreateGoNoGoCheck, useSignOffGoNoGoItem, GO_NO_GO_ITEMS, type GoNoGoItem,
} from '@/lib/api/goNoGo'
import { formatFullDate } from '@/lib/dataBank'

/* No Scene/ShotList/Incident/live-dashboard entities exist in the backend
   near ShowBrief, so the mock's "live shoot dashboard" (scene timeline, shot
   list, incident log) is dropped entirely — nothing to wire it to. The
   Go/No-Go checklist + equipment bookings are real; "Director Sign-Off" is
   just the natural consequence of signing off every item (status flips to
   go/no_go automatically server-side, no separate sign-off action exists). */

const ITEM_LABELS: Record<GoNoGoItem, string> = {
  crew_confirmed: 'Crew Confirmed',
  equipment_ready: 'Equipment Ready',
  script_locked: 'Script Locked',
  guest_confirmed: 'Guest Confirmed',
  location_secured: 'Location Secured',
  power_connectivity_verified: 'Power & Connectivity Verified',
  av_equipment_tested: 'A/V Equipment Tested',
  lighting_verified: 'Lighting Verified',
  legal_clearance: 'Legal Clearance',
  safety_check: 'Safety Check',
}

function GoNoGoTab({ briefId }: { briefId: string }) {
  const { data: check, isLoading } = useGoNoGoCheck(briefId)
  const createMutation = useCreateGoNoGoCheck(briefId)
  const signOffMutation = useSignOffGoNoGoItem(briefId)
  const [notes, setNotes] = useState<Record<string, string>>({})

  if (isLoading) return <p className="text-[11px] text-slate-400">Loading…</p>

  if (!check) {
    return (
      <div className="flex flex-col items-start gap-2">
        <p className="text-[11px] text-slate-500">No Go/No-Go check started for this brief yet.</p>
        <button onClick={() => createMutation.mutate()} disabled={createMutation.isPending}
          className="text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
          {createMutation.isPending ? 'Starting…' : 'Start Go/No-Go Check'}
        </button>
        {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}
      </div>
    )
  }

  const passedCount = GO_NO_GO_ITEMS.filter(i => check.checklist[i]?.passed === true).length

  return (
    <div className="flex flex-col gap-3">
      <div className={`flex items-center gap-2 rounded-lg px-3 py-2.5 border ${
        check.status === 'go' ? 'bg-green-50 border-green-200' : check.status === 'no_go' ? 'bg-red-50 border-red-200' : 'bg-amber-50 border-amber-200'
      }`}>
        {check.status === 'go' ? <CheckCircle2 className="w-4 h-4 text-green-600" /> : check.status === 'no_go' ? <XCircle className="w-4 h-4 text-red-500" /> : <Clock className="w-4 h-4 text-amber-500" />}
        <p className={`text-[12px] font-bold ${check.status === 'go' ? 'text-green-800' : check.status === 'no_go' ? 'text-red-700' : 'text-amber-800'}`}>
          {check.status === 'go' ? 'GO — cleared for production' : check.status === 'no_go' ? 'NO-GO — at least one item failed' : `Pending — ${passedCount}/${GO_NO_GO_ITEMS.length} items signed off`}
        </p>
      </div>

      <div className="flex flex-col gap-1.5">
        {GO_NO_GO_ITEMS.map(item => {
          const entry = check.checklist[item]
          const decided = entry?.passed !== null && entry?.passed !== undefined
          return (
            <div key={item} className="bg-white border border-slate-200 rounded-lg px-3 py-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-medium text-slate-700">{ITEM_LABELS[item]}</span>
                {decided ? (
                  <span className={`inline-flex items-center gap-1 text-[9px] font-bold border rounded-full px-2 py-0.5 ${
                    entry.passed ? 'bg-green-50 text-green-700 border-green-200' : 'bg-red-50 text-red-600 border-red-200'
                  }`}>
                    {entry.passed ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />} {entry.passed ? 'Passed' : 'Failed'} — {entry.signed_off_by}
                  </span>
                ) : (
                  <div className="flex items-center gap-1.5">
                    <input value={notes[item] ?? ''} onChange={e => setNotes(n => ({ ...n, [item]: e.target.value }))} placeholder="Notes…"
                      className="h-7 border border-slate-200 rounded px-2 text-[10px] w-40" />
                    <button onClick={() => signOffMutation.mutate({ item, passed: true, notes: notes[item] })} disabled={signOffMutation.isPending}
                      className="text-[9px] font-bold text-white bg-green-600 rounded px-2 py-1 disabled:opacity-40">Pass</button>
                    <button onClick={() => signOffMutation.mutate({ item, passed: false, notes: notes[item] })} disabled={signOffMutation.isPending}
                      className="text-[9px] font-bold text-white bg-red-600 rounded px-2 py-1 disabled:opacity-40">Fail</button>
                  </div>
                )}
              </div>
              {entry?.notes && <p className="text-[9px] text-slate-400 mt-1">{entry.notes}</p>}
              {entry?.signed_off_at && <p className="text-[8px] text-slate-300 mt-0.5">{formatFullDate(new Date(entry.signed_off_at).getTime())}</p>}
            </div>
          )
        })}
      </div>
      {signOffMutation.isError && <p className="text-[10px] text-red-600">{(signOffMutation.error as Error).message}</p>}
    </div>
  )
}

type Tab = 'go-no-go' | 'equipment'

export default function ProductionDayPage() {
  const { data: briefs, isLoading } = useShowBriefs({ status_filter: 'approved', limit: 100 })
  const [briefId, setBriefId] = useState('')
  const [tab, setTab] = useState<Tab>('go-no-go')
  const brief = briefs?.find(b => b.id === briefId)

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">
      <div className="bg-white border-b border-slate-200 px-5 py-3 shrink-0">
        <h1 className="text-[15px] font-bold text-slate-900">Production Day</h1>
        <p className="text-[10px] text-slate-400 mt-0.5">Go/No-Go gate and equipment status for an approved show brief.</p>
        <select value={briefId} onChange={e => setBriefId(e.target.value)} className="mt-2 h-8 border border-slate-200 rounded px-2 text-[12px] bg-white w-full max-w-md">
          <option value="">{isLoading ? 'Loading approved briefs…' : 'Select an approved show brief…'}</option>
          {briefs?.map(b => <option key={b.id} value={b.id}>{b.title} — {b.topic} (Ep {b.episode_number})</option>)}
        </select>
      </div>

      {!brief ? (
        <div className="flex-1 flex items-center justify-center text-[12px] text-slate-400">Select an approved show brief above to begin.</div>
      ) : (
        <>
          <div className="bg-white border-b border-slate-200 px-4 py-2 flex items-center gap-1 shrink-0">
            {([
              { t: 'go-no-go', label: 'Go / No-Go', icon: <ClipboardCheck className="w-3.5 h-3.5" /> },
              { t: 'equipment', label: 'Equipment', icon: <ClipboardCheck className="w-3.5 h-3.5" /> },
            ] as { t: Tab; label: string; icon: React.ReactNode }[]).map(({ t, label, icon }) => (
              <button key={t} onClick={() => setTab(t)}
                className={`flex items-center gap-1.5 text-[10px] font-semibold px-3 py-1.5 rounded-full border transition-colors ${
                  tab === t ? 'bg-slate-900 text-white border-slate-900' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                }`}>
                {icon} {label}
              </button>
            ))}
          </div>
          <div className="flex-1 overflow-y-auto p-4">
            <div className="max-w-3xl mx-auto">
              {tab === 'go-no-go' && <GoNoGoTab briefId={brief.id} />}
              {tab === 'equipment' && <EquipmentBookingsPanel briefId={brief.id} />}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
