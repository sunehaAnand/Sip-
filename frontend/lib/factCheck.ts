/* Shared M01/M02 Fact Check queue types and helpers.
   Imported by the Fact Check page, the Intelligence sub-nav badge, and the
   Data Bank page (flag action + verification badge).

   The queue is now real ContentItems (via useContentItems), not a mock
   array — `fact_check_status` on each item is the backend's single source
   of truth, written by ContentItemRead and updated via
   PATCH /content-items/{id}/fact-check (useUpdateFactCheckStatus). The
   backend only models 4 coarse states (pending/verified/flagged/rejected);
   this page's richer 5-state workflow (QUEUED vs IN_REVIEW, plus DISPUTED,
   plus reviewer/notes/links/history) has no backend model, so those fields
   live in a local-only "overlay" keyed by the real ContentItem id — purely
   additive decoration layered onto real items, never a replacement data
   source for them. */

import type { SourceType } from './dataBank'
import type { ApiContentItem, ApiSourceType, FactCheckStatus as ApiFactCheckStatus } from './api/contentItems'

export type FCStatus = 'QUEUED' | 'IN_REVIEW' | 'VERIFIED' | 'FALSE' | 'DISPUTED'
export type FlagReason = 'Manually flagged' | 'AI-flagged — relevance/sentiment conflict' | 'Source credibility low'

export interface FCHistoryEntry {
  id: string
  at: number
  actor: string
  action: string
  note?: string
}

export interface FCItem {
  id: string
  contentItemId: string
  title: string
  sourceUrl: string
  source: string
  sourceType: SourceType
  publishedAt: number
  flaggedAt: number
  flagReason: FlagReason
  flaggedBy: string
  status: FCStatus
  reviewer?: string
  reviewStartedAt?: number
  verificationNotes: string[]
  supportingLinks: string[]
  disputeNote?: string
  decidedAt?: number
  history: FCHistoryEntry[]
}

export const OVERDUE_HOURS = 24
const HOUR_MS = 60 * 60 * 1000

export const FACT_CHECK_UPDATED_EVENT = 'sip:fact-check-updated'
export const FACT_CHECK_AUDIT_KEY = 'sip_fc_audit_log'

/* Backend's 4-state field -> this page's 5-state display. 'flagged' is
   ambiguous (IN_REVIEW vs DISPUTED aren't distinguished on the backend) —
   the local overlay's `localStatus` can refine it. */
export const API_STATUS_TO_FC: Record<ApiFactCheckStatus, FCStatus> = {
  pending: 'QUEUED', flagged: 'IN_REVIEW', verified: 'VERIFIED', rejected: 'FALSE',
}
export const DECISION_TO_API_STATUS: Record<FCStatus, ApiFactCheckStatus> = {
  QUEUED: 'pending', IN_REVIEW: 'flagged', VERIFIED: 'verified', FALSE: 'rejected', DISPUTED: 'flagged',
}

export function isBlockedFromBriefApi(status: ApiFactCheckStatus | undefined): boolean {
  return status === 'rejected'
}
export function isBlockedFromBrief(status: FCStatus | undefined): boolean {
  return status === 'FALSE'
}

export function queueCount(items: FCItem[]): number {
  return items.filter(i => i.status === 'QUEUED' || i.status === 'IN_REVIEW').length
}
export function hasOverdue(items: FCItem[], at = Date.now()): boolean {
  return items.some(i => i.status === 'QUEUED' && at - i.flaggedAt > OVERDUE_HOURS * HOUR_MS)
}
export function isOverdue(item: FCItem, at = Date.now()): boolean {
  return item.status === 'QUEUED' && at - item.flaggedAt > OVERDUE_HOURS * HOUR_MS
}

/* ── Local overlay: decoration only, keyed by real ContentItem id ──── */

export interface FCOverlay {
  reviewer?: string
  reviewStartedAt?: number
  verificationNotes: string[]
  supportingLinks: string[]
  disputeNote?: string
  localStatus?: 'IN_REVIEW' | 'DISPUTED'
  flagReason?: FlagReason
  flaggedBy?: string
  flaggedAt?: number
  decidedAt?: number
  history: FCHistoryEntry[]
}

const OVERLAY_STORE_KEY = 'sip_fact_check_overlay'

function emptyOverlay(): FCOverlay {
  return { verificationNotes: [], supportingLinks: [], history: [] }
}

export function loadOverlays(): Record<string, FCOverlay> {
  if (typeof window === 'undefined') return {}
  try {
    return JSON.parse(localStorage.getItem(OVERLAY_STORE_KEY) ?? '{}')
  } catch {
    return {}
  }
}

function saveOverlays(overlays: Record<string, FCOverlay>) {
  try {
    localStorage.setItem(OVERLAY_STORE_KEY, JSON.stringify(overlays))
  } catch {
    // ignore storage errors
  }
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event(FACT_CHECK_UPDATED_EVENT))
  }
}

export function updateOverlay(contentItemId: string, patch: (cur: FCOverlay) => FCOverlay) {
  const overlays = loadOverlays()
  overlays[contentItemId] = patch(overlays[contentItemId] ?? emptyOverlay())
  saveOverlays(overlays)
}

export interface FCAuditEntry {
  id: string
  itemId: string
  itemTitle: string
  action: string
  actor: string
  note?: string
  at: number
}

export function loadAuditLog(): FCAuditEntry[] {
  if (typeof window === 'undefined') return []
  try {
    return JSON.parse(localStorage.getItem(FACT_CHECK_AUDIT_KEY) ?? '[]')
  } catch {
    return []
  }
}

export function appendAuditEntries(entries: FCAuditEntry[]) {
  if (entries.length === 0) return
  try {
    localStorage.setItem(FACT_CHECK_AUDIT_KEY, JSON.stringify([...loadAuditLog(), ...entries]))
  } catch {
    // ignore storage errors
  }
}

const API_SOURCE_TYPE_LABEL: Record<ApiSourceType, SourceType> = {
  x: 'X', rss: 'RSS', news_api: 'NewsAPI', youtube: 'YouTube', manual: 'RSS',
}

/** Merge a real ContentItem with its local overlay into the display-ready FCItem shape. */
export function mergeFCItem(apiItem: ApiContentItem, overlay: FCOverlay | undefined): FCItem {
  const baseStatus = API_STATUS_TO_FC[apiItem.fact_check_status]
  const status = baseStatus === 'IN_REVIEW' && overlay?.localStatus ? overlay.localStatus : baseStatus
  return {
    id: apiItem.id,
    contentItemId: apiItem.id,
    title: apiItem.title ?? apiItem.body.slice(0, 100),
    sourceUrl: apiItem.source_url ?? '',
    source: apiItem.source_name ?? 'Unknown source',
    sourceType: apiItem.source_type ? API_SOURCE_TYPE_LABEL[apiItem.source_type] : 'RSS',
    publishedAt: new Date(apiItem.published_at).getTime(),
    flaggedAt: overlay?.flaggedAt ?? new Date(apiItem.ingested_at).getTime(),
    flagReason: overlay?.flagReason ?? 'Manually flagged',
    flaggedBy: overlay?.flaggedBy ?? 'Unknown',
    status,
    reviewer: overlay?.reviewer,
    reviewStartedAt: overlay?.reviewStartedAt,
    verificationNotes: overlay?.verificationNotes ?? [],
    supportingLinks: overlay?.supportingLinks ?? [],
    disputeNote: overlay?.disputeNote,
    decidedAt: overlay?.decidedAt,
    history: overlay?.history ?? [],
  }
}

/** Real items that need attention in the fact-check queue: explicitly
 *  flagged locally (has an overlay) or already non-pending on the backend
 *  (flagged/verified/rejected via this UI or elsewhere) — NOT every
 *  ingested item, most of which are routine and never need review. */
export function isInFactCheckQueue(apiItem: ApiContentItem, overlays: Record<string, FCOverlay>): boolean {
  return !!overlays[apiItem.id] || apiItem.fact_check_status !== 'pending'
}
