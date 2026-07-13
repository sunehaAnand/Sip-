/* M13 Performance Analytics — Analytics > Show Performance.
   5 platform API pollers (Celery, every 24h) write an AnalyticsSnapshot per
   episode · per platform · per day, kept permanently. This module holds the
   flattened mock of that snapshot store plus the derived KPI/chart helpers
   the Show Performance screen renders from. */

export const DATE_RANGES = ['Last 7 days', 'Last 30 days', 'Last 90 days', 'This Year'] as const
export type DateRange = typeof DATE_RANGES[number]

export const FORMATS = ['All Formats', 'Interview', 'Panel', 'Documentary', 'Breaking'] as const
export type Format = typeof FORMATS[number]

export const PLATFORM_FILTERS = ['All Platforms', 'YouTube', 'Instagram', 'Facebook', 'X', 'LinkedIn', 'Spotify'] as const
export type PlatformFilter = typeof PLATFORM_FILTERS[number]
export type PlatformName = Exclude<PlatformFilter, 'All Platforms'>

export const PLATFORM_METRIC_LABELS: Record<PlatformName, [string, string, string]> = {
  YouTube: ['Views', 'Watch Time', 'Retention %'],
  Instagram: ['Reach', 'Impressions', 'Reels Plays'],
  Facebook: ['Reach', 'Reactions', 'Shares'],
  X: ['Impressions', 'Engagements', 'Retweets'],
  LinkedIn: ['Impressions', 'Clicks', 'Shares'],
  Spotify: ['Plays', 'Listeners', 'Completion Rate'],
}

export interface PlatformBreakdown {
  platform: PlatformName
  values: [string, string, string]
}

export interface Episode {
  id: string
  ep: string
  title: string
  show: string
  format: Exclude<Format, 'All Formats'>
  leadPlatform: PlatformName
  publishedAt: string
  publishedOrder: number
  reach: number
  watchTimePct: number
  retentionRate: number
  shares: number
  comments: number
  likes: number
  ctr: number
  newFollowers: number
  guestRating: number
  trend: 'up' | 'down' | 'flat'
  trendVal: string
  showAverageReach: number
  platforms: PlatformBreakdown[]
  aiInsight: string
}

function sparklineFrom(finalReach: number): number[] {
  return [0.12, 0.30, 0.50, 0.66, 0.80, 0.92, 1].map(f => Math.round(finalReach * f))
}

export const EPISODES: Episode[] = [
  {
    id: 'e1', ep: 'EP-0061', title: 'Parliament Watch — Budget 2025', show: 'Parliament Watch',
    format: 'Breaking', leadPlatform: 'YouTube', publishedAt: 'Jun 29', publishedOrder: 7,
    reach: 1_040_000, watchTimePct: 68, retentionRate: 72, shares: 3420, comments: 891, likes: 9800,
    ctr: 8.4, newFollowers: 2100, guestRating: 4.7, trend: 'up', trendVal: '↑ 24%',
    showAverageReach: 800_000,
    platforms: [
      { platform: 'YouTube', values: ['842K', '18m 40s', '72%'] },
      { platform: 'X', values: ['340K', '28K', '4.1K'] },
      { platform: 'LinkedIn', values: ['42K', '1.8K', '620'] },
    ],
    aiInsight: 'Budget-session clip drove a spike on X (4.1K retweets) — the embargo-lift timing worked. Consider a same-day LinkedIn explainer next session to capture the policy-audience segment currently under-indexed.',
  },
  {
    id: 'e2', ep: 'EP-0058', title: 'Urban Pulse — Night City', show: 'Urban Pulse',
    format: 'Documentary', leadPlatform: 'YouTube', publishedAt: 'Jun 25', publishedOrder: 6,
    reach: 920_000, watchTimePct: 74, retentionRate: 78, shares: 2880, comments: 614, likes: 11200,
    ctr: 7.1, newFollowers: 1800, guestRating: 4.5, trend: 'up', trendVal: '↑ 11%',
    showAverageReach: 850_000,
    platforms: [
      { platform: 'YouTube', values: ['690K', '22m 10s', '78%'] },
      { platform: 'Instagram', values: ['210K', '480K', '1.2M'] },
      { platform: 'Facebook', values: ['180K', '12K', '3.4K'] },
    ],
    aiInsight: 'Retention (78%) is the strongest of the last 8 episodes — the night-shoot cinematography is a clear differentiator. Reels cutdown already outperforming the main upload on impressions/reach ratio; repackage 2–3 more verticals from this shoot.',
  },
  {
    id: 'e3', ep: 'EP-0055', title: 'The Startup Generation', show: 'The Startup Generation',
    format: 'Interview', leadPlatform: 'Instagram', publishedAt: 'Jun 21', publishedOrder: 5,
    reach: 860_000, watchTimePct: 61, retentionRate: 65, shares: 1940, comments: 438, likes: 7600,
    ctr: 5.8, newFollowers: 1200, guestRating: 4.3, trend: 'up', trendVal: '↑ 8%',
    showAverageReach: 950_000,
    platforms: [
      { platform: 'Instagram', values: ['310K', '620K', '1.6M'] },
      { platform: 'YouTube', values: ['320K', '14m 05s', '65%'] },
      { platform: 'Spotify', values: ['58K', '41K', '64%'] },
    ],
    aiInsight: 'Reach is trending up but still 9% below this show\'s 90-day average — the guest mix skewed early-stage founders this month vs. the usual growth-stage profile that performs best with this audience.',
  },
  {
    id: 'e4', ep: 'EP-0051', title: 'Ground Zero — EP12', show: 'Ground Zero',
    format: 'Documentary', leadPlatform: 'YouTube', publishedAt: 'Jun 17', publishedOrder: 4,
    reach: 690_000, watchTimePct: 58, retentionRate: 61, shares: 1560, comments: 322, likes: 5200,
    ctr: 4.9, newFollowers: 890, guestRating: 4.1, trend: 'flat', trendVal: '→ 0%',
    showAverageReach: 1_000_000,
    platforms: [
      { platform: 'YouTube', values: ['520K', '11m 40s', '61%'] },
      { platform: 'Facebook', values: ['95K', '6.1K', '1.1K'] },
      { platform: 'X', values: ['74K', '5.2K', '810'] },
    ],
    aiInsight: 'Reach is 31% below this show\'s average — thumbnail A/B test shows CTR dropped on the redesigned title card. Recommend reverting to the prior thumbnail template for EP13.',
  },
  {
    id: 'e5', ep: 'EP-0048', title: 'City Stories — Season Finale', show: 'City Stories',
    format: 'Panel', leadPlatform: 'Facebook', publishedAt: 'Jun 13', publishedOrder: 3,
    reach: 740_000, watchTimePct: 82, retentionRate: 86, shares: 4210, comments: 1120, likes: 15400,
    ctr: 9.2, newFollowers: 3400, guestRating: 4.9, trend: 'up', trendVal: '↑ 31%',
    showAverageReach: 700_000,
    platforms: [
      { platform: 'Facebook', values: ['410K', '38K', '4.2K'] },
      { platform: 'YouTube', values: ['260K', '24m 50s', '86%'] },
      { platform: 'Instagram', values: ['70K', '160K', '390K'] },
    ],
    aiInsight: 'Best-performing episode of the season across every metric. The finale panel format (multi-guest) clearly outperforms the standard single-guest cut — worth testing as the default format next season.',
  },
  {
    id: 'e6', ep: 'EP-0044', title: 'Election Special — Exit Poll', show: 'Election Special',
    format: 'Breaking', leadPlatform: 'X', publishedAt: 'Jun 9', publishedOrder: 2,
    reach: 510_000, watchTimePct: 44, retentionRate: 48, shares: 6780, comments: 2340, likes: 8900,
    ctr: 11.3, newFollowers: 5600, guestRating: 4.2, trend: 'up', trendVal: '↑ 44%',
    showAverageReach: 480_000,
    platforms: [
      { platform: 'X', values: ['290K', '61K', '6.8K'] },
      { platform: 'YouTube', values: ['150K', '6m 20s', '48%'] },
      { platform: 'LinkedIn', values: ['18K', '2.1K', '340'] },
    ],
    aiInsight: 'Highest CTR and follower conversion of the last 90 days — breaking/live-result formats convert new followers 3x better than scheduled content. Low retention is expected for exit-poll content; do not read as a quality signal.',
  },
  {
    id: 'e7', ep: 'EP-0041', title: 'Breaking Ground — S2', show: 'Breaking Ground',
    format: 'Interview', leadPlatform: 'Spotify', publishedAt: 'Jun 5', publishedOrder: 1,
    reach: 580_000, watchTimePct: 71, retentionRate: 75, shares: 980, comments: 204, likes: 3100,
    ctr: 3.2, newFollowers: 420, guestRating: 3.9, trend: 'down', trendVal: '↓ 6%',
    showAverageReach: 900_000,
    platforms: [
      { platform: 'Spotify', values: ['92K', '68K', '64%'] },
      { platform: 'YouTube', values: ['180K', '19m 30s', '75%'] },
      { platform: 'Instagram', values: ['40K', '95K', '210K'] },
    ],
    aiInsight: 'Reach is 36% below the show average and CTR is the weakest of the set — the guest for this episode had low social following, reducing cross-promotion reach. Pair upcoming low-profile guests with a stronger co-host promo push.',
  },
  {
    id: 'e8', ep: 'EP-0038', title: 'Morning Brief EP44', show: 'Morning Brief',
    format: 'Breaking', leadPlatform: 'YouTube', publishedAt: 'Jun 1', publishedOrder: 0,
    reach: 420_000, watchTimePct: 38, retentionRate: 41, shares: 720, comments: 138, likes: 2400,
    ctr: 3.8, newFollowers: 310, guestRating: 3.7, trend: 'down', trendVal: '↓ 12%',
    showAverageReach: 700_000,
    platforms: [
      { platform: 'YouTube', values: ['310K', '4m 10s', '41%'] },
      { platform: 'Facebook', values: ['65K', '3.8K', '640'] },
      { platform: 'X', values: ['45K', '2.9K', '380'] },
    ],
    aiInsight: 'Reach down 12% and 40% below show average — this slot is now competing with a rival morning bulletin that launched 3 weeks ago. Consider shifting publish time earlier by 30 minutes.',
  },
]

/* ── Derived / computed views ───────────────────────────────────────── */

export function formatCompact(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2).replace(/\.?0+$/, '')}M`
  if (n >= 1_000) return `${(n / 1_000).toFixed(0)}K`
  return String(n)
}

export interface KPIs {
  totalReach: number
  avgWatchTimePct: number
  avgRetention: number
  totalShares: number
  totalNewFollowers: number
  avgCTR: number
}

export function computeKPIs(list: Episode[]): KPIs {
  if (list.length === 0) return { totalReach: 0, avgWatchTimePct: 0, avgRetention: 0, totalShares: 0, totalNewFollowers: 0, avgCTR: 0 }
  const n = list.length
  return {
    totalReach: list.reduce((s, e) => s + e.reach, 0),
    avgWatchTimePct: Math.round(list.reduce((s, e) => s + e.watchTimePct, 0) / n),
    avgRetention: Math.round(list.reduce((s, e) => s + e.retentionRate, 0) / n),
    totalShares: list.reduce((s, e) => s + e.shares, 0),
    totalNewFollowers: list.reduce((s, e) => s + e.newFollowers, 0),
    avgCTR: Math.round((list.reduce((s, e) => s + e.ctr, 0) / n) * 10) / 10,
  }
}

export function reachOverTime(list: Episode[]): { date: string; reach: number; target: number }[] {
  const sorted = [...list].sort((a, b) => a.publishedOrder - b.publishedOrder)
  return sorted.map((e, i) => ({
    date: e.publishedAt,
    reach: Math.round(e.reach / 1000),
    target: Math.round(400 + i * 40),
  }))
}

export function engagementByShow(list: Episode[]): { show: string; likes: number; shares: number; comments: number }[] {
  const byShow = new Map<string, { likes: number; shares: number; comments: number }>()
  for (const e of list) {
    const cur = byShow.get(e.show) ?? { likes: 0, shares: 0, comments: 0 }
    byShow.set(e.show, { likes: cur.likes + Math.round(e.likes / 100), shares: cur.shares + Math.round(e.shares / 100), comments: cur.comments + Math.round(e.comments / 100) })
  }
  return Array.from(byShow.entries()).map(([show, v]) => ({ show, ...v })).slice(0, 6)
}

const BASE_RETENTION_CURVE = [100, 91, 83, 74, 68, 61, 52, 44, 37, 29, 22]
const BASE_AVG_RETENTION = 66

export function retentionCurve(list: Episode[]): { pct: string; viewers: number }[] {
  const kpi = computeKPIs(list)
  const ratio = kpi.avgRetention > 0 ? kpi.avgRetention / BASE_AVG_RETENTION : 1
  return BASE_RETENTION_CURVE.map((v, i) => ({
    pct: `${i * 10}%`,
    viewers: i === 0 ? 100 : Math.min(100, Math.round(v * ratio)),
  }))
}

export function topPerformers(list: Episode[], n = 5): Episode[] {
  return [...list].sort((a, b) => b.reach - a.reach).slice(0, n)
}

/** Episodes performing below 70% of their own show's average reach. */
export function needsAttention(list: Episode[]): Episode[] {
  return list.filter(e => e.reach < e.showAverageReach * 0.7)
}

export function vsShowAveragePct(e: Episode): number {
  return Math.round(((e.reach - e.showAverageReach) / e.showAverageReach) * 100)
}

export function sparkline(e: Episode): number[] {
  return sparklineFrom(e.reach)
}
