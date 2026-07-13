import { TrendingUp, TrendingDown } from 'lucide-react'
import type { ReactNode } from 'react'

interface StatCardProps {
  title: string
  icon: ReactNode
  value: string
  unit?: string
  trend?: { value: string; direction: 'up' | 'down'; label: string }
  subStats?: string
  progress?: number
  progressLabel?: string
  delay?: number
}

export default function StatCard({
  title, icon, value, unit, trend, subStats, progress, progressLabel, delay = 0,
}: StatCardProps) {
  const progressColor =
    progress === undefined ? '' :
    progress >= 90 ? 'bg-red-500' :
    progress >= 75 ? 'bg-amber-500' : 'bg-green-500'

  return (
    <div
      className="bg-white border border-slate-200 rounded-xl p-3.5 flex flex-col gap-2 animate-fade-in-up shadow-sm"
      style={{ animationDelay: `${delay}ms` }}
    >
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-semibold text-slate-900 tracking-wider uppercase">{title}</span>
        <span className="text-slate-700">{icon}</span>
      </div>

      <div className="flex items-end gap-1.5">
        <span className="text-2xl font-bold text-slate-900 leading-none">{value}</span>
        {unit && <span className="text-[11px] text-slate-900 mb-0.5">{unit}</span>}
        {trend && (
          <span className={`flex items-center gap-0.5 text-[10px] font-semibold mb-0.5 ml-1 ${trend.direction === 'up' ? 'text-green-600' : 'text-red-500'}`}>
            {trend.direction === 'up' ? <TrendingUp className="w-2.5 h-2.5" /> : <TrendingDown className="w-2.5 h-2.5" />}
            {trend.value} {trend.label}
          </span>
        )}
      </div>

      {progress !== undefined && (
        <div className="flex flex-col gap-1">
          <div className="h-1 bg-slate-100 rounded-full overflow-hidden">
            <div className={`h-full rounded-full animate-fill-bar ${progressColor}`} style={{ width: `${progress}%` }} />
          </div>
          {progressLabel && <span className="text-[9px] text-slate-900">{progressLabel}</span>}
        </div>
      )}

      {subStats && <span className="text-[10px] text-slate-900">{subStats}</span>}
    </div>
  )
}
