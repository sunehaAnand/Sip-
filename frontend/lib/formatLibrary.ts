/* Shared M04 Format Library types, seed data, and helpers.
   A curated reference library of show formats. Unranked by default;
   when a topic arrives from Trends, formats are AI-ranked by fit. */

export interface Segment {
  id: string
  name: string
  durationMin: number
}

export interface VersionEntry {
  version: string
  savedAt: number
  savedBy: string
  changeReason: string
  segmentsSnapshot: Segment[]
}

export interface UsageEntry {
  showTitle: string
  airedAt: number
  outcome: 'Strong' | 'Average' | 'Weak' | 'Pending'
  note?: string
}

export interface ShowFormat {
  id: string
  icon: string
  name: string
  description: string
  version: string
  durationMin: number
  durationMax: number
  segments: Segment[]
  bestFor: string[]
  aiNote: string
  lastUsedAt: number
  assignees: { initials: string; color: string }[]
  versionHistory: VersionEntry[]
  usageHistory: UsageEntry[]
  archived: boolean
  activeLinks: number
}

export const FORMAT_LIBRARY_AUDIT_KEY = 'sip_format_library_audit'
export const FORMAT_TO_BRIEF_KEY = 'sip_format_to_brief'

export interface FormatAuditEntry {
  id: string
  formatId: string
  formatName: string
  action: string
  actor: string
  note?: string
  at: number
}

const now = new Date('2026-07-02T12:00:00+05:30').getTime()
const DAY_MS = 24 * 60 * 60 * 1000
const day = (n: number) => now - n * DAY_MS

let segCounter = 0
const seg = (name: string, durationMin: number): Segment => ({ id: `seg-${++segCounter}`, name, durationMin })

export const SEED_FORMATS: ShowFormat[] = [
  {
    id: 'fmt-interview', icon: '🎤', name: 'Interview', description: 'One-on-one deep-dive format',
    version: 'v3.1', durationMin: 22, durationMax: 28,
    segments: [
      seg('Cold Open', 2), seg('Guest Intro', 3), seg('Background Context', 4),
      seg('Core Interview — Part 1', 5), seg('Core Interview — Part 2', 5), seg('Rapid Fire', 3), seg('Sign-off', 2),
    ],
    bestFor: ['Expert interview', 'Evergreen content'],
    aiNote: 'Strong expert narrative fit — guest-led pacing',
    lastUsedAt: day(20),
    assignees: [{ initials: 'SM', color: 'bg-indigo-500' }, { initials: 'AK', color: 'bg-purple-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(180), savedBy: 'S. Mitchel', changeReason: 'Initial version', segmentsSnapshot: [] },
      { version: 'v2.0', savedAt: day(95), savedBy: 'A. Kumar', changeReason: 'Added Rapid Fire closer segment — testing showed stronger audience retention in the last 90 seconds.', segmentsSnapshot: [] },
      { version: 'v3.0', savedAt: day(40), savedBy: 'S. Mitchel', changeReason: 'Split single 10-min interview block into two segments to allow a mid-roll ad break.', segmentsSnapshot: [] },
      { version: 'v3.1', savedAt: day(20), savedBy: 'S. Mitchel', changeReason: 'Trimmed Background Context from 6 to 4 minutes — pacing felt slow in post-production review.', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'Tech Tomorrow — Ep 3', airedAt: day(18), outcome: 'Strong', note: 'Guest-led pacing landed well; high completion rate.' },
      { showTitle: 'RBI Policy Decoded — Ep 1', airedAt: day(55), outcome: 'Average', note: 'Rapid Fire felt rushed for a finance-heavy topic.' },
      { showTitle: 'Wellness Game Show — Prep Interview', airedAt: day(90), outcome: 'Strong' },
    ],
    archived: false, activeLinks: 2,
  },
  {
    id: 'fmt-panel', icon: '💬', name: 'Panel Discussion', description: 'Multi-expert debate format',
    version: 'v2.8', durationMin: 30, durationMax: 45,
    segments: [
      seg('Cold Open', 2), seg('Panel Intros', 4), seg('Topic Framing', 3),
      seg('Round 1 Discussion', 6), seg('Audience Question', 3), seg('Round 2 Discussion', 6),
      seg('Counter-perspective', 5), seg('Closing Statements', 4), seg('Sign-off', 2),
    ],
    bestFor: ['Multi-perspective', 'Policy debate'],
    aiNote: 'Good for multi-perspective policy topics',
    lastUsedAt: day(23),
    assignees: [{ initials: 'MP', color: 'bg-orange-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(160), savedBy: 'M. Prasad', changeReason: 'Initial version', segmentsSnapshot: [] },
      { version: 'v2.0', savedAt: day(70), savedBy: 'M. Prasad', changeReason: 'Added Audience Question segment to boost engagement metrics.', segmentsSnapshot: [] },
      { version: 'v2.8', savedAt: day(23), savedBy: 'M. Prasad', changeReason: 'Extended Round 2 Discussion by 2 minutes after editorial feedback that debates were cut short.', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'Supreme Court Watch — Ep 4', airedAt: day(23), outcome: 'Strong' },
      { showTitle: 'Climate Chronicles — Ep 2', airedAt: day(60), outcome: 'Pending' },
    ],
    archived: false, activeLinks: 1,
  },
  {
    id: 'fmt-breaking', icon: '⚡', name: 'Breaking News', description: 'Fast-turnaround live format',
    version: 'v4.2', durationMin: 8, durationMax: 12,
    segments: [seg('Headline Brief', 2), seg('Field Report / Analyst', 6), seg('Wrap & Next Update', 2)],
    bestFor: ['Breaking news', 'Live coverage'],
    aiNote: 'Suitable for time-sensitive coverage',
    lastUsedAt: day(1),
    assignees: [{ initials: 'SC', color: 'bg-teal-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(200), savedBy: 'S. Chen', changeReason: 'Initial version', segmentsSnapshot: [] },
      { version: 'v3.0', savedAt: day(110), savedBy: 'S. Chen', changeReason: 'Cut segment count from 5 to 3 — control room feedback said the format needed to hit air faster.', segmentsSnapshot: [] },
      { version: 'v4.2', savedAt: day(1), savedBy: 'S. Chen', changeReason: 'Renamed "Analyst Take" to "Field Report / Analyst" to reflect flexible field-vs-studio sourcing.', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'Cyclone Biparjoy Coverage', airedAt: day(1), outcome: 'Strong', note: 'Fast turnaround kept pace with the live situation.' },
      { showTitle: 'Hospital Oxygen Crisis Update', airedAt: day(1), outcome: 'Pending' },
    ],
    archived: false, activeLinks: 0,
  },
  {
    id: 'fmt-documentary', icon: '📖', name: 'Documentary', description: 'Long-form narrative format',
    version: 'v1.4', durationMin: 45, durationMax: 60,
    segments: [
      seg('Cold Open', 3), seg('Act 1 — Setup', 6), seg('Character Intro', 4), seg('Act 1 — Development', 6),
      seg('Act 2 — Turn', 5), seg('Expert Testimony', 4), seg('Act 2 — Escalation', 6), seg('Archival Context', 4),
      seg('Act 3 — Climax', 5), seg('Reflection', 3), seg('Resolution', 4), seg('Credits / Sign-off', 2),
    ],
    bestFor: ['Investigative story', 'Evergreen content'],
    aiNote: 'Strong depth — requires more pre-production lead time',
    lastUsedAt: day(28),
    assignees: [{ initials: 'TR', color: 'bg-pink-500' }, { initials: 'SM', color: 'bg-indigo-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(140), savedBy: 'T. Reyes', changeReason: 'Initial version', segmentsSnapshot: [] },
      { version: 'v1.4', savedAt: day(28), savedBy: 'T. Reyes', changeReason: 'Added Archival Context segment for stories requiring historical grounding.', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'Urban Pulse — Ep 1', airedAt: day(28), outcome: 'Strong', note: 'Depth landed well; strong retention through Act 2.' },
    ],
    archived: false, activeLinks: 1,
  },
  {
    id: 'fmt-explainer', icon: '🎯', name: 'Explainer', description: 'Quick topic breakdown format',
    version: 'v2.1', durationMin: 10, durationMax: 15,
    segments: [seg('Hook', 2), seg('Problem Breakdown', 4), seg('Explanation Core', 5), seg('Takeaway', 2)],
    bestFor: ['Educational explainer', 'Evergreen content'],
    aiNote: 'Works best for evergreen topics, less suited for policy debate',
    lastUsedAt: day(21),
    assignees: [{ initials: 'AK', color: 'bg-purple-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(100), savedBy: 'A. Kumar', changeReason: 'Initial version', segmentsSnapshot: [] },
      { version: 'v2.1', savedAt: day(21), savedBy: 'A. Kumar', changeReason: 'Shortened Hook from 3 to 2 minutes based on drop-off analytics.', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'RBI Policy Decoded — Ep 2', airedAt: day(21), outcome: 'Average' },
    ],
    archived: false, activeLinks: 0,
  },
  {
    id: 'fmt-debate', icon: '🗣️', name: 'Debate', description: 'Structured two-sided confrontation format',
    version: 'v1.2', durationMin: 25, durationMax: 35,
    segments: [
      seg('Cold Open', 2), seg('Position Statements', 5), seg('Cross-examination', 8),
      seg('Moderator Questions', 6), seg('Closing Arguments', 5), seg('Sign-off', 2),
    ],
    bestFor: ['Policy debate', 'Multi-perspective'],
    aiNote: 'High-friction format — needs a strong neutral moderator',
    lastUsedAt: day(75),
    assignees: [{ initials: 'JT', color: 'bg-rose-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(120), savedBy: 'J. Torres', changeReason: 'Initial version', segmentsSnapshot: [] },
      { version: 'v1.2', savedAt: day(75), savedBy: 'J. Torres', changeReason: 'Added dedicated Moderator Questions segment after complaints about moderator being sidelined.', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'NEET Reform Special', airedAt: day(75), outcome: 'Weak', note: 'Cross-examination ran long and lost structure.' },
    ],
    archived: false, activeLinks: 0,
  },
  {
    id: 'fmt-magazine', icon: '📰', name: 'Magazine Show', description: 'Multi-segment rotating desk format',
    version: 'v1.0', durationMin: 20, durationMax: 30,
    segments: [
      seg('Cold Open', 2), seg('Desk Segment 1', 6), seg('Field Piece', 6), seg('Desk Segment 2', 6), seg('Sign-off', 2),
    ],
    bestFor: ['Cultural feature', 'Evergreen content'],
    aiNote: 'Retired after low completion rates on multi-topic pacing',
    lastUsedAt: day(220),
    assignees: [{ initials: 'ML', color: 'bg-cyan-500' }],
    versionHistory: [
      { version: 'v1.0', savedAt: day(240), savedBy: 'M. Lee', changeReason: 'Initial version', segmentsSnapshot: [] },
    ],
    usageHistory: [
      { showTitle: 'Climate Chronicles — Pilot', airedAt: day(220), outcome: 'Weak', note: 'Audience dropped off between segments — archived pending redesign.' },
    ],
    archived: true, activeLinks: 0,
  },
]

/** Which topic categories each "best for" tag serves — drives the per-topic AI fit score. */
const CATEGORY_AFFINITY: Record<string, string[]> = {
  Civic: ['Breaking news', 'Field reporting', 'Live coverage', 'Investigative story'],
  Politics: ['Policy debate', 'Multi-perspective', 'Investigative story'],
  Economy: ['Expert interview', 'Educational explainer'],
  Health: ['Breaking news', 'Expert interview', 'Live coverage'],
  Environment: ['Breaking news', 'Field reporting', 'Live coverage'],
  Technology: ['Expert interview', 'Educational explainer', 'Evergreen content'],
  Sports: ['Live coverage', 'Breaking news'],
  Foreign: ['Expert interview', 'Investigative story'],
}

export function computeTopicFit(format: ShowFormat, topicCategory: string): number {
  const affinity = CATEGORY_AFFINITY[topicCategory] ?? []
  const matches = format.bestFor.filter(b => affinity.includes(b)).length
  const base = 38 + matches * 19
  const offset = format.id.charCodeAt(format.id.length - 1) % 7
  return Math.max(15, Math.min(97, base + offset))
}

export function fitLabel(score: number): 'Strong fit' | 'Good fit' | 'Partial fit' {
  if (score >= 85) return 'Strong fit'
  if (score >= 65) return 'Good fit'
  return 'Partial fit'
}

export function fitRationale(format: ShowFormat, topicCategory: string, score: number): string {
  const label = fitLabel(score)
  const cat = topicCategory.toLowerCase()
  if (label === 'Strong fit') return `${format.name} pacing matches ${cat} stories needing depth and a guest-led narrative.`
  if (label === 'Good fit') return `Workable for ${cat} coverage — not the top structural match, but a safe pick.`
  return `Usable in a pinch for ${cat} topics; another format in this library fits the pacing better.`
}

export function bumpVersion(version: string): string {
  const match = version.match(/^v(\d+)\.(\d+)$/)
  if (!match) return version
  return `v${match[1]}.${Number(match[2]) + 1}`
}

export function loadAuditLog(): FormatAuditEntry[] {
  if (typeof window === 'undefined') return []
  try {
    return JSON.parse(localStorage.getItem(FORMAT_LIBRARY_AUDIT_KEY) ?? '[]')
  } catch {
    return []
  }
}

export function appendAuditEntries(entries: FormatAuditEntry[]) {
  if (entries.length === 0) return
  try {
    localStorage.setItem(FORMAT_LIBRARY_AUDIT_KEY, JSON.stringify([...loadAuditLog(), ...entries]))
  } catch {
    // ignore storage errors
  }
}
