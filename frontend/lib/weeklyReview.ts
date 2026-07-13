/* M13 Performance Analytics — Analytics > Weekly Review.
   Every Monday 7am IST a Celery job aggregates the past 7 days of
   AnalyticsSnapshots, generates an AI narrative via the sip.perf_insights_v1
   prompt, and sends the digest via F2 to the Editorial Lead, Management,
   and Content team leads. This module holds that digest's mock output. */

export interface Recommendation {
  text: string
  actionLabel: string
  actionHref: string
}

export interface TopShow {
  rank: number
  ep: string
  title: string
  format: string
  reach: string
  wowChangePct: number
  topPlatform: string
  retention: number
  shares: number
  guestRating: number
  trend: 'up' | 'down' | 'flat'
}

export interface AiFlag {
  type: 'insight' | 'warning' | 'action'
  text: string
}

export interface TopTopic {
  topic: string
  totalViews: string
  trend: 'up' | 'down' | 'flat'
}

export interface NeedsAttentionItem {
  ep: string
  title: string
  pctOfAverage: number
  reason: string
}

export interface WowMetric {
  metric: string
  thisWeek: number
  lastWeek: number
  unit: string
  /** true = show point (pts) delta instead of % delta — for metrics that are already a percentage. */
  isPoints?: boolean
}

export interface WeekReview {
  id: string
  label: string
  short: string
  narrative: string[]
  aiFlags: AiFlag[]
  recommendations: Recommendation[]
  topShows: TopShow[]
  topTopics: TopTopic[]
  needsAttention: NeedsAttentionItem[]
  wow: WowMetric[]
}

const CURRENT_WEEK: WeekReview = {
  id: 'w0',
  label: 'Week of Jun 30 – Jul 6, 2026',
  short: 'Jun 30–Jul 6',
  narrative: [
    'Urban Pulse drove 3.2M views this week, outperforming its show average by 47% — the strongest single-episode result of the quarter. The urban-development topic angle continues to show durable audience interest across YouTube and Facebook.',
    'Documentary format outperforms Panel by 2.1x on YouTube this week, but that lead reverses on Instagram, where Panel-format cutdowns are getting a higher save-and-share rate. Platform-specific format selection is now a measurable lever, not just a hunch.',
    'Breaking-news content published Tue–Thu captured the highest completion rates of the week, consistent with the mid-week news-cycle pattern seen for the past three weeks running.',
  ],
  aiFlags: [
    { type: 'insight', text: 'Documentary format consistently outperforms Panel on YouTube retention (78% vs 61%) but Panel cutdowns win on Instagram saves — format selection should now branch by platform, not just by topic.' },
    { type: 'insight', text: 'Budget & policy topics generated 3× the average share rate this week. Recommend prioritising political-analysis formats for the next 2 weeks while the news cycle is active.' },
    { type: 'warning', text: 'Morning Brief (EP.058) retention at 58% of its show average — a rival network\'s new morning bulletin is now the likely cause. Review anchor performance and slot timing.' },
    { type: 'warning', text: 'Ground Zero EP12 (EP.052) is at 66% of its show average for the second consecutive week. The redesigned thumbnail template appears to be suppressing CTR — recommend reverting.' },
    { type: 'action', text: 'SOP update triggered: Documentary retention (78%) has exceeded the 3-week benchmark on YouTube. Update the M04 Format Library SOP to reflect current best practice.' },
  ],
  recommendations: [
    { text: 'Prioritise breaking news Tue–Thu', actionLabel: 'Create Brief', actionHref: '/content/briefs' },
    { text: 'Repackage EP.038 as YouTube Shorts', actionLabel: 'Schedule', actionHref: '/broadcast/schedule' },
    { text: 'Interview outperforming Panel by 2.1x', actionLabel: 'Open Format Library', actionHref: '/intelligence/format-library' },
  ],
  topShows: [
    { rank: 1, ep: 'EP.043', title: 'Urban Pulse — Night City',        format: 'Documentary', reach: '3.2M',  wowChangePct: 47, topPlatform: 'YouTube',   retention: 78, shares: 4210, guestRating: 4.8, trend: 'up' },
    { rank: 2, ep: 'EP.062', title: 'Parliament Watch — Budget 2025',  format: 'Breaking',     reach: '1.18M', wowChangePct: 24, topPlatform: 'YouTube',   retention: 72, shares: 3420, guestRating: 4.7, trend: 'up' },
    { rank: 3, ep: 'EP.049', title: 'City Stories — Season Finale',    format: 'Panel',        reach: '780K',  wowChangePct: 31, topPlatform: 'Facebook',  retention: 86, shares: 4620, guestRating: 4.9, trend: 'up' },
    { rank: 4, ep: 'EP.045', title: 'Election Special — Exit Poll',    format: 'Breaking',     reach: '620K',  wowChangePct: 44, topPlatform: 'X',         retention: 48, shares: 6780, guestRating: 4.2, trend: 'up' },
    { rank: 5, ep: 'EP.056', title: 'The Startup Generation',          format: 'Interview',    reach: '590K',  wowChangePct: 8,  topPlatform: 'Instagram', retention: 65, shares: 1940, guestRating: 4.3, trend: 'up' },
    { rank: 6, ep: 'EP.052', title: 'Ground Zero — EP12',              format: 'Documentary',  reach: '410K',  wowChangePct: 0,  topPlatform: 'YouTube',   retention: 61, shares: 1560, guestRating: 4.1, trend: 'flat' },
    { rank: 7, ep: 'EP.058', title: 'Morning Brief EP44',              format: 'Breaking',     reach: '260K',  wowChangePct: -12, topPlatform: 'YouTube',  retention: 41, shares: 720,  guestRating: 3.7, trend: 'down' },
  ],
  topTopics: [
    { topic: 'Urban Development',    totalViews: '1.8M', trend: 'up' },
    { topic: 'Budget & Policy',      totalViews: '1.6M', trend: 'up' },
    { topic: 'Startup Ecosystem',    totalViews: '1.1M', trend: 'up' },
    { topic: 'Water Crisis',         totalViews: '920K', trend: 'up' },
    { topic: 'Election Coverage',    totalViews: '860K', trend: 'up' },
    { topic: 'Sports',               totalViews: '740K', trend: 'flat' },
    { topic: 'Environment',          totalViews: '640K', trend: 'flat' },
    { topic: 'Education Reform',     totalViews: '520K', trend: 'up' },
    { topic: 'Health & Wellness',    totalViews: '410K', trend: 'down' },
    { topic: 'Morning News Roundup', totalViews: '340K', trend: 'down' },
  ],
  needsAttention: [
    { ep: 'EP.058', title: 'Morning Brief EP44',    pctOfAverage: 58, reason: 'Competing morning bulletin launched by a rival network 3 weeks ago' },
    { ep: 'EP.052', title: 'Ground Zero — EP12',    pctOfAverage: 66, reason: 'Redesigned thumbnail template reduced CTR vs. the prior template' },
    { ep: 'EP.042', title: 'Breaking Ground — S2',  pctOfAverage: 64, reason: 'Low cross-promotion reach — guest had limited social following' },
  ],
  wow: [
    { metric: 'Total Reach',    thisWeek: 8.2,  lastWeek: 6.1,  unit: 'M' },
    { metric: 'Avg Watch Time', thisWeek: 64,   lastWeek: 60,   unit: '%', isPoints: true },
    { metric: 'Avg Retention',  thisWeek: 68,   lastWeek: 63,   unit: '%', isPoints: true },
    { metric: 'Total Shares',   thisWeek: 24,   lastWeek: 18,   unit: 'K' },
    { metric: 'New Followers',  thisWeek: 9.4,  lastWeek: 7.1,  unit: 'K' },
    { metric: 'Avg CTR',        thisWeek: 7.2,  lastWeek: 6.8,  unit: '%', isPoints: true },
  ],
}

function scaleWeek(base: WeekReview, id: string, label: string, short: string, scale: number): WeekReview {
  const scaleNum = (v: string) => {
    const m = v.match(/^([\d.]+)([KM]?)$/)
    if (!m) return v
    const n = parseFloat(m[1]) * scale
    return `${n >= 10 ? Math.round(n) : n.toFixed(2).replace(/\.?0+$/, '')}${m[2]}`
  }
  return {
    ...base,
    id, label, short,
    narrative: [
      `Overall performance for ${short} tracked close to plan, with reach and engagement moving in line with the ${scale > 1 ? 'positive' : 'expected'} seasonal trend for this period.`,
      'Documentary and Breaking formats remained the two strongest performers on YouTube; Panel content continued to over-index on Instagram saves relative to its YouTube view count.',
    ],
    topShows: base.topShows.map(s => ({ ...s, reach: scaleNum(s.reach), wowChangePct: Math.round(s.wowChangePct * scale) })),
    topTopics: base.topTopics.map(t => ({ ...t, totalViews: scaleNum(t.totalViews) })),
    wow: base.wow.map(w => ({ ...w, thisWeek: Math.round(w.thisWeek * scale * 10) / 10, lastWeek: Math.round(w.lastWeek * scale * 0.9 * 10) / 10 })),
  }
}

export const WEEKS: WeekReview[] = [
  CURRENT_WEEK,
  scaleWeek(CURRENT_WEEK, 'w1', 'Week of Jun 23 – Jun 29, 2026', 'Jun 23–29', 0.86),
  scaleWeek(CURRENT_WEEK, 'w2', 'Week of Jun 16 – Jun 22, 2026', 'Jun 16–22', 0.78),
  scaleWeek(CURRENT_WEEK, 'w3', 'Week of Jun 9 – Jun 15, 2026',  'Jun 9–15',  0.74),
]

export function wowChangeLabel(m: WowMetric): { text: string; up: boolean } {
  if (m.isPoints) {
    const delta = Math.round((m.thisWeek - m.lastWeek) * 10) / 10
    return { text: `${delta >= 0 ? '↑' : '↓'} ${Math.abs(delta)}pts`, up: delta >= 0 }
  }
  const pct = Math.round(((m.thisWeek - m.lastWeek) / m.lastWeek) * 100)
  return { text: `${pct >= 0 ? '↑' : '↓'} ${Math.abs(pct)}%`, up: pct >= 0 }
}
