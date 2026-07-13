'use client'

import { useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import {
  Youtube, Facebook, Twitter, Users, Timer, Radio, Wifi, Volume2, Cloud,
  Gauge, AlertTriangle, CheckCircle2, XCircle, MessageCircle, TrendingUp, ArrowUpRight,
} from 'lucide-react'
import {
  LIVE_STREAMS_SEED, ALERTS_SEED, PLATFORM_LABEL, formatElapsed, formatViewers,
  type LiveStream, type LiveAlert, type LivePlatform, type AlertSeverity,
} from '@/lib/liveMonitor'

const PLATFORM_ICON: Record<LivePlatform, React.ReactNode> = {
  YouTube: <Youtube className="w-3.5 h-3.5" />,
  Facebook: <Facebook className="w-3.5 h-3.5" />,
  X: <Twitter className="w-3.5 h-3.5" />,
}
const PLATFORM_COLOR: Record<LivePlatform, string> = {
  YouTube: 'text-red-600', Facebook: 'text-blue-600', X: 'text-slate-800',
}

function nowIST(): string {
  return new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: false }) + ' IST'
}

function allHealthy(h: LiveStream['health']): boolean {
  return h.signal && h.bitrateOk && h.audioOk && h.cdnOk
}

let alertSeq = 0
function nextAlertId(): string {
  alertSeq += 1
  return `al-live-${alertSeq}`
}

const HEALTH_FIELDS = ['signal', 'bitrateOk', 'audioOk', 'cdnOk'] as const
const GLITCH_LABEL: Record<typeof HEALTH_FIELDS[number], string> = {
  signal: 'stream dropped',
  bitrateOk: 'bitrate dipped below threshold',
  audioOk: 'audio levels irregular',
  cdnOk: 'CDN reported an error',
}
const RECOVER_LABEL: Record<typeof HEALTH_FIELDS[number], string> = {
  signal: 'stream recovered',
  bitrateOk: 'bitrate stabilised',
  audioOk: 'audio levels normal',
  cdnOk: 'CDN error resolved',
}

export default function LiveMonitorPage() {
  const [streams, setStreams] = useState<LiveStream[]>(LIVE_STREAMS_SEED)
  const [completed, setCompleted] = useState<LiveStream[]>([])
  const [alerts, setAlerts] = useState<LiveAlert[]>(ALERTS_SEED)
  const [panel, setPanel] = useState<Record<string, 'monitor' | 'alerts' | null>>({})
  const [healthCountdown, setHealthCountdown] = useState(30)
  const [viewerCountdown, setViewerCountdown] = useState(60)
  const tickRef = useRef(0)

  function pushAlert(severity: AlertSeverity, platform: LivePlatform, message: string, autoRecovered?: boolean) {
    setAlerts(cur => [{ id: nextAlertId(), severity, platform, message, at: nowIST(), autoRecovered }, ...cur].slice(0, 30))
  }

  useEffect(() => {
    const iv = setInterval(() => {
      tickRef.current += 1
      const t = tickRef.current

      setStreams(cur => cur.map(s => ({ ...s, elapsedSec: s.elapsedSec + 1 })))

      setHealthCountdown(c => (c <= 1 ? 30 : c - 1))
      if (t % 30 === 0) {
        setStreams(cur => cur.map(s => {
          if (Math.random() >= 0.15) return { ...s, health: { ...s.health, lastCheckedAt: 'just now' } }

          const field = HEALTH_FIELDS[Math.floor(Math.random() * HEALTH_FIELDS.length)]
          pushAlert(field === 'signal' ? 'critical' : 'warning', s.platform, `${PLATFORM_LABEL[s.platform]} — ${GLITCH_LABEL[field]}`)

          const streamId = s.id
          setTimeout(() => {
            setStreams(cur2 => cur2.map(s2 => s2.id === streamId
              ? { ...s2, health: { ...s2.health, [field]: true, lastCheckedAt: 'just now' } }
              : s2))
            pushAlert('warning', s.platform, `${PLATFORM_LABEL[s.platform]} — ${RECOVER_LABEL[field]}`, true)
          }, 3000 + Math.random() * 3000)

          return { ...s, health: { ...s.health, [field]: false, lastCheckedAt: 'just now' } }
        }))
      }

      setViewerCountdown(c => (c <= 1 ? 60 : c - 1))
      if (t % 60 === 0) {
        setStreams(cur => cur.map(s => {
          const nextCurrent = Math.max(0, Math.round(s.viewers.current * (1 + (Math.random() * 0.1 - 0.05))))
          const dropPct = (s.viewers.current - nextCurrent) / Math.max(1, s.viewers.current)
          if (dropPct > 0.3) {
            pushAlert('critical', s.platform, `${PLATFORM_LABEL[s.platform]} — viewers dropped ${Math.round(dropPct * 100)}% suddenly`)
          }
          return {
            ...s,
            viewers: {
              ...s.viewers,
              current: nextCurrent,
              peak: Math.max(s.viewers.peak, nextCurrent),
              chatPerMin: Math.max(0, Math.round(s.viewers.chatPerMin * (1 + (Math.random() * 0.2 - 0.1)))),
              lastPulledAt: 'just now',
            },
          }
        }))
      }
    }, 1000)
    return () => clearInterval(iv)
  }, [])

  function togglePanel(id: string, which: 'monitor' | 'alerts') {
    setPanel(cur => ({ ...cur, [id]: cur[id] === which ? null : which }))
  }

  function endStream(id: string) {
    setStreams(cur => {
      const target = cur.find(s => s.id === id)
      if (!target) return cur
      setCompleted(c => [{ ...target, status: 'COMPLETED' }, ...c])
      pushAlert('warning', target.platform, `${PLATFORM_LABEL[target.platform]} — stream ended, M13 analytics ingestion started`, true)
      return cur.filter(s => s.id !== id)
    })
    setPanel(cur => ({ ...cur, [id]: null }))
  }

  const totalViewers = streams.reduce((sum, s) => sum + s.viewers.current, 0)
  const issueCount = streams.filter(s => !allHealthy(s.health)).length

  return (
    <div className="flex flex-col overflow-hidden bg-slate-100" style={{ height: 'calc(100vh - 120px)' }}>

      {/* Fixed header */}
      <div className="shrink-0 p-4 pb-0 flex flex-col gap-4">
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-2">
            <span className="live-dot w-2.5 h-2.5 rounded-full bg-red-500 inline-block" />
            <span className="text-[13px] font-bold text-slate-800">
              LIVE NOW — {streams.length} stream{streams.length === 1 ? '' : 's'} active
            </span>
          </div>
          <span className="text-[9px] text-slate-400 bg-white border border-slate-200 rounded px-2 py-1">
            Health check in {healthCountdown}s · Viewer pull in {viewerCountdown}s
          </span>
        </div>

        {/* Stats strip */}
        <div className="grid grid-cols-4 gap-3">
          {[
            { icon: <Radio className="w-4 h-4 text-red-500" />, value: String(streams.length), label: 'Live Streams' },
            { icon: <Users className="w-4 h-4 text-indigo-500" />, value: formatViewers(totalViewers), label: 'Concurrent Viewers' },
            { icon: <AlertTriangle className="w-4 h-4 text-amber-500" />, value: String(issueCount), label: 'Streams With Issues' },
            { icon: <CheckCircle2 className="w-4 h-4 text-green-500" />, value: String(completed.length), label: 'Completed Today' },
          ].map((s, i) => (
            <div key={i} className="bg-white border border-slate-200 rounded-xl px-4 py-3 flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-slate-100 flex items-center justify-center shrink-0">{s.icon}</div>
              <div>
                <span className="text-[20px] font-bold text-slate-900 leading-none">{s.value}</span>
                <p className="text-[9px] text-slate-400 mt-0.5">{s.label}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Scrollable body */}
      <div className="flex-1 min-h-0 overflow-y-auto p-4 flex flex-col gap-4">

        {/* Live stream cards */}
        {streams.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl py-10 text-center text-[11px] text-slate-400">
            No streams are currently live.
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-4">
            {streams.map(s => {
              const healthy = allHealthy(s.health)
              const active = panel[s.id]
              return (
                <div key={s.id} className={`bg-white border rounded-xl overflow-hidden ${healthy ? 'border-slate-200' : 'border-red-300 shadow-md shadow-red-100'}`}>

                  <div className="px-4 pt-3 flex items-start justify-between">
                    <div>
                      <span className={`flex items-center gap-1.5 text-[11px] font-bold ${PLATFORM_COLOR[s.platform]}`}>
                        {PLATFORM_ICON[s.platform]} {PLATFORM_LABEL[s.platform]}
                      </span>
                      <p className="text-[13px] font-semibold text-slate-800 mt-1">{s.episodeTitle}</p>
                    </div>
                    <span className="flex items-center gap-1 text-[9px] font-bold bg-red-500 text-white rounded px-1.5 py-0.5 shrink-0">
                      <span className="live-dot w-1.5 h-1.5 rounded-full bg-white inline-block" /> LIVE
                    </span>
                  </div>

                  <div className="px-4 pt-2 flex items-center gap-4 text-[11px] text-slate-600">
                    <span className="flex items-center gap-1"><Users className="w-3 h-3" /> {formatViewers(s.viewers.current)} viewers</span>
                    <span className="flex items-center gap-1"><Timer className="w-3 h-3" /> {formatElapsed(s.elapsedSec)} elapsed</span>
                  </div>

                  <div className="px-4 pt-2 flex items-center gap-4 text-[11px] text-slate-600">
                    <span className="flex items-center gap-1.5">
                      Stream health: {healthy ? <CheckCircle2 className="w-3.5 h-3.5 text-green-500" /> : <XCircle className="w-3.5 h-3.5 text-red-500" />}
                    </span>
                    <span className="flex items-center gap-1.5">
                      <Gauge className="w-3 h-3" /> Bitrate: {s.bitrateMbps.toFixed(1)} Mbps
                    </span>
                  </div>

                  <div className="px-4 py-3 flex items-center gap-2">
                    <button
                      onClick={() => togglePanel(s.id, 'monitor')}
                      className={`text-[10px] font-semibold rounded px-2.5 py-1.5 border transition-colors ${active === 'monitor' ? 'bg-slate-900 text-white border-slate-900' : 'text-slate-600 border-slate-200 hover:bg-slate-50'}`}
                    >
                      Monitor
                    </button>
                    <button
                      onClick={() => togglePanel(s.id, 'alerts')}
                      className={`text-[10px] font-semibold rounded px-2.5 py-1.5 border transition-colors ${active === 'alerts' ? 'bg-slate-900 text-white border-slate-900' : 'text-slate-600 border-slate-200 hover:bg-slate-50'}`}
                    >
                      Alert
                    </button>
                  </div>

                  {active === 'monitor' && (
                    <div className="border-t border-slate-100 px-4 py-3 bg-slate-50 flex flex-col gap-3">
                      <div>
                        <p className="text-[9px] font-bold text-slate-400 tracking-wider mb-1.5">STREAM HEALTH CHECK · updated {s.health.lastCheckedAt}</p>
                        <div className="grid grid-cols-2 gap-1.5">
                          {[
                            { label: 'Signal receiving', ok: s.health.signal, icon: <Wifi className="w-3 h-3" /> },
                            { label: 'Bitrate in range', ok: s.health.bitrateOk, icon: <Gauge className="w-3 h-3" /> },
                            { label: 'Audio levels normal', ok: s.health.audioOk, icon: <Volume2 className="w-3 h-3" /> },
                            { label: 'CDN status OK', ok: s.health.cdnOk, icon: <Cloud className="w-3 h-3" /> },
                          ].map(h => (
                            <span key={h.label} className={`flex items-center gap-1.5 text-[10px] rounded px-2 py-1 ${h.ok ? 'text-green-700 bg-green-50' : 'text-red-700 bg-red-50'}`}>
                              {h.icon} {h.label} {h.ok ? '✅' : '❌'}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div>
                        <p className="text-[9px] font-bold text-slate-400 tracking-wider mb-1.5">VIEWER METRICS · updated {s.viewers.lastPulledAt}</p>
                        <div className="grid grid-cols-2 gap-1.5 text-[10px] text-slate-700">
                          <span>Current: <b>{formatViewers(s.viewers.current)}</b></span>
                          <span>Peak: <b>{formatViewers(s.viewers.peak)}</b></span>
                          <span className="flex items-center gap-1"><MessageCircle className="w-3 h-3" /> Chat: {s.viewers.chatPerMin}/min</span>
                          {s.viewers.retentionPct != null && (
                            <span className="flex items-center gap-1"><TrendingUp className="w-3 h-3" /> Retention: {s.viewers.retentionPct}%</span>
                          )}
                        </div>
                      </div>
                      <button
                        onClick={() => endStream(s.id)}
                        className="self-start text-[10px] font-bold text-white bg-slate-800 rounded px-3 py-1.5 hover:bg-slate-700"
                      >
                        End Stream → mark COMPLETED
                      </button>
                    </div>
                  )}

                  {active === 'alerts' && (
                    <div className="border-t border-slate-100 px-4 py-3 bg-slate-50 flex flex-col gap-1.5">
                      <p className="text-[9px] font-bold text-slate-400 tracking-wider mb-1">ALERT RULES</p>
                      {[
                        { label: 'Stream drops → F2 WhatsApp alert', ok: s.health.signal },
                        { label: 'Viewers drop >30% suddenly → alert', ok: true },
                        { label: 'Platform reports error → alert', ok: s.health.cdnOk },
                      ].map(r => (
                        <span key={r.label} className={`text-[10px] flex items-center gap-1.5 ${r.ok ? 'text-slate-600' : 'text-red-600 font-semibold'}`}>
                          {r.ok ? <CheckCircle2 className="w-3 h-3 text-green-500" /> : <AlertTriangle className="w-3 h-3 text-red-500" />}
                          {r.label} — {r.ok ? 'OK' : 'TRIGGERED'}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}

        {/* Recent alerts */}
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shrink-0">
          <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
            <span className="text-[11px] font-bold text-slate-800">Recent Alerts</span>
            <span className="text-[9px] text-slate-400">{alerts.length} total</span>
          </div>
          <div className="divide-y divide-slate-50 max-h-56 overflow-y-auto">
            {alerts.length === 0 ? (
              <p className="px-4 py-4 text-[10px] text-slate-400">No alerts yet.</p>
            ) : alerts.map(a => (
              <div key={a.id} className="flex items-start gap-2.5 px-4 py-2">
                <span className="text-[11px] mt-0.5">{a.severity === 'critical' ? '🔴' : '🟡'}</span>
                <p className="text-[10px] text-slate-700 flex-1 min-w-0">{a.at} — {a.message}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Completed streams → M13 handoff */}
        {completed.length > 0 && (
          <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shrink-0">
            <div className="px-4 py-3 border-b border-slate-200">
              <span className="text-[11px] font-bold text-slate-800">Recently Completed</span>
            </div>
            <div className="divide-y divide-slate-50">
              {completed.map(c => (
                <div key={c.id} className="flex items-center justify-between px-4 py-2.5">
                  <div>
                    <span className={`flex items-center gap-1.5 text-[10px] font-semibold ${PLATFORM_COLOR[c.platform]}`}>
                      {PLATFORM_ICON[c.platform]} {PLATFORM_LABEL[c.platform]} · {c.episodeTitle}
                    </span>
                    <p className="text-[9px] text-slate-400 mt-0.5">Ended after {formatElapsed(c.elapsedSec)} · {formatViewers(c.viewers.peak)} peak viewers</p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-[9px] font-bold bg-green-100 text-green-700 border border-green-200 rounded px-2 py-0.5">COMPLETED</span>
                    <Link href="/analytics/show-performance" className="flex items-center gap-1 text-[9px] font-semibold text-indigo-600 hover:underline">
                      M13 Analytics <ArrowUpRight className="w-3 h-3" />
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
