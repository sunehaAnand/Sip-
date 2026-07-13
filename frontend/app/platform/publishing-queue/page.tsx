'use client'

import PublishJobsBoard from '@/components/broadcast/PublishJobsBoard'

export default function PublishingQueuePage() {
  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-4">
      <div className="max-w-4xl mx-auto flex flex-col gap-4">
        <div className="bg-white border border-slate-200 rounded-xl px-5 py-3">
          <h1 className="text-[15px] font-bold text-slate-900">Publishing Queue</h1>
          <p className="text-[10px] text-slate-400 mt-0.5">M11 — publish jobs across approved show briefs, per platform target.</p>
        </div>
        <PublishJobsBoard />
      </div>
    </div>
  )
}
