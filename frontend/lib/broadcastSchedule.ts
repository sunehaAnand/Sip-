/* M11 Publishing — Broadcast > Schedule.
   Single source of truth for the multi-platform publish schedule: the 11
   distribution platforms, cleared episodes waiting to be scheduled, the
   day's schedule table, AI-optimize suggestions, and the F5 audit trail. */

export type Platform =
  | 'YouTube' | 'YouTube Shorts' | 'X (Twitter)' | 'Facebook' | 'Instagram'
  | 'Instagram Reels' | 'LinkedIn' | 'Spotify' | 'WhatsApp Channel'
  | 'Telegram Channel' | 'Website'

export const PLATFORMS: Platform[] = [
  'YouTube', 'YouTube Shorts', 'X (Twitter)', 'Facebook', 'Instagram',
  'Instagram Reels', 'LinkedIn', 'Spotify', 'WhatsApp Channel',
  'Telegram Channel', 'Website',
]

/** Character limits shown per platform in Step 3 — Per-Platform Content. */
export const PLATFORM_LIMITS: Record<Platform, { title: number; caption: number }> = {
  'YouTube':          { title: 100, caption: 5000 },
  'YouTube Shorts':   { title: 100, caption: 5000 },
  'X (Twitter)':      { title: 280, caption: 280  },
  'Facebook':         { title: 255, caption: 500  },
  'Instagram':        { title: 125, caption: 2200 },
  'Instagram Reels':  { title: 125, caption: 2200 },
  'LinkedIn':         { title: 150, caption: 3000 },
  'Spotify':          { title: 100, caption: 1000 },
  'WhatsApp Channel': { title: 100, caption: 1024 },
  'Telegram Channel': { title: 100, caption: 4096 },
  'Website':          { title: 120, caption: 500  },
}

export const VISIBILITY_OPTIONS = ['Public', 'Unlisted', 'Members only'] as const
export type Visibility = typeof VISIBILITY_OPTIONS[number]

/* ── Cleared episodes — ready for publishing (arrive from Approval Board) ── */
export interface ClearedEpisode {
  id: string
  title: string
  type: string
  duration: string
  clearedAt: string
  /** true = this is the one the "cleared for publishing" notification points at (Way 1) */
  notified?: boolean
}

export const CLEARED_EPISODES: ClearedEpisode[] = [
  { id: 'EP.042',  title: 'Urban Pulse EP04',    type: 'Doc',       duration: '45 min', clearedAt: 'Jul 5, 8:02 AM',  notified: true },
  { id: 'EP.012',  title: 'Body Lab EP12',        type: 'Game Show', duration: '28 min', clearedAt: 'Jul 4, 5:40 PM' },
  { id: 'EP.008',  title: 'Evidence Table EP08',  type: 'Panel',     duration: '55 min', clearedAt: 'Jul 4, 3:10 PM' },
  { id: 'EP.SS01', title: 'Shamirpet Stories',    type: 'Doc',       duration: '38 min', clearedAt: 'Jul 3, 11:00 AM' },
]

/* ── AI Optimize suggestions (Step 4) ────────────────────────────────── */
export const AI_SUGGESTIONS: Record<Platform, { bestTime: string; hashtags: string[]; priorityRank: number }> = {
  'YouTube':          { bestTime: '18:00', hashtags: ['#UrbanPulse', '#Politikos', '#Documentary'],   priorityRank: 1 },
  'YouTube Shorts':   { bestTime: '12:30', hashtags: ['#Shorts', '#UrbanPulse'],                      priorityRank: 5 },
  'X (Twitter)':      { bestTime: '20:00', hashtags: ['#UrbanPulse', '#BreakingNews'],                 priorityRank: 3 },
  'Facebook':         { bestTime: '19:00', hashtags: ['#UrbanPulse', '#Politikos'],                    priorityRank: 6 },
  'Instagram':        { bestTime: '19:00', hashtags: ['#UrbanPulse', '#Reels', '#CityLife'],           priorityRank: 2 },
  'Instagram Reels':  { bestTime: '19:15', hashtags: ['#Reels', '#UrbanPulse'],                        priorityRank: 4 },
  'LinkedIn':         { bestTime: '14:00', hashtags: ['#Politikos', '#Journalism'],                    priorityRank: 8 },
  'Spotify':          { bestTime: '08:00', hashtags: [],                                               priorityRank: 9 },
  'WhatsApp Channel': { bestTime: '18:15', hashtags: [],                                               priorityRank: 7 },
  'Telegram Channel': { bestTime: '18:15', hashtags: [],                                               priorityRank: 10 },
  'Website':          { bestTime: '06:00', hashtags: [],                                               priorityRank: 11 },
}

/* ── Per-platform draft used while building a new slot in the wizard ─── */
export interface PlatformDraft {
  platform: Platform
  date: string
  time: string
  title: string
  description: string
  thumbnailName: string
  tags: string
  visibility: Visibility
}

export function emptyDraft(platform: Platform, date: string, episodeTitle: string): PlatformDraft {
  return {
    platform, date, time: '',
    title: episodeTitle,
    description: '',
    thumbnailName: '',
    tags: '',
    visibility: 'Public',
  }
}

/* ── Today's publish schedule table ──────────────────────────────────── */
export type SlotStatus = 'LIVE' | 'SCHEDULED' | 'PROCESSING' | 'COMPLETED' | 'FAILED'

export interface ScheduleEntry {
  id: string
  time: string
  platform: Platform
  episodeId: string
  episodeTitle: string
  type: string
  duration: string
  viewers: string
  viewersUp?: boolean
  status: SlotStatus
  retryCount?: number
  failReason?: string
}

export const SCHEDULE_TODAY_LABEL = 'Sun, 5 Jul 2026'

export const SCHEDULE_ENTRIES: ScheduleEntry[] = [
  { id: 'sl-1', time: '06:00', platform: 'YouTube',          episodeId: 'EP.042',  episodeTitle: 'Urban Pulse EP04',   type: 'Doc',       duration: '45 min', viewers: '1.2M', viewersUp: true, status: 'LIVE' },
  { id: 'sl-2', time: '06:15', platform: 'Instagram',        episodeId: 'EP.042',  episodeTitle: 'Urban Pulse EP04',   type: 'Doc',       duration: '45 min', viewers: '980K',                  status: 'LIVE' },
  { id: 'sl-3', time: '08:00', platform: 'Spotify',          episodeId: 'EP.012',  episodeTitle: 'Body Lab EP12',      type: 'Game Show', duration: '28 min', viewers: '—',                     status: 'SCHEDULED' },
  { id: 'sl-4', time: '09:00', platform: 'YouTube',          episodeId: 'EP.008',  episodeTitle: 'Evidence Table EP08', type: 'Panel',     duration: '55 min', viewers: '—',                     status: 'SCHEDULED' },
  { id: 'sl-5', time: '11:00', platform: 'X (Twitter)',      episodeId: 'EP.008',  episodeTitle: 'Evidence Table EP08', type: 'Panel',     duration: '55 min', viewers: '—',                     status: 'SCHEDULED' },
  { id: 'sl-6', time: '14:00', platform: 'LinkedIn',         episodeId: 'EP.SS01', episodeTitle: 'Shamirpet Stories',  type: 'Doc',       duration: '38 min', viewers: '—',                     status: 'SCHEDULED' },
  { id: 'sl-7', time: '16:30', platform: 'Telegram Channel', episodeId: 'EP.012',  episodeTitle: 'Body Lab EP12',      type: 'Game Show', duration: '28 min', viewers: '—', status: 'FAILED', retryCount: 3, failReason: 'Telegram bot token expired' },
  { id: 'sl-8', time: '18:00', platform: 'WhatsApp Channel', episodeId: 'EP.042',  episodeTitle: 'Urban Pulse EP04',   type: 'Doc',       duration: '45 min', viewers: '—',                     status: 'COMPLETED' },
]

/* ── F5 audit trail ──────────────────────────────────────────────────── */
export interface AuditEvent {
  event: string
  by: string
  at: string
  isSystem?: boolean
}

export const SCHEDULE_AUDIT_SEED: AuditEvent[] = [
  { event: 'EP.042 Urban Pulse — Cleared for Publishing',                 by: 'Broadcast Approval Board', at: 'Jul 5, 8:02 AM', isSystem: true },
  { event: 'YouTube — Published successfully',                            by: 'System', at: 'Jul 5, 6:00 AM', isSystem: true },
  { event: 'Instagram — Published successfully',                          by: 'System', at: 'Jul 5, 6:15 AM', isSystem: true },
  { event: 'Telegram Channel — Publish failed: bot token expired',        by: 'System', at: 'Jul 5, 4:30 PM', isSystem: true },
  { event: 'Auto-retry 3/3 exhausted — F2 urgent alert sent to publisher (WhatsApp + email)', by: 'System', at: 'Jul 5, 4:45 PM', isSystem: true },
  { event: 'WhatsApp Channel — Published successfully',                   by: 'System', at: 'Jul 5, 6:00 PM', isSystem: true },
]
