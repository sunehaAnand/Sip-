'use client'

import { useEffect, useMemo, useState } from 'react'
import {
  ShieldCheck, ShieldAlert, ShieldQuestion, Clock, ExternalLink,
  CheckCircle2, XCircle, AlertTriangle, RotateCcw, ChevronDown, ChevronUp,
  History, X, Plus, Link2, Twitter, Rss, Newspaper, Youtube, UserCheck,
} from 'lucide-react'
import {
  OVERDUE_HOURS, FACT_CHECK_UPDATED_EVENT, loadOverlays, updateOverlay, loadAuditLog, appendAuditEntries,
  queueCount, hasOverdue, isOverdue, mergeFCItem, isInFactCheckQueue, DECISION_TO_API_STATUS,
  type FCItem, type FCStatus, type FlagReason, type FCAuditEntry, type FCOverlay,
} from '@/lib/factCheck'
import { timeAgo, formatFullDate, type SourceType } from '@/lib/dataBank'
import { useContentItems, useUpdateFactCheckStatus } from '@/lib/api/contentItems'

/* ── Config ──────────────────────────────────────────────── */
const SOURCE_ICON: Record<SourceType, React.ReactNode> = {
  X: <Twitter className="w-3 h-3" />, RSS: <Rss className="w-3 h-3" />,
  NewsAPI: <Newspaper className="w-3 h-3" />, YouTube: <Youtube className="w-3 h-3" />,
}
const SOURCE_COLOR: Record<SourceType, string> = {
  X: 'bg-slate-900 text-white', RSS: 'bg-orange-500 text-white',
  NewsAPI: 'bg-blue-600 text-white', YouTube: 'bg-red-600 text-white',
}

const STATUS_CFG: Record<FCStatus, { label: string; icon: React.ReactNode; badge: string }> = {
  QUEUED:    { label: 'Queued',    icon: <Clock className="w-3 h-3" />,          badge: 'bg-slate-100 text-slate-600 border-slate-300' },
  IN_REVIEW: { label: 'In Review', icon: <ShieldQuestion className="w-3 h-3" />, badge: 'bg-amber-50 text-amber-700 border-amber-300' },
  VERIFIED:  { label: 'Verified',  icon: <ShieldCheck className="w-3 h-3" />,    badge: 'bg-green-50 text-green-700 border-green-300' },
  FALSE:     { label: 'False',     icon: <XCircle className="w-3 h-3" />,        badge: 'bg-red-50 text-red-600 border-red-300' },
  DISPUTED:  { label: 'Disputed',  icon: <AlertTriangle className="w-3 h-3" />,  badge: 'bg-amber-50 text-amber-700 border-amber-300' },
}

const FLAG_REASON_COLOR: Record<FlagReason, string> = {
  'Manually flagged': 'bg-slate-100 text-slate-600',
  'AI-flagged — relevance/sentiment conflict': 'bg-indigo-50 text-indigo-700',
  'Source credibility low': 'bg-orange-50 text-orange-700',
}

type Tab = 'ALL' | FCStatus

/* ── Audit drawer (shared visual language with Data Bank) ──── */
function AuditDrawer({ entries, onClose }: { entries: FCAuditEntry[]; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex justify-end" style={{ backgroundColor: 'rgba(15,23,42,0.4)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white w-[440px] h-full shadow-2xl flex flex-col">
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 shrink-0">
          <div>
            <h2 className="text-[13px] font-bold text-slate-900">F5 Audit Log</h2>
            <p className="text-[9px] text-slate-400">Every fact-check decision, in order</p>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-4 h-4 text-slate-400" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-4 flex flex-col gap-2.5">
          {entries.length === 0 && <p className="text-[11px] text-slate-400 text-center py-12">No decisions recorded yet.</p>}
          {entries.slice().reverse().map(e => (
            <div key={e.id} className="border border-slate-200 rounded-lg px-3 py-2.5">
              <p className="text-[11px] font-semibold text-slate-800 leading-snug mb-1 line-clamp-2">{e.itemTitle}</p>
              <p className="text-[10px] text-slate-500">
                <span className="font-semibold text-slate-600">{e.action}</span>{e.note && <> — {e.note}</>}
              </p>
              <p className="text-[9px] text-slate-400 mt-1">{e.actor} · {formatFullDate(e.at)}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

/* ── Item card ───────────────────────────────────────────── */
function FCCard({
  item, now, onPickUp, onAddNote, onAddLink, onDecide,
}: {
  item: FCItem
  now: number
  onPickUp: (id: string) => void
  onAddNote: (id: string, note: string) => void
  onAddLink: (id: string, link: string) => void
  onDecide: (id: string, status: FCStatus, disputeNote?: string) => void
}) {
  const [historyOpen, setHistoryOpen] = useState(false)
  const [noteDraft, setNoteDraft] = useState('')
  const [linkDraft, setLinkDraft] = useState('')
  const [disputeDraft, setDisputeDraft] = useState('')
  const [disputeError, setDisputeError] = useState(false)

  const cfg = STATUS_CFG[item.status]
  const overdue = isOverdue(item, now)
  const resolved = item.status === 'VERIFIED' || item.status === 'FALSE' || item.status === 'DISPUTED'

  const handleMarkDisputed = () => {
    if (!disputeDraft.trim()) { setDisputeError(true); return }
    onDecide(item.id, 'DISPUTED', disputeDraft.trim())
  }

  return (
    <div className={`bg-white border border-slate-200 rounded-xl overflow-hidden ${
      item.status === 'FALSE' ? 'border-l-4 border-l-red-400' :
      overdue ? 'border-l-4 border-l-amber-400' :
      item.status === 'DISPUTED' ? 'border-l-4 border-l-amber-300' : ''
    }`}>
      <div className="px-4 pt-3.5 pb-3">
        {/* Top row */}
        <div className="flex items-start justify-between gap-2 mb-2">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className={`inline-flex items-center gap-1 text-[8px] font-bold px-1.5 py-0.5 rounded ${SOURCE_COLOR[item.sourceType]}`}>
              {SOURCE_ICON[item.sourceType]} {item.sourceType}
            </span>
            <span className="text-[9px] text-slate-400 font-medium">{item.source}</span>
            <span className={`text-[8px] font-semibold rounded px-1.5 py-0.5 ${FLAG_REASON_COLOR[item.flagReason]}`}>{item.flagReason}</span>
            {overdue && (
              <span className="text-[8px] font-bold text-amber-700 bg-amber-100 border border-amber-300 rounded px-1.5 py-0.5">
                OVERDUE &gt;{OVERDUE_HOURS}h
              </span>
            )}
          </div>
          <span className={`inline-flex items-center gap-1 text-[9px] font-bold border rounded-full px-2 py-0.5 shrink-0 ${cfg.badge}`}>
            {cfg.icon} {cfg.label}
          </span>
        </div>

        {/* Title */}
        <p className="text-[13px] font-bold text-slate-800 leading-snug mb-1.5">{item.title}</p>

        {/* Source URL + published date */}
        <div className="flex items-center gap-3 mb-2 flex-wrap">
          <a href={item.sourceUrl} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-[9px] text-blue-500 hover:underline">
            <ExternalLink className="w-2.5 h-2.5" /> source
          </a>
          <span className="text-[9px] text-slate-400">Published {formatFullDate(item.publishedAt)}</span>
          <span className="text-[9px] text-slate-400">Flagged {timeAgo(item.flaggedAt, now)} by {item.flaggedBy}</span>
        </div>

        {/* Queued: pick up */}
        {item.status === 'QUEUED' && (
          <button
            onClick={() => onPickUp(item.id)}
            className="w-full flex items-center justify-center gap-1.5 text-[10px] font-bold text-white rounded-lg py-2 hover:opacity-90 transition-colors"
            style={{ backgroundColor: '#723d46' }}
          >
            <UserCheck className="w-3.5 h-3.5" /> Pick Up for Review
          </button>
        )}

        {/* In review: working area */}
        {item.status === 'IN_REVIEW' && (
          <div className="flex flex-col gap-3 mt-1">
            <p className="text-[9px] text-slate-500">
              <ShieldQuestion className="w-3 h-3 inline mr-1 text-amber-500" />
              In review by <span className="font-semibold text-slate-700">{item.reviewer}</span> · started {item.reviewStartedAt ? timeAgo(item.reviewStartedAt, now) : ''}
            </p>

            {item.verificationNotes.length > 0 && (
              <div className="flex flex-col gap-1">
                <span className="text-[8px] font-bold text-slate-400 tracking-wider">VERIFICATION NOTES</span>
                {item.verificationNotes.map((n, i) => (
                  <p key={i} className="text-[10px] text-slate-600 bg-slate-50 border border-slate-200 rounded px-2 py-1.5">{n}</p>
                ))}
              </div>
            )}
            {item.supportingLinks.length > 0 && (
              <div className="flex flex-col gap-1">
                <span className="text-[8px] font-bold text-slate-400 tracking-wider">SUPPORTING LINKS</span>
                {item.supportingLinks.map((l, i) => (
                  <a key={i} href={l} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-[9px] text-blue-500 hover:underline truncate">
                    <Link2 className="w-2.5 h-2.5 shrink-0" /> {l}
                  </a>
                ))}
              </div>
            )}

            <div className="flex gap-1.5">
              <input
                value={noteDraft}
                onChange={e => setNoteDraft(e.target.value)}
                placeholder="Add a verification note against a trusted reference source…"
                className="flex-1 h-7 border border-slate-200 rounded px-2 text-[10px] text-slate-700 placeholder:text-slate-400 focus:outline-none focus:border-amber-500"
              />
              <button
                onClick={() => { if (noteDraft.trim()) { onAddNote(item.id, noteDraft.trim()); setNoteDraft('') } }}
                className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 hover:bg-slate-50"
              >
                <Plus className="w-3 h-3" /> Note
              </button>
            </div>
            <div className="flex gap-1.5">
              <input
                value={linkDraft}
                onChange={e => setLinkDraft(e.target.value)}
                placeholder="Attach a supporting URL or document link…"
                className="flex-1 h-7 border border-slate-200 rounded px-2 text-[10px] text-slate-700 placeholder:text-slate-400 focus:outline-none focus:border-amber-500"
              />
              <button
                onClick={() => { if (linkDraft.trim()) { onAddLink(item.id, linkDraft.trim()); setLinkDraft('') } }}
                className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 hover:bg-slate-50"
              >
                <Plus className="w-3 h-3" /> Link
              </button>
            </div>

            <div className="flex flex-col gap-1">
              <input
                value={disputeDraft}
                onChange={e => { setDisputeDraft(e.target.value); setDisputeError(false) }}
                placeholder="Disclaimer note (required to mark Disputed)…"
                className={`h-7 border rounded px-2 text-[10px] text-slate-700 placeholder:text-slate-400 focus:outline-none ${disputeError ? 'border-red-300 focus:border-red-400' : 'border-slate-200 focus:border-amber-500'}`}
              />
              {disputeError && <span className="text-[9px] text-red-500">A disclaimer note is required before marking Disputed.</span>}
            </div>

            <div className="grid grid-cols-4 gap-1.5 pt-1">
              <button onClick={() => onDecide(item.id, 'VERIFIED')} className="flex flex-col items-center gap-0.5 text-[9px] font-bold bg-green-600 text-white rounded-lg py-2 hover:bg-green-700 transition-colors">
                <ShieldCheck className="w-3.5 h-3.5" /> Verified
              </button>
              <button onClick={() => onDecide(item.id, 'FALSE')} className="flex flex-col items-center gap-0.5 text-[9px] font-bold bg-red-100 text-red-700 border border-red-200 rounded-lg py-2 hover:bg-red-200 transition-colors">
                <XCircle className="w-3.5 h-3.5" /> False
              </button>
              <button onClick={handleMarkDisputed} className="flex flex-col items-center gap-0.5 text-[9px] font-bold bg-amber-100 text-amber-700 border border-amber-200 rounded-lg py-2 hover:bg-amber-200 transition-colors">
                <AlertTriangle className="w-3.5 h-3.5" /> Disputed
              </button>
              <button onClick={() => onDecide(item.id, 'QUEUED')} className="flex flex-col items-center gap-0.5 text-[9px] font-bold bg-slate-100 text-slate-600 border border-slate-200 rounded-lg py-2 hover:bg-slate-200 transition-colors">
                <RotateCcw className="w-3.5 h-3.5" /> Needs More
              </button>
            </div>
          </div>
        )}

        {/* Resolved summary */}
        {resolved && (
          <div className="flex flex-col gap-2 mt-1">
            <div className={`rounded-lg px-3 py-2 border ${
              item.status === 'VERIFIED' ? 'bg-green-50 border-green-200' :
              item.status === 'FALSE' ? 'bg-red-50 border-red-200' : 'bg-amber-50 border-amber-200'
            }`}>
              <p className={`text-[9px] font-bold tracking-wider mb-1 ${
                item.status === 'VERIFIED' ? 'text-green-600' : item.status === 'FALSE' ? 'text-red-500' : 'text-amber-600'
              }`}>
                {item.status === 'VERIFIED' && 'CLEARED FOR USE'}
                {item.status === 'FALSE' && 'BLOCKED — CANNOT BE LINKED TO A BRIEF OR SCRIPT'}
                {item.status === 'DISPUTED' && 'USABLE WITH DISCLAIMER'}
              </p>
              {item.verificationNotes.map((n, i) => (
                <p key={i} className="text-[10px] text-slate-600 mb-1">{n}</p>
              ))}
              {item.disputeNote && (
                <p className="text-[10px] text-amber-700 italic border-l-2 border-amber-300 pl-2 mt-1">Disclaimer: {item.disputeNote}</p>
              )}
            </div>
            <p className="text-[9px] text-slate-400">
              Decided by <span className="font-semibold text-slate-600">{item.reviewer}</span> · {item.decidedAt ? formatFullDate(item.decidedAt) : ''}
              {' · '}<span className="text-slate-500">Notification sent to {item.flaggedBy} (WhatsApp + email)</span>
            </p>
          </div>
        )}

        {/* History toggle */}
        <button onClick={() => setHistoryOpen(o => !o)} className="flex items-center gap-1 text-[9px] font-semibold text-slate-400 hover:text-slate-600 transition-colors mt-2.5">
          {historyOpen ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          <History className="w-3 h-3" /> History ({item.history.length})
        </button>
        {historyOpen && (
          <div className="flex flex-col gap-1 mt-1.5 border-l-2 border-slate-200 pl-3">
            {item.history.map(h => (
              <p key={h.id} className="text-[9px] text-slate-500">
                <span className="font-semibold text-slate-700">{h.actor}</span> — {h.action}
                {h.note && <span className="text-slate-400"> · {h.note}</span>}
                <span className="text-slate-300"> · {formatFullDate(h.at)}</span>
              </p>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

/* ── Page ────────────────────────────────────────────────── */
export default function FactCheckPage() {
  const { data, isLoading: itemsLoading, error: itemsError } = useContentItems({ limit: 100 })
  const [now] = useState(() => Date.now())
  const [tab, setTab] = useState<Tab>('ALL')
  const [auditLog, setAuditLog] = useState<FCAuditEntry[]>([])
  const [auditOpen, setAuditOpen] = useState(false)
  const [overlays, setOverlays] = useState<Record<string, FCOverlay>>({})
  const factCheckMutation = useUpdateFactCheckStatus()

  useEffect(() => {
    setOverlays(loadOverlays())
    setAuditLog(loadAuditLog())
    function onUpdated() { setOverlays(loadOverlays()); setAuditLog(loadAuditLog()) }
    window.addEventListener(FACT_CHECK_UPDATED_EVENT, onUpdated)
    return () => window.removeEventListener(FACT_CHECK_UPDATED_EVENT, onUpdated)
  }, [])

  // The real queue: only items explicitly flagged (locally, or already
  // non-pending on the backend) — not all ~100 fetched items, most of
  // which are routine and were never flagged for review.
  const items = useMemo(() => {
    const apiItems = data?.items ?? []
    return apiItems
      .filter(it => isInFactCheckQueue(it, overlays))
      .map(it => mergeFCItem(it, overlays[it.id]))
  }, [data, overlays])

  const handlePickUp = (id: string) => {
    const at = Date.now()
    updateOverlay(id, cur => ({
      ...cur, reviewer: 'You', reviewStartedAt: at, localStatus: 'IN_REVIEW',
      history: [...cur.history, { id: `h-${at}`, at, actor: 'You', action: 'Picked up for review' }],
    }))
    factCheckMutation.mutate({ contentItemId: id, status: 'flagged' })
  }

  const handleAddNote = (id: string, note: string) => {
    const at = Date.now()
    updateOverlay(id, cur => ({
      ...cur, verificationNotes: [...cur.verificationNotes, note],
      history: [...cur.history, { id: `h-${at}`, at, actor: 'You', action: 'Added verification note', note }],
    }))
  }

  const handleAddLink = (id: string, link: string) => {
    const at = Date.now()
    updateOverlay(id, cur => ({
      ...cur, supportingLinks: [...cur.supportingLinks, link],
      history: [...cur.history, { id: `h-${at}`, at, actor: 'You', action: 'Attached supporting link', note: link }],
    }))
  }

  const handleDecide = (id: string, status: FCStatus, disputeNote?: string) => {
    const item = items.find(it => it.id === id)
    if (!item) return
    const at = Date.now()
    const decisionLabel =
      status === 'VERIFIED' ? 'Marked Verified' :
      status === 'FALSE' ? 'Marked False' :
      status === 'DISPUTED' ? 'Marked Disputed' : 'Sent back — needs more evidence'

    const historyAdds = [
      { id: `h-${at}`, at, actor: 'You', action: decisionLabel, note: disputeNote },
      { id: `h-${at + 1}`, at, actor: 'System (F2)', action: 'Notification sent', note: `WhatsApp + email → ${item.flaggedBy}` },
    ]
    const auditAdds: FCAuditEntry[] = [
      { id: `a-${at}`, itemId: id, itemTitle: item.title, action: decisionLabel, actor: 'You', note: disputeNote, at },
    ]

    appendAuditEntries(auditAdds)
    // The real, backend-authoritative write — every item here is a real
    // ContentItem now, so this always fires (no more "if contentItemId").
    factCheckMutation.mutate({ contentItemId: id, status: DECISION_TO_API_STATUS[status] })
    updateOverlay(id, cur => status === 'QUEUED'
      ? { ...cur, reviewer: undefined, reviewStartedAt: undefined, localStatus: undefined, history: [...cur.history, ...historyAdds] }
      : {
          ...cur, decidedAt: at, disputeNote: disputeNote ?? cur.disputeNote,
          localStatus: status === 'DISPUTED' ? 'DISPUTED' : undefined,
          history: [...cur.history, ...historyAdds],
        })
  }

  const counts: Record<Tab, number> = {
    ALL: items.length,
    QUEUED: items.filter(i => i.status === 'QUEUED').length,
    IN_REVIEW: items.filter(i => i.status === 'IN_REVIEW').length,
    VERIFIED: items.filter(i => i.status === 'VERIFIED').length,
    FALSE: items.filter(i => i.status === 'FALSE').length,
    DISPUTED: items.filter(i => i.status === 'DISPUTED').length,
  }

  const overdueCount = useMemo(() => items.filter(i => isOverdue(i, now)).length, [items, now])
  const queueTotal = queueCount(items)
  const queueIsOverdue = hasOverdue(items, now)

  const visible = tab === 'ALL' ? items : items.filter(i => i.status === tab)
  // Queue-first ordering: overdue → queued → in review → resolved
  const sorted = [...visible].sort((a, b) => {
    const rank = (i: FCItem) => isOverdue(i, now) ? 0 : i.status === 'QUEUED' ? 1 : i.status === 'IN_REVIEW' ? 2 : 3
    return rank(a) - rank(b) || b.flaggedAt - a.flaggedAt
  })

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">

      {/* Header */}
      <div className="bg-white border-b border-slate-200 px-5 py-3 flex items-center justify-between shrink-0">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-[15px] font-bold text-slate-900">Fact Check</h1>
            <span className="text-[9px] font-bold px-1.5 py-0.5 rounded border border-amber-400 text-amber-600 bg-amber-50">M01</span>
          </div>
          <p className="text-[10px] text-slate-400 mt-0.5">
            Holding queue for claims that must clear verification before use in a brief or script.
          </p>
        </div>
        <button
          onClick={() => setAuditOpen(true)}
          className="flex items-center gap-1.5 text-[11px] text-slate-600 border border-slate-300 rounded px-3 py-1.5 hover:bg-slate-50 font-medium"
        >
          <History className="w-3 h-3" /> Audit Log
          {auditLog.length > 0 && <span className="text-[9px] font-bold bg-slate-700 text-white rounded-full px-1.5">{auditLog.length}</span>}
        </button>
      </div>

      {/* Stats strip */}
      <div className="px-4 pt-3 pb-0 shrink-0">
        <div className="grid grid-cols-4 gap-3">
          {[
            { icon: <ShieldQuestion className="w-4 h-4 text-amber-500" />, val: queueTotal, label: 'In Queue (awaiting decision)', valColor: queueIsOverdue ? 'text-amber-600' : 'text-slate-900' },
            { icon: <AlertTriangle className="w-4 h-4 text-amber-500" />,   val: overdueCount, label: `Overdue >${OVERDUE_HOURS}h`, valColor: overdueCount > 0 ? 'text-amber-600' : 'text-slate-900' },
            { icon: <ShieldCheck className="w-4 h-4 text-green-500" />,    val: counts.VERIFIED, label: 'Verified — cleared for use', valColor: 'text-green-600' },
            { icon: <ShieldAlert className="w-4 h-4 text-red-500" />,      val: counts.FALSE, label: 'False — blocked', valColor: 'text-red-500' },
          ].map((s, i) => (
            <div key={i} className="bg-white border border-slate-200 rounded-xl px-4 py-3 flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-slate-100 flex items-center justify-center shrink-0">{s.icon}</div>
              <div>
                <p className={`text-[22px] font-bold leading-none ${s.valColor}`}>{s.val}</p>
                <p className="text-[9px] text-slate-400 mt-0.5">{s.label}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Tabs */}
      <div className="px-4 pt-3 shrink-0">
        <div className="flex items-center gap-1.5 flex-wrap">
          {([
            { t: 'ALL', label: 'All' }, { t: 'QUEUED', label: 'Queued' }, { t: 'IN_REVIEW', label: 'In Review' },
            { t: 'VERIFIED', label: 'Verified' }, { t: 'FALSE', label: 'False' }, { t: 'DISPUTED', label: 'Disputed' },
          ] as { t: Tab; label: string }[]).map(({ t, label }) => (
            <button key={t} onClick={() => setTab(t)}
              className={`flex items-center gap-1 text-[10px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                tab === t ? 'bg-slate-900 text-white border-slate-900' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
              }`}>
              {label}
              <span className={`text-[9px] font-bold rounded-full px-1 ${tab === t ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'}`}>{counts[t]}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Items */}
      <div className="flex-1 overflow-y-auto p-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          {itemsLoading && <div className="py-16 text-center text-slate-400 text-[12px]">Loading…</div>}
          {itemsError && <div className="py-16 text-center text-red-600 text-[12px]">{(itemsError as Error).message}</div>}
          {factCheckMutation.isError && (
            <div className="text-[11px] text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
              {(factCheckMutation.error as Error).message}
            </div>
          )}
          {!itemsLoading && !itemsError && sorted.map(item => (
            <FCCard
              key={item.id}
              item={item}
              now={now}
              onPickUp={handlePickUp}
              onAddNote={handleAddNote}
              onAddLink={handleAddLink}
              onDecide={handleDecide}
            />
          ))}
          {!itemsLoading && !itemsError && sorted.length === 0 && (
            <div className="py-16 text-center text-slate-400 text-[12px]">Nothing here.</div>
          )}
        </div>
      </div>

      {auditOpen && <AuditDrawer entries={auditLog} onClose={() => setAuditOpen(false)} />}
    </div>
  )
}
