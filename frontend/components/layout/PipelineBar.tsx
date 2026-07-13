'use client'

import { useRouter } from 'next/navigation'
import { Plus } from 'lucide-react'

const PIPELINE_SHOWS = [
  { id: 'S2-EP04', stage: 'PRE-PROD',  dotCls: 'bg-orange-500', labelCls: 'text-orange-600' },
  { id: 'S2-EP01', stage: 'BROADCAST', dotCls: 'bg-sky-500',    labelCls: 'text-sky-600'    },
  { id: 'S2-EP02', stage: 'POST-PROD', dotCls: 'bg-indigo-500', labelCls: 'text-indigo-600' },
  { id: 'S2-EP03', stage: 'POST-PROD', dotCls: 'bg-indigo-500', labelCls: 'text-indigo-600' },
  { id: 'S2-EP05', stage: 'REVIEW',    dotCls: 'bg-amber-500',  labelCls: 'text-amber-600'  },
  { id: 'S2-EP06', stage: 'DRAFT',     dotCls: 'bg-slate-400',  labelCls: 'text-slate-500'  },
]

/** "New Show" hands off to the real Show Brief creation form (Content ->
 * Show Briefs) instead of a lightweight local modal — ShowBrief requires a
 * real content_item_id and format_id (picked from live backend data), which
 * a standalone dashboard form has no way to offer without duplicating that
 * whole picker UI. See app/content/briefs/page.tsx's `?new=1` handling. */
export default function PipelineBar() {
  const router = useRouter()

  return (
    <div style={{ backgroundColor: '#723d46' }} className="h-8 flex items-center px-4 gap-3 shrink-0">
      <span className="text-[9px] font-semibold text-white/50 tracking-widest shrink-0">PIPELINE:</span>
      <div className="flex items-center gap-1.5 flex-1 overflow-x-auto">
        {PIPELINE_SHOWS.map((show) => (
          <button
            key={show.id}
            className="flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium shrink-0 bg-white/10 border border-white/15 hover:bg-white/20 hover:border-white/25 transition-colors cursor-pointer"
          >
            <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${show.dotCls}`} />
            <span className="text-white">{show.id}</span>
            <span className={`font-semibold ${show.labelCls}`}>{show.stage}</span>
          </button>
        ))}
      </div>
      <button
        onClick={() => router.push('/content/briefs?new=1')}
        style={{ color: '#723d46' }}
        className="flex items-center gap-1 bg-white text-[10px] font-semibold px-2.5 py-1 rounded hover:bg-white/90 transition-colors shrink-0"
      >
        <Plus className="w-2.5 h-2.5" />
        New Show
      </button>
    </div>
  )
}
