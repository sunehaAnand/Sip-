'use client'

import { Bell, ChevronRight, Sparkles } from 'lucide-react'

const LIVE_ACTIVITIES = [
  { label: 'P04_CUT_v3.prproj', action: 'TBR',     color: 'text-amber-600' },
  { label: 'UPLOAD:',           action: 'Complete', color: 'text-green-600' },
  { label: 'ENCODE:',           action: 'Queued',   color: 'text-blue-500'  },
]

interface StatusBarProps {
  breadcrumb?: string[]
}

export default function StatusBar({ breadcrumb = ['Dashboard'] }: StatusBarProps) {
  return (
    <div className="h-7 bg-slate-50 border-b border-slate-200 flex items-center px-4 gap-4 shrink-0 text-[10px]">
      <div className="flex items-center gap-1 text-slate-400 shrink-0">
        <span className="hover:text-slate-600 cursor-pointer transition-colors">MediaMind</span>
        {breadcrumb.map((crumb, i) => (
          <span key={i} className="flex items-center gap-1">
            <ChevronRight className="w-2.5 h-2.5" />
            <span className={i === breadcrumb.length - 1 ? 'text-slate-700 font-medium' : 'text-slate-500 hover:text-slate-600 cursor-pointer'}>
              {crumb}
            </span>
          </span>
        ))}
      </div>

      <div className="w-px h-3.5 bg-slate-200 shrink-0" />

      <div className="flex items-center gap-4 overflow-hidden flex-1">
        {LIVE_ACTIVITIES.map((act, i) => (
          <div key={i} className="flex items-center gap-1 shrink-0">
            <span className="live-dot w-1 h-1 rounded-full bg-green-500 inline-block" />
            <span className="text-slate-400">{act.label}</span>
            <span className={act.color + ' font-medium'}>{act.action}</span>
          </div>
        ))}
      </div>

      <div className="flex items-center gap-3 shrink-0">
        <button className="flex items-center gap-1 text-amber-600 hover:text-amber-700 transition-colors">
          <Sparkles className="w-2.5 h-2.5" /><span>AI Ask</span>
        </button>
        <button className="relative text-slate-400 hover:text-slate-600 transition-colors">
          <Bell className="w-3 h-3" />
          <span className="absolute -top-1 -right-1.5 bg-red-500 text-white text-[7px] font-bold rounded-full w-3 h-3 flex items-center justify-center">5</span>
        </button>
        <div className="flex items-center gap-1 text-slate-400">
          <span className="w-1 h-1 rounded-full bg-green-500 inline-block" />
          <span>Sprint 1</span>
        </div>
      </div>
    </div>
  )
}
