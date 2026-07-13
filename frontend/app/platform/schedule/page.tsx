'use client'

import PublishJobsBoard from '@/components/broadcast/PublishJobsBoard'

/* The old mock had a separate "Optimal Posting Times" AI panel per
   platform — dropped, there's no backend model or endpoint for posting-time
   recommendations. This is otherwise the same PublishJob data as the
   Publishing Queue (the backend has one job resource, not a separate
   "schedule" entity), so it shares PublishJobsBoard. */
export default function PlatformSchedulePage() {
  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-4">
      <div className="max-w-4xl mx-auto flex flex-col gap-4">
        <div className="bg-white border border-slate-200 rounded-xl px-5 py-3">
          <h1 className="text-[15px] font-bold text-slate-900">Publish Schedule</h1>
          <p className="text-[10px] text-slate-400 mt-0.5">M11 — scheduled and past publish jobs across approved show briefs.</p>
        </div>
        <PublishJobsBoard />
      </div>
    </div>
  )
}
