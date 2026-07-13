'use client'

import { useShowBriefs, type ApiShowBriefStatus } from '@/lib/api/showBriefs'
import { formatTimestamp } from '@/lib/utils'

const STATUS_STYLES: Record<ApiShowBriefStatus, string> = {
  draft: 'bg-slate-100 text-slate-700 border border-slate-200',
  pending_approval: 'bg-amber-100 text-amber-700 border border-amber-200',
  approved: 'bg-green-100 text-green-700 border border-green-200',
  rejected: 'bg-red-100 text-red-700 border border-red-200',
}
const STATUS_LABEL: Record<ApiShowBriefStatus, string> = {
  draft: 'Draft',
  pending_approval: 'Pending Approval',
  approved: 'Approved',
  rejected: 'Rejected',
}

/** Real most-recently-created Show Briefs (GET /show-briefs, default sort = newest first). */
export default function RecentActivity() {
  const { data: briefs, isLoading, error } = useShowBriefs({ limit: 8 })

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm animate-fade-in-up" style={{ animationDelay: '200ms' }}>
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-100">
        <span className="text-[12px] font-semibold text-slate-900">Recent Show Briefs</span>
        <span className="text-[9px] text-slate-400">real data — GET /show-briefs</span>
      </div>

      {isLoading && <p className="text-[11px] text-slate-400 px-4 py-6 text-center">Loading…</p>}
      {error && <p className="text-[11px] text-red-600 px-4 py-6 text-center">{(error as Error).message}</p>}
      {!isLoading && !error && (!briefs || briefs.length === 0) && (
        <p className="text-[11px] text-slate-400 px-4 py-6 text-center">No show briefs created yet.</p>
      )}

      {!isLoading && !error && briefs && briefs.length > 0 && (
        <table className="w-full text-[11px]">
          <thead>
            <tr className="border-b border-slate-100">
              {['TITLE', 'TOPIC', 'EPISODE', 'STATUS', 'CREATED'].map((col) => (
                <th key={col} className="px-4 py-2 text-left text-[9px] font-semibold text-slate-900 tracking-wider">{col}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {briefs.map((b) => (
              <tr key={b.id} className="border-b border-slate-50 last:border-0 hover:bg-slate-50 transition-colors">
                <td className="px-4 py-2.5 font-medium text-slate-900 max-w-[220px] truncate">{b.title}</td>
                <td className="px-4 py-2.5 text-slate-900">{b.topic}</td>
                <td className="px-4 py-2.5 text-slate-900">Ep {b.episode_number}</td>
                <td className="px-4 py-2.5">
                  <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[9px] font-bold ${STATUS_STYLES[b.status]}`}>
                    {STATUS_LABEL[b.status]}
                  </span>
                </td>
                <td className="px-4 py-2.5 text-slate-900">{formatTimestamp(b.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
