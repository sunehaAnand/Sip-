/* Shared M02 Content Data Bank types, seed data, and helpers.
   Imported by the Data Bank page and the Intelligence sub-nav badge. */

export type SourceType = 'X' | 'RSS' | 'NewsAPI' | 'YouTube'
export type Sentiment = 'Positive' | 'Neutral' | 'Negative'
export type Category =
  | 'Politics' | 'Economy' | 'Health' | 'Environment'
  | 'Technology' | 'Sports' | 'Civic' | 'Foreign'

export interface ContentItem {
  id: string
  title: string
  body: string
  sourceUrl: string
  source: string
  sourceType: SourceType
  category: Category
  sentiment: Sentiment
  relevanceScore: number
  keywords: string[]
  publishedAt: number
  ingestedAt: number
  mergedFrom?: number
}

export const ARCHIVE_DAYS = 90
const DAY_MS = 24 * 60 * 60 * 1000

export const DATABANK_LAST_VISIT_KEY = 'sip_databank_last_visit'
export const DATABANK_TO_BRIEF_KEY = 'sip_databank_to_brief'
export const DATABANK_AUDIT_LOG_KEY = 'sip_f5_audit_log'
export const DATABANK_VISITED_EVENT = 'sip:databank-visited'

export interface AuditEntry {
  id: string
  itemId: string
  itemTitle: string
  field: 'category' | 'relevanceScore'
  oldValue: string
  newValue: string
  actor: string
  at: number
}

// Fixed reference point (not `Date.now()`) so seed timestamps are identical
// however long the server module has been resident and however long after
// the client bundle re-evaluates it — avoids SSR/hydration mismatches.
const now = new Date('2026-07-02T12:00:00+05:30').getTime()
const min = (n: number) => n * 60 * 1000
const hr = (n: number) => n * 60 * 60 * 1000
const day = (n: number) => n * DAY_MS

export const SEED_ITEMS: ContentItem[] = [
  {
    id: 'ci-001', title: 'Finance Ministry Confirms Q1 GDP Growth at 7.2%',
    body: 'Official statement clarifies the quarterly estimate after early media speculation put the figure lower.',
    sourceUrl: 'https://thehindu.com/business/gdp-q1-2026', source: 'The Hindu', sourceType: 'NewsAPI',
    category: 'Economy', sentiment: 'Positive', relevanceScore: 88,
    keywords: ['GDP', 'economy', 'finance ministry', 'growth', 'quarterly report'],
    publishedAt: now - min(42), ingestedAt: now - min(38),
  },
  {
    id: 'ci-002', title: 'Verified handle posts MSP procurement figures — 3.1k reposts in 12m',
    body: 'Thread breaks down minimum support price procurement by state, citing agriculture ministry data.',
    sourceUrl: 'https://x.com/AGRIDESKIN/status/1', source: '@AGRIDESKIN', sourceType: 'X',
    category: 'Economy', sentiment: 'Neutral', relevanceScore: 61,
    keywords: ['MSP', 'procurement', 'agriculture', 'farmers', 'state data'],
    publishedAt: now - min(18), ingestedAt: now - min(12),
  },
  {
    id: 'ci-003', title: "Thread: 'hospital oxygen crisis' — 14 hospitals tagged, viral in 40m",
    body: 'Unverified claim of oxygen shortages spreading fast; no primary source cited yet.',
    sourceUrl: 'https://x.com/HEALTHWATCH_IN/status/2', source: '@HEALTHWATCH_IN', sourceType: 'X',
    category: 'Health', sentiment: 'Negative', relevanceScore: 74,
    keywords: ['oxygen', 'hospitals', 'health crisis', 'viral', 'unverified'],
    publishedAt: now - min(9), ingestedAt: now - min(3),
  },
  {
    id: 'ci-004', title: 'NITI Aayog Releases Urban Mobility Index for 2026',
    body: 'Ranks 40 cities on public transit access, congestion, and last-mile connectivity.',
    sourceUrl: 'https://ndtv.com/civic/urban-mobility-index-2026', source: 'NDTV', sourceType: 'NewsAPI',
    category: 'Civic', sentiment: 'Neutral', relevanceScore: 55,
    keywords: ['urban mobility', 'NITI Aayog', 'transit', 'cities', 'index'],
    publishedAt: now - hr(1), ingestedAt: now - min(50),
    mergedFrom: 2,
  },
  {
    id: 'ci-005', title: 'Supreme Court Stays OBC Reservation Order in 3 States',
    body: 'Bench cites conflicting high court rulings; next hearing scheduled in three weeks.',
    sourceUrl: 'https://indianexpress.com/judiciary/obc-stay-order', source: 'Indian Express', sourceType: 'NewsAPI',
    category: 'Politics', sentiment: 'Neutral', relevanceScore: 79,
    keywords: ['Supreme Court', 'OBC reservation', 'judiciary', 'stay order', 'states'],
    publishedAt: now - hr(2), ingestedAt: now - hr(1) - min(45),
  },
  {
    id: 'ci-006', title: 'Collegium Op-Ed Cluster — 6 Regional Outlets Publish Identical Angle',
    body: 'Coordinated commentary pattern detected across vernacular press ahead of judicial appointments.',
    sourceUrl: 'https://vernacularpress.example/collegium-op-ed', source: 'Vernacular Press Aggregator', sourceType: 'RSS',
    category: 'Politics', sentiment: 'Negative', relevanceScore: 48,
    keywords: ['collegium', 'judiciary', 'op-ed', 'vernacular press', 'appointments'],
    publishedAt: now - hr(2) - min(20), ingestedAt: now - hr(2),
  },
  {
    id: 'ci-007', title: 'Hyderabad Metro Phase 3 Tender Notice Published in Official Gazette',
    body: 'Tender value pegged at ₹4,200 crore; submission deadline set for end of August.',
    sourceUrl: 'https://hmda.gov.in/gazette/metro-phase-3-tender', source: 'HMDA Gazette', sourceType: 'RSS',
    category: 'Civic', sentiment: 'Positive', relevanceScore: 66,
    keywords: ['metro', 'Hyderabad', 'tender', 'infrastructure', 'gazette'],
    publishedAt: now - hr(3), ingestedAt: now - hr(2) - min(40),
  },
  {
    id: 'ci-008', title: 'ISRO Announces Gaganyaan Crew Selection — 4 Names Confirmed',
    body: 'Confirmed astronaut-designates complete final training milestone ahead of mission window.',
    sourceUrl: 'https://economictimes.com/tech/gaganyaan-crew', source: 'Economic Times', sourceType: 'NewsAPI',
    category: 'Technology', sentiment: 'Positive', relevanceScore: 92,
    keywords: ['ISRO', 'Gaganyaan', 'space', 'astronauts', 'mission'],
    publishedAt: now - hr(3) - min(35), ingestedAt: now - hr(3) - min(10),
  },
  {
    id: 'ci-009', title: 'Interview: Ex-FM Discusses Budget Impact on Rural Economy',
    body: '38-minute sit-down covering subsidy reform, rural credit access, and inflation pass-through.',
    sourceUrl: 'https://youtube.com/watch?v=rsTv-ex-fm', source: 'Rajya Sabha TV', sourceType: 'YouTube',
    category: 'Economy', sentiment: 'Neutral', relevanceScore: 70,
    keywords: ['budget', 'rural economy', 'interview', 'subsidy', 'inflation'],
    publishedAt: now - hr(4), ingestedAt: now - hr(3) - min(50),
  },
  {
    id: 'ci-010', title: 'Ground Report: Flood Rescue Ops in Godavari Delta — Raw Footage',
    body: 'On-ground crew captures rescue operations across three delta villages after overnight rainfall.',
    sourceUrl: 'https://youtube.com/watch?v=tv9-godavari-floods', source: 'TV9 Telugu', sourceType: 'YouTube',
    category: 'Civic', sentiment: 'Negative', relevanceScore: 84,
    keywords: ['floods', 'Godavari', 'rescue', 'rainfall', 'delta'],
    publishedAt: now - hr(5), ingestedAt: now - hr(4) - min(45),
  },
  {
    id: 'ci-011', title: 'Cyclone Biparjoy Track Update — Coastal AP on High Alert',
    body: 'IMD advisory linked; landfall projected within 36 hours near the coastal belt.',
    sourceUrl: 'https://deccanchronicle.com/civic/cyclone-biparjoy-update', source: 'Deccan Chronicle', sourceType: 'NewsAPI',
    category: 'Environment', sentiment: 'Negative', relevanceScore: 81,
    keywords: ['cyclone', 'IMD', 'coastal', 'weather alert', 'Andhra Pradesh'],
    publishedAt: now - hr(6), ingestedAt: now - hr(5) - min(40),
  },
  {
    id: 'ci-012', title: 'Debate Panel on NEET Controversy — 5 Experts, 90-Minute Discussion',
    body: 'High-engagement panel covers exam integrity reforms proposed after this year’s irregularities.',
    sourceUrl: 'https://youtube.com/watch?v=news18-neet-panel', source: 'News18 India', sourceType: 'YouTube',
    category: 'Politics', sentiment: 'Negative', relevanceScore: 76,
    keywords: ['NEET', 'exam reform', 'debate', 'education', 'panel'],
    publishedAt: now - hr(8), ingestedAt: now - hr(7) - min(30),
  },
  {
    id: 'ci-013', title: 'Farmer Protests Resume in 4 Districts — Union Statement Issued',
    body: 'Union representatives cite unmet procurement price demands from last quarter’s talks.',
    sourceUrl: 'https://telugu360.com/politics/farmer-protests-resume', source: 'Telugu360', sourceType: 'RSS',
    category: 'Politics', sentiment: 'Negative', relevanceScore: 58,
    keywords: ['farmer protests', 'procurement price', 'districts', 'union', 'agriculture'],
    publishedAt: now - hr(10), ingestedAt: now - hr(9) - min(20),
  },
  {
    id: 'ci-014', title: 'Sports Journalist Reports Ranji Semifinal Squad Announcement Leaked',
    body: 'Unofficial squad list circulating online; board has not issued confirmation.',
    sourceUrl: 'https://x.com/SPORTSDESK24/status/3', source: '@SPORTSDESK24', sourceType: 'X',
    category: 'Sports', sentiment: 'Neutral', relevanceScore: 39,
    keywords: ['Ranji Trophy', 'cricket', 'squad', 'semifinal', 'leak'],
    publishedAt: now - hr(11), ingestedAt: now - hr(10) - min(45),
  },
  {
    id: 'ci-015', title: 'Press Conference: AI Startup Announces $500M Series C Funding Round',
    body: 'Round led by two sovereign funds; company plans regional-language model expansion.',
    sourceUrl: 'https://youtube.com/watch?v=cnbc-series-c', source: 'CNBC TV18', sourceType: 'YouTube',
    category: 'Technology', sentiment: 'Positive', relevanceScore: 69,
    keywords: ['AI startup', 'funding', 'series C', 'venture capital', 'technology'],
    publishedAt: now - hr(13), ingestedAt: now - hr(12) - min(30),
  },
  {
    id: 'ci-016', title: 'PIB Release — India-UAE Trade Corridor MoU Full Text Published',
    body: 'Ministry of Commerce publishes complete memorandum text following signing ceremony.',
    sourceUrl: 'https://pib.gov.in/press/india-uae-trade-corridor', source: 'PIB Wire', sourceType: 'RSS',
    category: 'Foreign', sentiment: 'Positive', relevanceScore: 72,
    keywords: ['trade corridor', 'UAE', 'MoU', 'commerce ministry', 'foreign policy'],
    publishedAt: now - hr(15), ingestedAt: now - hr(14) - min(30),
  },
  {
    id: 'ci-017', title: 'MET Advisory — Heatwave Issued for 2 States, Grid Load Alert',
    body: 'Peak temperatures of 44°C expected by Thursday; power utilities asked to prep for surge demand.',
    sourceUrl: 'https://imd.gov.in/advisory/heatwave-jul-2026', source: 'IMD / MoES', sourceType: 'RSS',
    category: 'Environment', sentiment: 'Negative', relevanceScore: 63,
    keywords: ['heatwave', 'IMD advisory', 'grid load', 'temperature', 'power demand'],
    publishedAt: now - hr(20), ingestedAt: now - hr(19) - min(20),
  },
  {
    id: 'ci-018', title: 'SEBI Circular — New IPO Disclosure Norms Effective October 2026',
    body: 'Revised norms tighten pre-IPO related-party disclosure timelines for listing companies.',
    sourceUrl: 'https://sebi.gov.in/circulars/ipo-disclosure-2026', source: 'SEBI', sourceType: 'RSS',
    category: 'Economy', sentiment: 'Neutral', relevanceScore: 51,
    keywords: ['SEBI', 'IPO', 'disclosure norms', 'regulation', 'listing'],
    publishedAt: now - day(2), ingestedAt: now - day(2) + min(15),
  },
  {
    id: 'ci-019', title: 'CM Office Confirms State-Level EV Subsidy Extension for 2 Years',
    body: 'Extension applies to two-wheelers and commercial fleets registered before March 2028.',
    sourceUrl: 'https://x.com/CMOFFICE_AP/status/4', source: '@CMOFFICE_AP', sourceType: 'X',
    category: 'Politics', sentiment: 'Positive', relevanceScore: 68,
    keywords: ['EV subsidy', 'state government', 'electric vehicles', 'policy', 'extension'],
    publishedAt: now - day(3), ingestedAt: now - day(3) + min(30),
  },
  {
    id: 'ci-020', title: 'Health Ministry Advisory on Monsoon Vector Diseases',
    body: 'Dengue and malaria alert issued for eight states ahead of peak monsoon transmission window.',
    sourceUrl: 'https://mohfw.gov.in/advisory/monsoon-vector-2026', source: 'MoHFW RSS', sourceType: 'RSS',
    category: 'Health', sentiment: 'Negative', relevanceScore: 60,
    keywords: ['dengue', 'malaria', 'monsoon', 'health advisory', 'vector diseases'],
    publishedAt: now - day(5), ingestedAt: now - day(5) + min(20),
  },
  {
    id: 'ci-021', title: 'RBI Repo Rate Hike Explainer — 25bps, Third Consecutive Increase',
    body: 'Breaks down EMI impact across loan categories and the inflation data behind the decision.',
    sourceUrl: 'https://youtube.com/watch?v=rbi-repo-explainer', source: 'ET Now', sourceType: 'YouTube',
    category: 'Economy', sentiment: 'Neutral', relevanceScore: 85,
    keywords: ['RBI', 'repo rate', 'EMI', 'inflation', 'monetary policy'],
    publishedAt: now - day(9), ingestedAt: now - day(9) + min(40),
  },
  {
    id: 'ci-022', title: 'State Assembly Passes Municipal Election Amendment Bill',
    body: 'Bill revises ward delimitation timelines; opposition calls for judicial review.',
    sourceUrl: 'https://thehindu.com/politics/municipal-amendment-bill', source: 'The Hindu', sourceType: 'NewsAPI',
    category: 'Politics', sentiment: 'Negative', relevanceScore: 57,
    keywords: ['municipal election', 'assembly bill', 'ward delimitation', 'opposition', 'state politics'],
    publishedAt: now - day(35), ingestedAt: now - day(35) + min(25),
  },
  {
    id: 'ci-023', title: 'Archived — Budget Session Recap 2025: Key Allocations by Sector',
    body: 'Year-old sector-wise allocation breakdown, retained for reference and year-over-year comparison.',
    sourceUrl: 'https://economictimes.com/politics/budget-2025-recap', source: 'Economic Times', sourceType: 'NewsAPI',
    category: 'Economy', sentiment: 'Neutral', relevanceScore: 41,
    keywords: ['budget session', 'allocations', 'sector spending', '2025', 'archive'],
    publishedAt: now - day(95), ingestedAt: now - day(95) + min(20),
  },
  {
    id: 'ci-024', title: 'Archived — Telangana Formation Day Coverage Roundup',
    body: 'Compiled coverage of state formation day events, statements, and cultural programming.',
    sourceUrl: 'https://ndtv.com/civic/telangana-formation-day-2025', source: 'NDTV', sourceType: 'NewsAPI',
    category: 'Civic', sentiment: 'Positive', relevanceScore: 33,
    keywords: ['Telangana', 'formation day', 'state event', 'culture', 'archive'],
    publishedAt: now - day(140), ingestedAt: now - day(140) + min(15),
  },
]

export function isArchived(item: ContentItem, at = Date.now()): boolean {
  return at - item.publishedAt > ARCHIVE_DAYS * DAY_MS
}

export function timeAgo(ts: number, at = Date.now()): string {
  const diffMs = Math.max(0, at - ts)
  const mins = Math.floor(diffMs / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 90) return `${days}d ago`
  const months = Math.floor(days / 30)
  return `${months}mo ago`
}

export function formatFullDate(ts: number): string {
  return new Date(ts).toLocaleString('en-IN', {
    year: 'numeric', month: 'short', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hour12: false,
  })
}

export function unseenCount(items: ContentItem[], lastVisit: number): number {
  return items.filter(i => i.ingestedAt > lastVisit).length
}
