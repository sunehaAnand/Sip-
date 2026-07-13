'use client'

import { useState } from 'react'
import { AlertTriangle, X } from 'lucide-react'

export default function SLABanner() {
  const [dismissed, setDismissed] = useState(false)
  if (dismissed) return null

  return (
    <div className="flex items-center gap-3 bg-red-50 border border-red-200 rounded-lg px-3.5 py-2 animate-fade-in-up shadow-sm">
      <AlertTriangle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
      <p className="flex-1 text-slate-900 text-[11px]">
        <span className="font-semibold text-amber-600 mr-1">SLA ESCALATION:</span>
        <span className="text-amber-700 font-medium cursor-pointer hover:underline">EP05_BroadcastApproval</span>
        {' '}is 18hrs overdue — assigned to{' '}
        <span className="text-amber-700 font-medium cursor-pointer hover:underline">J. Harrington</span>
        . Escalation sent to Director.
      </p>
      <button
        onClick={() => setDismissed(true)}
        className="shrink-0 text-[10px] text-slate-900 border border-slate-200 bg-white rounded px-2.5 py-1 hover:bg-slate-50 hover:border-slate-300 transition-colors flex items-center gap-1"
      >
        <X className="w-2.5 h-2.5" />
        Dismiss
      </button>
    </div>
  )
}
