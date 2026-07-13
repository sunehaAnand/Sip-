'use client'

import Link from 'next/link'
import {
  LineChart, Line, ResponsiveContainer, YAxis,
} from 'recharts'
import {
  X, Youtube, Instagram, Facebook, Twitter, Linkedin, Music,
  TrendingUp, TrendingDown, Sparkles, Repeat, FileEdit, FileDown, Star,
} from 'lucide-react'
import {
  PLATFORM_METRIC_LABELS, formatCompact, vsShowAveragePct, sparkline,
  type Episode, type PlatformName,
} from '@/lib/showPerformance'

const PLATFORM_ICON: Record<PlatformName, React.ReactNode> = {
  YouTube: <Youtube className="w-3.5 h-3.5 text-red-600" />,
  Instagram: <Instagram className="w-3.5 h-3.5 text-pink-600" />,
  Facebook: <Facebook className="w-3.5 h-3.5 text-blue-600" />,
  X: <Twitter className="w-3.5 h-3.5 text-slate-800" />,
  LinkedIn: <Linkedin className="w-3.5 h-3.5 text-blue-700" />,
  Spotify: <Music className="w-3.5 h-3.5 text-green-600" />,
}

interface Props {
  episode: Episode
  onClose: () => void
  onAction: (message: string) => void
}

export default function EpisodeDetailModal({ episode, onClose, onAction }: Props) {
  const vsAvg = vsShowAveragePct(episode)
  const spark = sparkline(episode).map((v, i) => ({ day: i + 1, reach: v }))

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'rgba(15,23,42,0.55)' }}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="bg-white rounded-2xl shadow-2xl w-[680px] flex flex-col overflow-hidden" style={{ maxHeight: '92vh' }}>

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 shrink-0">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[9px] font-mono text-slate-400">{episode.ep}</span>
              <span className="text-[8px] font-semibold border border-slate-200 text-slate-600 rounded px-1.5 py-0.5">{episode.format}</span>
            </div>
            <h2 className="text-[15px] font-bold text-slate-900 mt-0.5">{episode.title}</h2>
            <p className="text-[10px] text-slate-400 mt-0.5">Published {episode.publishedAt} · Guest rating {episode.guestRating.toFixed(1)} <Star className="w-2.5 h-2.5 inline text-amber-400 fill-amber-400 -mt-0.5" /></p>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors shrink-0">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-6 py-5 flex flex-col gap-4">

          {/* Reach + vs average + sparkline */}
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-slate-50 border border-slate-200 rounded-xl px-4 py-3">
              <p className="text-[9px] text-slate-400">Total Reach</p>
              <p className="text-[20px] font-bold text-slate-900 leading-none mt-1">{formatCompact(episode.reach)}</p>
            </div>
            <div className={`border rounded-xl px-4 py-3 ${vsAvg >= 0 ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'}`}>
              <p className="text-[9px] text-slate-400">vs Show Average</p>
              <p className={`text-[20px] font-bold leading-none mt-1 flex items-center gap-1 ${vsAvg >= 0 ? 'text-green-700' : 'text-red-600'}`}>
                {vsAvg >= 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                {vsAvg >= 0 ? '+' : ''}{vsAvg}%
              </p>
            </div>
            <div className="bg-slate-50 border border-slate-200 rounded-xl px-4 py-3">
              <p className="text-[9px] text-slate-400 mb-1">7-Day Trajectory</p>
              <div className="h-8">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={spark}>
                    <YAxis hide domain={['dataMin', 'dataMax']} />
                    <Line type="monotone" dataKey="reach" stroke="#6366f1" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Platform breakdown */}
          <div>
            <p className="text-[9px] font-bold text-slate-400 tracking-wider mb-2">PLATFORM-BY-PLATFORM BREAKDOWN</p>
            <div className="border border-slate-200 rounded-xl overflow-hidden">
              {episode.platforms.map((p, i) => {
                const labels = PLATFORM_METRIC_LABELS[p.platform]
                return (
                  <div key={p.platform} className={`grid grid-cols-[110px_1fr_1fr_1fr] items-center px-4 py-2.5 ${i > 0 ? 'border-t border-slate-100' : ''}`}>
                    <span className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-700">
                      {PLATFORM_ICON[p.platform]} {p.platform}
                      {p.platform === episode.leadPlatform && <span className="text-[7px] font-bold text-slate-400 border border-slate-200 rounded px-1">LEAD</span>}
                    </span>
                    {labels.map((label, j) => (
                      <div key={label}>
                        <p className="text-[12px] font-bold text-slate-800">{p.values[j]}</p>
                        <p className="text-[8px] text-slate-400">{label}</p>
                      </div>
                    ))}
                  </div>
                )
              })}
            </div>
          </div>

          {/* AI insight */}
          <div className="bg-indigo-50 border border-indigo-200 rounded-xl px-4 py-3 flex items-start gap-2.5">
            <Sparkles className="w-4 h-4 text-indigo-600 mt-0.5 shrink-0" />
            <div>
              <p className="text-[10px] font-bold text-indigo-800">AI Episode Insight</p>
              <p className="text-[11px] text-indigo-900 mt-1 leading-relaxed">{episode.aiInsight}</p>
            </div>
          </div>
        </div>

        {/* Footer actions */}
        <div className="flex items-center gap-2 px-6 py-3.5 border-t border-slate-100 bg-slate-50 shrink-0">
          <button
            onClick={() => onAction(`Repackage queued for ${episode.ep} — clips routed to Publishing (M11) for platform-specific cutdowns.`)}
            className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 border border-slate-200 bg-white rounded-lg px-3 py-2 hover:bg-slate-100"
          >
            <Repeat className="w-3.5 h-3.5" /> Repackage
          </button>
          <Link
            href="/content/briefs"
            onClick={() => onAction(`Follow-up brief drafted from ${episode.ep} and sent to Show Brief Builder (M05).`)}
            className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-600 border border-slate-200 bg-white rounded-lg px-3 py-2 hover:bg-slate-100"
          >
            <FileEdit className="w-3.5 h-3.5" /> Create Follow-up Brief
          </Link>
          <button
            onClick={() => onAction(`Exporting ${episode.ep} performance report as PDF…`)}
            className="ml-auto flex items-center gap-1.5 text-[11px] font-bold text-white rounded-lg px-3 py-2 hover:opacity-90"
            style={{ backgroundColor: '#723d46' }}
          >
            <FileDown className="w-3.5 h-3.5" /> Export PDF
          </button>
        </div>
      </div>
    </div>
  )
}
