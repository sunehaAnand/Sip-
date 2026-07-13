'use client'

import { useMemo, useState } from 'react'
import { Trash2 } from 'lucide-react'
import { formatFullDate } from '@/lib/dataBank'
import {
  useEquipmentCatalog, useEquipmentBookingsForBrief, useCreateEquipmentBooking, useDeleteEquipmentBooking,
} from '@/lib/api/equipment'

/** Shared between Pre-Production and Production Day — both need to see and
 * manage equipment bookings for a show brief, backed by the same
 * GET /show-briefs/{id}/equipment-bookings aggregate endpoint. */
export default function EquipmentBookingsPanel({ briefId }: { briefId: string }) {
  const { data: catalog } = useEquipmentCatalog()
  const { data: bookings, isLoading, error } = useEquipmentBookingsForBrief(briefId)
  const createMutation = useCreateEquipmentBooking()
  const deleteMutation = useDeleteEquipmentBooking()
  const [selectedItem, setSelectedItem] = useState('')
  const [callTime, setCallTime] = useState('')
  const [wrapTime, setWrapTime] = useState('')

  const itemById = useMemo(() => new Map((catalog ?? []).map(i => [i.id, i])), [catalog])

  const handleBook = () => {
    if (!selectedItem || !callTime || !wrapTime) return
    createMutation.mutate({ equipmentItemId: selectedItem, show_brief_id: briefId, call_time: new Date(callTime).toISOString(), wrap_time: new Date(wrapTime).toISOString() })
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="border border-slate-200 rounded-lg p-3 flex items-center gap-2 flex-wrap">
        <select value={selectedItem} onChange={e => setSelectedItem(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px] bg-white">
          <option value="">Select equipment…</option>
          {catalog?.map(i => <option key={i.id} value={i.id}>{i.name} ({i.equipment_type}) · {i.status}</option>)}
        </select>
        <input type="datetime-local" value={callTime} onChange={e => setCallTime(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <input type="datetime-local" value={wrapTime} onChange={e => setWrapTime(e.target.value)} className="h-8 border border-slate-200 rounded px-2 text-[11px]" />
        <button onClick={handleBook} disabled={createMutation.isPending} className="text-[10px] font-semibold text-white bg-slate-900 rounded px-3 py-1.5 disabled:opacity-40">
          {createMutation.isPending ? 'Booking…' : 'Book'}
        </button>
      </div>
      {createMutation.isError && <p className="text-[10px] text-red-600">{(createMutation.error as Error).message}</p>}

      {isLoading && <p className="text-[11px] text-slate-400">Loading…</p>}
      {error && <p className="text-[11px] text-red-600">{(error as Error).message}</p>}
      <div className="flex flex-col gap-1.5">
        {bookings?.map(b => (
          <div key={b.id} className="flex items-center justify-between bg-white border border-slate-200 rounded-lg px-3 py-2">
            <div>
              <p className="text-[11px] font-semibold text-slate-800">{itemById.get(b.equipment_item_id)?.name ?? b.equipment_item_id.slice(0, 8)}</p>
              <p className="text-[9px] text-slate-400">{formatFullDate(new Date(b.call_time).getTime())} → {formatFullDate(new Date(b.wrap_time).getTime())} · booked by {b.booked_by}</p>
            </div>
            <button onClick={() => deleteMutation.mutate({ equipmentItemId: b.equipment_item_id, bookingId: b.id, briefId })} className="text-slate-300 hover:text-red-500">
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
        {bookings?.length === 0 && <p className="text-[11px] text-slate-400 py-4 text-center">No equipment booked for this brief yet.</p>}
      </div>
    </div>
  )
}
