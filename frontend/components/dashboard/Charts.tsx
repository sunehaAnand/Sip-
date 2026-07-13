'use client'

import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from 'recharts'
import { useShowBriefs, type ApiShowBriefStatus } from '@/lib/api/showBriefs'

const TOOLTIP_STYLE = {
  contentStyle: {
    backgroundColor: '#ffffff',
    border: '1px solid #e2e8f0',
    borderRadius: '8px',
    color: '#0f172a',
    fontSize: '11px',
    boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
  },
}

const STATUS_COLOR: Record<ApiShowBriefStatus, string> = {
  draft: '#0f172a',
  pending_approval: '#f59e0b',
  approved: '#22c55e',
  rejected: '#ef4444',
}
const STATUS_LABEL: Record<ApiShowBriefStatus, string> = {
  draft: 'Draft',
  pending_approval: 'Pending Approval',
  approved: 'Approved',
  rejected: 'Rejected',
}

/** Monday of the ISO week containing `d`, at midnight. */
function weekStart(d: Date): Date {
  const day = d.getDay() // 0=Sun..6=Sat
  const diff = (day === 0 ? -6 : 1) - day
  const monday = new Date(d)
  monday.setDate(d.getDate() + diff)
  monday.setHours(0, 0, 0, 0)
  return monday
}

/** Real weekly count of Show Briefs created, over the last 8 weeks that have data. */
export function ProductionOutputChart() {
  const { data: briefs, isLoading, error } = useShowBriefs({ limit: 500 })

  const weekly = (() => {
    if (!briefs || briefs.length === 0) return []
    const buckets = new Map<number, number>()
    for (const b of briefs) {
      const ws = weekStart(new Date(b.created_at)).getTime()
      buckets.set(ws, (buckets.get(ws) ?? 0) + 1)
    }
    return Array.from(buckets.entries())
      .sort((a, b) => a[0] - b[0])
      .slice(-8)
      .map(([ts, count]) => ({
        week: new Date(ts).toLocaleDateString('en-IN', { month: 'short', day: '2-digit' }),
        briefs: count,
      }))
  })()

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-3 animate-fade-in-up shadow-sm" style={{ animationDelay: '100ms' }}>
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold text-slate-900">Show Briefs Created Per Week</span>
        <span className="text-[9px] text-slate-400">real data — GET /show-briefs</span>
      </div>

      <div className="h-44">
        {isLoading && <p className="text-[11px] text-slate-400 pt-16 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 pt-16 text-center">{(error as Error).message}</p>}
        {!isLoading && !error && weekly.length === 0 && (
          <p className="text-[11px] text-slate-400 pt-16 text-center">No show briefs yet.</p>
        )}
        {!isLoading && !error && weekly.length > 0 && (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={weekly} margin={{ top: 4, right: 4, left: -24, bottom: 0 }}>
              <defs>
                <linearGradient id="prodGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#d97706" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#d97706" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="week" tick={{ fill: '#0f172a', fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#0f172a', fontSize: 10 }} axisLine={false} tickLine={false} allowDecimals={false} />
              <Tooltip {...TOOLTIP_STYLE} />
              <Area type="monotone" dataKey="briefs" stroke="#d97706" strokeWidth={2}
                fill="url(#prodGrad)" dot={{ fill: '#d97706', r: 3, strokeWidth: 0 }} activeDot={{ r: 5, fill: '#b45309' }} />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}

/** Real distribution of Show Briefs by status. */
export function StageDistributionChart() {
  const { data: briefs, isLoading, error } = useShowBriefs({ limit: 500 })

  const distribution = (() => {
    if (!briefs) return []
    const counts: Record<ApiShowBriefStatus, number> = { draft: 0, pending_approval: 0, approved: 0, rejected: 0 }
    for (const b of briefs) counts[b.status] += 1
    return (Object.keys(counts) as ApiShowBriefStatus[])
      .filter(s => counts[s] > 0)
      .map(s => ({ name: STATUS_LABEL[s], value: counts[s], color: STATUS_COLOR[s] }))
  })()

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-3 animate-fade-in-up shadow-sm" style={{ animationDelay: '150ms' }}>
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold text-slate-900">Show Brief Status Distribution</span>
        <span className="text-[9px] text-slate-400">real data</span>
      </div>

      <div className="h-44">
        {isLoading && <p className="text-[11px] text-slate-400 pt-16 text-center">Loading…</p>}
        {error && <p className="text-[11px] text-red-600 pt-16 text-center">{(error as Error).message}</p>}
        {!isLoading && !error && distribution.length === 0 && (
          <p className="text-[11px] text-slate-400 pt-16 text-center">No show briefs yet.</p>
        )}
        {!isLoading && !error && distribution.length > 0 && (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={distribution} cx="40%" cy="50%" innerRadius={46} outerRadius={68} paddingAngle={2} dataKey="value">
                {distribution.map((entry, i) => <Cell key={i} fill={entry.color} />)}
              </Pie>
              <Legend layout="vertical" align="right" verticalAlign="middle"
                formatter={(value) => <span style={{ color: '#0f172a', fontSize: '10px' }}>{value}</span>}
                iconSize={8} iconType="circle" />
              <Tooltip {...TOOLTIP_STYLE} formatter={(value, name) => [`${value} briefs`, name]} />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}
