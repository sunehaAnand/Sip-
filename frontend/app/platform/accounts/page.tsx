'use client'

import { useState } from 'react'
import { Plus, Trash2, Pencil, Power } from 'lucide-react'
import {
  usePublishTargets, useCreatePublishTarget, useUpdatePublishTarget, useDeletePublishTarget,
  PLATFORMS, type ApiPublishTarget, type Platform,
} from '@/lib/api/publishTargets'

/* The old mock showed followers/reach/engagement/permissions/token-expiry
   per connected account — none of that exists on PublishTargetRead (just
   name, platform, account_identifier, credential_vault_ref, active). This
   is a credential registry, not an analytics dashboard; those numbers
   belong to M13 (and even there, only at the episode-performance level,
   not per platform account). */

interface TargetForm {
  name: string; platform: Platform; account_identifier: string; credential_vault_ref: string
}
const EMPTY_FORM: TargetForm = { name: '', platform: 'youtube', account_identifier: '', credential_vault_ref: '' }

function TargetCard({ target }: { target: ApiPublishTarget }) {
  const updateMutation = useUpdatePublishTarget()
  const deleteMutation = useDeletePublishTarget()

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-2">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[13px] font-bold text-slate-900">{target.name}</p>
          <p className="text-[10px] text-slate-500">{target.platform} · {target.account_identifier}</p>
        </div>
        <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full border ${target.active ? 'bg-green-50 text-green-700 border-green-200' : 'bg-slate-100 text-slate-400 border-slate-200'}`}>
          {target.active ? 'Active' : 'Inactive'}
        </span>
      </div>
      <p className="text-[9px] text-slate-400">Credential ref: {target.credential_vault_ref}</p>
      <div className="flex items-center gap-2 pt-1 border-t border-slate-100">
        <button onClick={() => updateMutation.mutate({ targetId: target.id, active: !target.active })}
          className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1 hover:bg-slate-50">
          <Power className="w-3 h-3" /> {target.active ? 'Deactivate' : 'Activate'}
        </button>
        <button onClick={() => deleteMutation.mutate(target.id)} className="text-slate-300 hover:text-red-500 ml-auto"><Trash2 className="w-3.5 h-3.5" /></button>
      </div>
      {updateMutation.isError && <p className="text-[9px] text-red-600">{(updateMutation.error as Error).message}</p>}
    </div>
  )
}

export default function PlatformAccountsPage() {
  const { data: targets, isLoading, error } = usePublishTargets()
  const createMutation = useCreatePublishTarget()
  const [showNew, setShowNew] = useState(false)
  const [form, setForm] = useState<TargetForm>(EMPTY_FORM)

  const handleCreate = () => {
    if (!form.name.trim() || !form.account_identifier.trim() || !form.credential_vault_ref.trim()) return
    createMutation.mutate(form, { onSuccess: () => { setShowNew(false); setForm(EMPTY_FORM) } })
  }

  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-4">
      <div className="max-w-4xl mx-auto flex flex-col gap-4">
        <div className="bg-white border border-slate-200 rounded-xl px-5 py-3 flex items-center justify-between">
          <div>
            <h1 className="text-[15px] font-bold text-slate-900">Platform Accounts</h1>
            <p className="text-[10px] text-slate-400 mt-0.5">M11 — publish targets (credential registry), one per connected platform account.</p>
          </div>
          <button onClick={() => setShowNew(s => !s)} className="flex items-center gap-1.5 text-[10px] font-bold text-white rounded-lg px-3 py-1.5" style={{ backgroundColor: '#723d46' }}>
            <Plus className="w-3.5 h-3.5" /> New Target
          </button>
        </div>

        {showNew && (
          <div className="bg-white border border-slate-200 rounded-xl p-4 grid grid-cols-2 gap-2">
            <input placeholder="Display name" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
            <select value={form.platform} onChange={e => setForm(f => ({ ...f, platform: e.target.value as Platform }))} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
              {PLATFORMS.map(p => <option key={p} value={p}>{p}</option>)}
            </select>
            <input placeholder="Account identifier (handle/channel id)" value={form.account_identifier} onChange={e => setForm(f => ({ ...f, account_identifier: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px] col-span-2" />
            <input placeholder="Credential vault reference" value={form.credential_vault_ref} onChange={e => setForm(f => ({ ...f, credential_vault_ref: e.target.value }))} className="h-8 border border-slate-200 rounded px-2 text-[11px] col-span-2" />
            <button onClick={handleCreate} disabled={createMutation.isPending} className="col-span-2 self-start text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40 flex items-center gap-1">
              <Pencil className="w-3 h-3" /> {createMutation.isPending ? 'Creating…' : 'Create Target'}
            </button>
            {createMutation.isError && <p className="text-[10px] text-red-600 col-span-2">{(createMutation.error as Error).message}</p>}
          </div>
        )}

        {isLoading && <p className="text-[11px] text-slate-400 py-6 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 py-6 text-center">{(error as Error).message}</p>}
        <div className="grid grid-cols-2 gap-3">
          {targets?.map(t => <TargetCard key={t.id} target={t} />)}
        </div>
        {targets?.length === 0 && <p className="text-[11px] text-slate-400 py-10 text-center">No publish targets configured yet.</p>}
      </div>
    </div>
  )
}
