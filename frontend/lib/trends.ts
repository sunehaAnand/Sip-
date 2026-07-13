/* Shared M03 Trend Discovery types, seed data, and helpers.
   Scores topic clusters of Data Bank ContentItems and surfaces the top
   trending topics. Imported by the Trends page, the Intelligence sub-nav
   badge (breaking-news dot), the Data Bank page ("view constituent items"
   hand-off), and the Format Library page (active-topic hand-off). */

export interface ScoreHistoryPoint { at: number; score: number }

export interface Topic {
  id: string
  name: string
  category: string
  contentItemIds: string[]
  velocity: number
  engagement: number
  politicalRelevance: number
  compositeScore: number
  aiBoost: boolean
  aiBoostReason?: string
  breaking: boolean
  breakingDetectedAt?: number
  sparkline: number[]
  scoreHistory: ScoreHistoryPoint[]
  lastContentAt: number
  archived: boolean
}

export const DECAY_HOURS = 48
export const ARCHIVE_THRESHOLD = 35

export const TRENDS_TO_DATABANK_KEY = 'sip_trends_to_databank'
export const TRENDS_ACTIVE_TOPIC_KEY = 'sip_trends_active_topic'
export const TRENDS_TO_BRIEF_KEY = 'sip_trends_to_brief'
export const TRENDS_ACTIVE_TOPIC_EVENT = 'sip:trends-active-topic-updated'

const now = new Date('2026-07-02T12:00:00+05:30').getTime()
const HOUR_MS = 60 * 60 * 1000
const DAY_MS = 24 * HOUR_MS
const hr = (n: number) => n * HOUR_MS
const day = (n: number) => n * DAY_MS

/** Daily Celery job trigger — 7am IST. */
export const LAST_DAILY_JOB_AT = now - hr(5)

export function computeComposite(velocity: number, engagement: number, politicalRelevance: number, aiBoost: boolean): number {
  const base = velocity * 0.4 + engagement * 0.35 + politicalRelevance * 0.25
  return Math.min(100, Math.round(base + (aiBoost ? 6 : 0)))
}

/** 14 daily points ending "today" — the permanent score-history log. */
function history(scores: number[]): ScoreHistoryPoint[] {
  return scores.map((score, i) => ({ at: now - day(scores.length - 1 - i), score }))
}

const seed = (
  id: string, name: string, category: string, contentItemIds: string[],
  velocity: number, engagement: number, politicalRelevance: number,
  aiBoost: boolean, aiBoostReason: string | undefined,
  breaking: boolean, breakingHoursAgo: number | undefined,
  sparkline: number[], last14: number[], lastContentHoursAgo: number, archived: boolean,
): Topic => ({
  id, name, category, contentItemIds, velocity, engagement, politicalRelevance,
  compositeScore: computeComposite(velocity, engagement, politicalRelevance, aiBoost),
  aiBoost, aiBoostReason, breaking, breakingDetectedAt: breaking && breakingHoursAgo !== undefined ? now - hr(breakingHoursAgo) : undefined,
  sparkline, scoreHistory: history(last14), lastContentAt: now - hr(lastContentHoursAgo), archived,
})

export const SEED_TOPICS: Topic[] = [
  seed(
    't-01', 'Monsoon Disaster Response — Coastal AP', 'Civic', ['ci-010', 'ci-011'],
    92, 88, 75, true, 'Linked to the wider "monsoon crisis" narrative — flood rescue ops and the Biparjoy cyclone track are the same developing story.',
    true, 2,
    [41, 48, 55, 60, 71, 84, 96], [38, 41, 44, 48, 52, 55, 58, 60, 66, 71, 79, 84, 90, 96], 1, false,
  ),
  seed(
    't-02', 'RBI Rate Hikes & EMI Squeeze', 'Economy', ['ci-021', 'ci-001'],
    58, 66, 70, false, undefined,
    false, undefined,
    [52, 55, 58, 60, 63, 65, 68], [40, 44, 47, 50, 52, 55, 58, 60, 61, 63, 64, 65, 66, 68], 34, false,
  ),
  seed(
    't-03', 'Farmer Protests & MSP Demands', 'Politics', ['ci-013', 'ci-002'],
    64, 59, 78, true, 'Cross-referenced with 3 other regional protest threads escalating the same procurement-price grievance.',
    false, undefined,
    [45, 48, 52, 58, 60, 63, 67], [30, 34, 38, 42, 45, 48, 50, 52, 55, 58, 60, 63, 65, 67], 10, false,
  ),
  seed(
    't-04', 'Judiciary Under Scrutiny — Collegium & OBC Stay', 'Politics', ['ci-006', 'ci-005'],
    49, 44, 68, false, undefined,
    false, undefined,
    [50, 52, 51, 49, 47, 46, 48], [55, 56, 54, 53, 52, 51, 50, 52, 51, 49, 47, 46, 47, 48], 3, false,
  ),
  seed(
    't-05', 'Hospital Oxygen Crisis Fallout', 'Health', ['ci-003', 'ci-020'],
    78, 82, 55, true, 'AI cross-checked against the national vector-disease advisory — same public-health anxiety driving both threads.',
    false, undefined,
    [30, 35, 42, 55, 64, 71, 79], [12, 15, 18, 22, 28, 30, 35, 42, 48, 55, 60, 64, 71, 79], 1, false,
  ),
  seed(
    't-06', 'ISRO Gaganyaan Mission Momentum', 'Technology', ['ci-008'],
    45, 61, 40, false, undefined,
    false, undefined,
    [30, 33, 38, 42, 44, 45, 46], [10, 14, 18, 22, 26, 29, 32, 35, 38, 40, 42, 44, 45, 46], 4, false,
  ),
  seed(
    't-07', 'AI Startup Funding Wave', 'Technology', ['ci-015'],
    38, 47, 20, false, undefined,
    false, undefined,
    [28, 30, 33, 35, 36, 37, 38], [15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 36, 37, 38], 13, false,
  ),
  seed(
    't-08', 'Urban Infrastructure Push — Metro & Mobility', 'Civic', ['ci-007', 'ci-004'],
    41, 38, 52, false, undefined,
    false, undefined,
    [36, 37, 38, 39, 40, 40, 41], [30, 31, 32, 33, 34, 35, 36, 37, 37, 38, 39, 40, 40, 41], 3, false,
  ),
  seed(
    't-09', 'NEET Exam Reform Debate', 'Politics', ['ci-012'],
    36, 51, 46, false, undefined,
    false, undefined,
    [40, 42, 41, 39, 38, 37, 36], [48, 47, 46, 45, 44, 43, 42, 41, 40, 39, 38, 37, 36, 36], 8, false,
  ),
  seed(
    't-10', 'India–UAE Trade Corridor', 'Foreign', ['ci-016'],
    22, 19, 44, false, undefined,
    false, undefined,
    [26, 25, 24, 23, 23, 22, 22], [20, 21, 22, 23, 24, 25, 25, 24, 24, 23, 23, 22, 22, 22], 15, false,
  ),
  seed(
    't-11', 'EV Subsidy Extension Push', 'Politics', ['ci-019'],
    28, 24, 38, false, undefined,
    false, undefined,
    [22, 23, 24, 25, 26, 27, 28], [10, 12, 14, 16, 18, 19, 20, 21, 22, 24, 25, 26, 27, 28], 72, false,
  ),
  seed(
    't-12', 'SEBI IPO Norms Tightening', 'Economy', ['ci-018'],
    19, 22, 34, false, undefined,
    false, undefined,
    [24, 23, 22, 21, 20, 20, 19], [30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 21, 20, 19, 19], 48, false,
  ),
  seed(
    't-13', 'Ranji Trophy Squad Leak', 'Sports', ['ci-014'],
    24, 30, 8, false, undefined,
    false, undefined,
    [20, 21, 22, 21, 20, 19, 18], [25, 26, 25, 24, 23, 22, 21, 20, 20, 19, 19, 18, 18, 18], 11, false,
  ),
  seed(
    't-14', 'Municipal Election Redistricting Row', 'Politics', ['ci-022'],
    8, 11, 22, false, undefined,
    false, undefined,
    [28, 24, 20, 16, 13, 10, 8], [55, 50, 46, 42, 38, 34, 30, 26, 22, 18, 15, 12, 10, 8], day(35) / HOUR_MS, true,
  ),
]

export function isStale(topic: Topic, at = Date.now()): boolean {
  return at - topic.lastContentAt > DECAY_HOURS * HOUR_MS
}

export function breakingTopic(topics: Topic[]): Topic | undefined {
  return topics.find(t => t.breaking && !t.archived)
}

export function rank(topics: Topic[]): Topic[] {
  return [...topics].filter(t => !t.archived).sort((a, b) => b.compositeScore - a.compositeScore)
}
