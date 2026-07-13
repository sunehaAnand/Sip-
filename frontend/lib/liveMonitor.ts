/* M11 Publishing → Broadcast > Live Monitor.
   Tracks episodes currently streaming LIVE across platforms — stream health
   checks (every 30s), viewer metrics (every 60s), and the alert rules that
   fire on stream drop / viewer collapse / platform error. When a stream ends,
   status moves to COMPLETED and hands off to M13 Performance Analytics. */

export type LivePlatform = 'YouTube' | 'Facebook' | 'X'

export const PLATFORM_LABEL: Record<LivePlatform, string> = {
  YouTube: 'YouTube LIVE',
  Facebook: 'Facebook LIVE',
  X: 'X LIVE',
}

/** Acceptable bitrate range per platform — health check #2. */
export const BITRATE_RANGE: Record<LivePlatform, [number, number]> = {
  YouTube: [3.5, 10],
  Facebook: [2.5, 8],
  X: [2.0, 6],
}

export interface StreamHealth {
  signal: boolean
  bitrateOk: boolean
  audioOk: boolean
  cdnOk: boolean
  lastCheckedAt: string
}

export interface ViewerMetrics {
  current: number
  peak: number
  chatPerMin: number
  /** YouTube-specific per the flow spec. */
  retentionPct?: number
  lastPulledAt: string
}

export type StreamStatus = 'LIVE' | 'COMPLETED'

export interface LiveStream {
  id: string
  platform: LivePlatform
  episodeId: string
  episodeTitle: string
  elapsedSec: number
  bitrateMbps: number
  health: StreamHealth
  viewers: ViewerMetrics
  status: StreamStatus
}

export type AlertSeverity = 'critical' | 'warning'

export interface LiveAlert {
  id: string
  severity: AlertSeverity
  platform: LivePlatform
  message: string
  at: string
  autoRecovered?: boolean
}

export const LIVE_STREAMS_SEED: LiveStream[] = [
  {
    id: 'ls-yt-042', platform: 'YouTube', episodeId: 'EP.042', episodeTitle: 'Urban Pulse EP04',
    elapsedSec: 44 * 60, bitrateMbps: 4.2,
    health: { signal: true, bitrateOk: true, audioOk: true, cdnOk: true, lastCheckedAt: 'just now' },
    viewers: { current: 1_200_000, peak: 1_240_000, chatPerMin: 860, retentionPct: 78, lastPulledAt: 'just now' },
    status: 'LIVE',
  },
  {
    id: 'ls-fb-042', platform: 'Facebook', episodeId: 'EP.042', episodeTitle: 'Urban Pulse EP04',
    elapsedSec: 44 * 60, bitrateMbps: 3.8,
    health: { signal: true, bitrateOk: true, audioOk: true, cdnOk: true, lastCheckedAt: 'just now' },
    viewers: { current: 340_000, peak: 344_000, chatPerMin: 210, lastPulledAt: 'just now' },
    status: 'LIVE',
  },
]

export const ALERTS_SEED: LiveAlert[] = [
  { id: 'al-1', severity: 'critical', platform: 'YouTube', message: 'YouTube stream dropped for 8 seconds, auto-recovered', at: '09:12 IST', autoRecovered: true },
  { id: 'al-2', severity: 'warning', platform: 'Facebook', message: 'Facebook bitrate dipped below threshold, stabilised', at: '08:44 IST', autoRecovered: true },
]

export function formatElapsed(sec: number): string {
  const h = Math.floor(sec / 3600)
  const m = Math.floor((sec % 3600) / 60)
  if (h > 0) return `${h}h ${String(m).padStart(2, '0')}m`
  return `${m} min`
}

export function formatViewers(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `${Math.round(n / 1000)}K`
  return String(n)
}
