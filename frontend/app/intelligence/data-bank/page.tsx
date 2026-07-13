'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  Search, SlidersHorizontal, X, ChevronDown, ExternalLink, Pencil,
  ArrowUpRight, Clock, Twitter, Rss, Newspaper, Youtube,
  TrendingUp, TrendingDown, Minus, Archive, History, Check,
  ShieldAlert, ShieldCheck, ShieldQuestion, XCircle, AlertTriangle, Lock,
  Plus, Trash2, RefreshCw, Sparkles, Tag as TagIcon,
} from 'lucide-react'
import {
  DATABANK_LAST_VISIT_KEY, DATABANK_TO_BRIEF_KEY,
  DATABANK_AUDIT_LOG_KEY, DATABANK_VISITED_EVENT, ARCHIVE_DAYS,
  timeAgo, formatFullDate,
  type SourceType, type Category, type Sentiment, type AuditEntry,
} from '@/lib/dataBank'
import {
  API_STATUS_TO_FC, isBlockedFromBriefApi, updateOverlay,
  type FCStatus,
} from '@/lib/factCheck'
import { TRENDS_TO_DATABANK_KEY } from '@/lib/trends'
import {
  useIntelligenceSources, useCreateIntelligenceSource, useUpdateIntelligenceSource, useDeleteIntelligenceSource,
  type IntelligenceSource, type IntelligenceSourceInput, type SourceType as BackendSourceType,
} from '@/lib/api/intelligenceSources'
import { useTriggerIngestion, isIngestible } from '@/lib/api/ingestion'
import {
  useContentItems, useOverrideContentItem, useUpdateFactCheckStatus, useClassifyContentItem,
  useUpsertContentTag,
  type ApiContentItem, type ApiSourceType, type ApiSentiment, type ContentTagInput,
} from '@/lib/api/contentItems'
import { useGenerateTrendScore } from '@/lib/api/trendScores'

/* ── Mapping between the real backend's field shapes and this page's
   existing display config (which predates the API wiring and used a
   fixed 4-value uppercase SourceType and capitalized Sentiment). `manual`
   has no adapter tile in the UI (it's not one of the 4 automated
   adapters) so it falls back to a neutral label. ── */
const API_SOURCE_TYPE_LABEL: Record<ApiSourceType, SourceType> = {
  x: 'X', rss: 'RSS', news_api: 'NewsAPI', youtube: 'YouTube', manual: 'RSS',
}
const API_SENTIMENT_LABEL: Record<ApiSentiment, 'Positive' | 'Neutral' | 'Negative'> = {
  positive: 'Positive', neutral: 'Neutral', negative: 'Negative',
}

/* ── Adapter config ──────────────────────────────────────── */
const ADAPTERS: { type: SourceType; label: string; icon: React.ReactNode; freq: string }[] = [
  { type: 'X',       label: 'X (Twitter)', icon: <Twitter className="w-3.5 h-3.5" />,   freq: 'Real-time · OAuth2' },
  { type: 'RSS',     label: 'RSS Feeds',   icon: <Rss className="w-3.5 h-3.5" />,       freq: 'Every 15 min' },
  { type: 'NewsAPI', label: 'NewsAPI',     icon: <Newspaper className="w-3.5 h-3.5" />, freq: 'Hourly' },
  { type: 'YouTube', label: 'YouTube',     icon: <Youtube className="w-3.5 h-3.5" />,   freq: 'Every 6h' },
]

const SOURCE_COLOR: Record<SourceType, string> = {
  X:       'bg-slate-900 text-white',
  RSS:     'bg-orange-500 text-white',
  NewsAPI: 'bg-blue-600 text-white',
  YouTube: 'bg-red-600 text-white',
}

const SENTIMENT_CFG: Record<Sentiment, { badge: string; icon: React.ReactNode }> = {
  Positive: { badge: 'bg-green-50 text-green-700 border-green-200', icon: <TrendingUp className="w-3 h-3" /> },
  Neutral:  { badge: 'bg-slate-50 text-slate-600 border-slate-200', icon: <Minus className="w-3 h-3" /> },
  Negative: { badge: 'bg-red-50 text-red-600 border-red-200',       icon: <TrendingDown className="w-3 h-3" /> },
}

function relevanceStyle(score: number) {
  if (score >= 70) return 'bg-green-100 text-green-700'
  if (score >= 40) return 'bg-amber-100 text-amber-700'
  return 'bg-slate-100 text-slate-500'
}

const VERIFICATION_CFG: Record<FCStatus, { label: string; icon: React.ReactNode; badge: string }> = {
  QUEUED:    { label: 'Awaiting Fact Check', icon: <ShieldQuestion className="w-3 h-3" />, badge: 'bg-slate-100 text-slate-500 border-slate-200' },
  IN_REVIEW: { label: 'In Review',           icon: <ShieldQuestion className="w-3 h-3" />, badge: 'bg-amber-50 text-amber-700 border-amber-200' },
  VERIFIED:  { label: 'Verified',            icon: <ShieldCheck className="w-3 h-3" />,    badge: 'bg-green-50 text-green-700 border-green-200' },
  FALSE:     { label: 'False',               icon: <XCircle className="w-3 h-3" />,        badge: 'bg-red-50 text-red-600 border-red-200' },
  DISPUTED:  { label: 'Disputed',            icon: <AlertTriangle className="w-3 h-3" />,  badge: 'bg-amber-50 text-amber-700 border-amber-200' },
}

const ALL_CATEGORIES: Category[] = ['Politics', 'Economy', 'Health', 'Environment', 'Technology', 'Sports', 'Civic', 'Foreign']
const RELEVANCE_THRESHOLDS = [0, 50, 70, 90]
const DATE_RANGES: { key: string; label: string; ms: number | null }[] = [
  { key: 'today', label: 'Today',    ms: 24 * 60 * 60 * 1000 },
  { key: '7d',    label: '7 days',   ms: 7 * 24 * 60 * 60 * 1000 },
  { key: '30d',   label: '30 days',  ms: 30 * 24 * 60 * 60 * 1000 },
  { key: 'all',   label: 'All time', ms: null },
]

/* ── Override popover ───────────────────────────────────── */
function OverridePopover({
  item, onClose, onSave,
}: {
  item: ApiContentItem
  onClose: () => void
  onSave: (category: Category, relevanceScore: number) => void
}) {
  const [category, setCategory] = useState<Category>((item.category as Category) ?? ALL_CATEGORIES[0])
  const [relevance, setRelevance] = useState(item.relevance_score ?? 0)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      style={{ backgroundColor: 'rgba(15,23,42,0.5)' }}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}
    >
      <div className="bg-white rounded-xl shadow-2xl w-[380px] overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <div>
            <p className="text-[12px] font-semibold text-slate-900">Manual Override</p>
            <p className="text-[9px] text-slate-400">Logged to F5 audit on save</p>
          </div>
          <button onClick={onClose} className="w-6 h-6 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-3.5 h-3.5 text-slate-400" />
          </button>
        </div>
        <div className="px-4 py-4 flex flex-col gap-3">
          <p className="text-[10px] text-slate-500 leading-snug line-clamp-2">{item.title}</p>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">CATEGORY</label>
            <select
              value={category}
              onChange={e => setCategory(e.target.value as Category)}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 bg-white focus:outline-none focus:border-amber-500"
            >
              {ALL_CATEGORIES.map(c => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">RELEVANCE SCORE (0–100)</label>
            <input
              type="number" min={0} max={100}
              value={relevance}
              onChange={e => setRelevance(Math.max(0, Math.min(100, Number(e.target.value) || 0)))}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500"
            />
          </div>
        </div>
        <div className="flex items-center justify-end gap-2 px-4 py-3 border-t border-slate-100 bg-slate-50">
          <button onClick={onClose} className="text-[11px] text-slate-500 hover:text-slate-700 px-3 py-1.5">Cancel</button>
          <button
            onClick={() => onSave(category, relevance)}
            className="flex items-center gap-1.5 text-[11px] font-semibold text-white rounded-lg px-3.5 py-1.5 hover:opacity-90"
            style={{ backgroundColor: '#723d46' }}
          >
            <Check className="w-3.5 h-3.5" /> Save Override
          </button>
        </div>
      </div>
    </div>
  )
}

/* ── Audit drawer ────────────────────────────────────────── */
function AuditDrawer({ entries, onClose }: { entries: AuditEntry[]; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex justify-end" style={{ backgroundColor: 'rgba(15,23,42,0.4)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white w-[420px] h-full shadow-2xl flex flex-col">
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200 shrink-0">
          <div>
            <h2 className="text-[13px] font-bold text-slate-900">F5 Audit Log</h2>
            <p className="text-[9px] text-slate-400">Manual tag edits and relevance overrides</p>
          </div>
          <button onClick={onClose} className="w-7 h-7 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-4 h-4 text-slate-400" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-4 flex flex-col gap-2.5">
          {entries.length === 0 && (
            <p className="text-[11px] text-slate-400 text-center py-12">No manual overrides recorded yet.</p>
          )}
          {entries.slice().reverse().map(e => (
            <div key={e.id} className="border border-slate-200 rounded-lg px-3 py-2.5">
              <p className="text-[11px] font-semibold text-slate-800 leading-snug mb-1 line-clamp-2">{e.itemTitle}</p>
              <p className="text-[10px] text-slate-500">
                <span className="font-semibold text-slate-600">{e.field === 'category' ? 'Category' : 'Relevance score'}</span>
                {' '}changed <span className="line-through text-slate-400">{e.oldValue}</span> → <span className="font-semibold text-slate-700">{e.newValue}</span>
              </p>
              <p className="text-[9px] text-slate-400 mt-1">{e.actor} · {formatFullDate(e.at)}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

/* ── Add / Edit Source modal ─────────────────────────────── */
const SOURCE_TYPE_OPTIONS: BackendSourceType[] = ['rss', 'news_api', 'x', 'youtube', 'manual']
const SOURCE_TYPE_LABEL: Record<BackendSourceType, string> = {
  rss: 'RSS', news_api: 'NewsAPI', x: 'X (Twitter)', youtube: 'YouTube', manual: 'Manual',
}
// YouTube has no ingestion adapter built yet; manual sources aren't fetched
// automatically either — both still creatable (for later), just flagged here.
const NOT_YET_INGESTIBLE: BackendSourceType[] = ['youtube', 'manual']

function urlFieldLabel(type: BackendSourceType): string {
  if (type === 'rss') return 'Feed URL'
  if (type === 'news_api') return 'Search Query'
  if (type === 'x') return 'Search Query (e.g. from:handle or a keyword)'
  return 'URL / Reference (optional)'
}

function SourceModal({
  mode, initial, onClose, onSave, saving, error,
}: {
  mode: 'new' | 'edit'
  initial?: IntelligenceSource
  onClose: () => void
  onSave: (input: IntelligenceSourceInput) => void
  saving: boolean
  error?: string
}) {
  const [form, setForm] = useState<IntelligenceSourceInput>(initial ? {
    name: initial.name, type: initial.type, url: initial.url ?? '',
    language: initial.language, region: initial.region,
    reliability_grade: initial.reliability_grade, active: initial.active,
  } : { name: '', type: 'rss', url: '', language: 'en', region: 'India', reliability_grade: 'A', active: true })

  const isValid = form.name.trim() && form.language.trim() && form.region.trim() && form.reliability_grade.trim()

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ backgroundColor: 'rgba(15,23,42,0.5)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white rounded-xl shadow-2xl w-[420px] overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <p className="text-[13px] font-semibold text-slate-900">{mode === 'edit' ? 'Edit Source' : 'Add Intelligence Source'}</p>
          <button onClick={onClose} className="w-6 h-6 flex items-center justify-center rounded hover:bg-slate-100">
            <X className="w-3.5 h-3.5 text-slate-400" />
          </button>
        </div>
        <div className="px-4 py-4 flex flex-col gap-3 max-h-[70vh] overflow-y-auto">
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">NAME</label>
            <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
              placeholder="e.g. BBC World News RSS"
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">TYPE</label>
            <select value={form.type} onChange={e => setForm(f => ({ ...f, type: e.target.value as BackendSourceType }))}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 bg-white focus:outline-none focus:border-amber-500">
              {SOURCE_TYPE_OPTIONS.map(t => <option key={t} value={t}>{SOURCE_TYPE_LABEL[t]}</option>)}
            </select>
            {NOT_YET_INGESTIBLE.includes(form.type) && (
              <p className="text-[9px] text-amber-600">Note: no automatic fetch adapter exists yet for this type.</p>
            )}
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">{urlFieldLabel(form.type).toUpperCase()}</label>
            <input value={form.url ?? ''} onChange={e => setForm(f => ({ ...f, url: e.target.value }))}
              placeholder={form.type === 'rss' ? 'https://example.com/rss.xml' : form.type === 'news_api' ? 'e.g. cricket' : ''}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-[9px] font-semibold text-slate-400 tracking-wider">LANGUAGE</label>
              <input value={form.language} onChange={e => setForm(f => ({ ...f, language: e.target.value }))}
                className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[9px] font-semibold text-slate-400 tracking-wider">REGION</label>
              <input value={form.region} onChange={e => setForm(f => ({ ...f, region: e.target.value }))}
                className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            </div>
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">RELIABILITY GRADE</label>
            <select value={form.reliability_grade} onChange={e => setForm(f => ({ ...f, reliability_grade: e.target.value }))}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 bg-white focus:outline-none focus:border-amber-500">
              {['A', 'B', 'C', 'D'].map(g => <option key={g} value={g}>{g}</option>)}
            </select>
          </div>
          <label className="flex items-center gap-2 cursor-pointer mt-1">
            <input type="checkbox" checked={form.active ?? true} onChange={e => setForm(f => ({ ...f, active: e.target.checked }))} className="w-3.5 h-3.5" />
            <span className="text-[11px] text-slate-600">Active</span>
          </label>
          {error && <p className="text-[10px] text-red-600 bg-red-50 border border-red-200 rounded px-2 py-1.5">{error}</p>}
        </div>
        <div className="flex items-center justify-end gap-2 px-4 py-3 border-t border-slate-100 bg-slate-50">
          <button onClick={onClose} className="text-[11px] text-slate-500 hover:text-slate-700 px-3 py-1.5">Cancel</button>
          <button
            onClick={() => onSave(form)}
            disabled={!isValid || saving}
            className={`flex items-center gap-1.5 text-[11px] font-semibold rounded-lg px-3.5 py-1.5 transition-colors ${
              isValid && !saving ? 'text-white hover:opacity-90' : 'bg-slate-200 text-slate-400 cursor-not-allowed'
            }`}
            style={isValid && !saving ? { backgroundColor: '#723d46' } : {}}
          >
            {saving ? 'Saving…' : mode === 'edit' ? 'Save Changes' : 'Add Source'}
          </button>
        </div>
      </div>
    </div>
  )
}

/* ── Tag modal (M02 topic tagging — deterministic, no AI/billing needed) ── */
function TagModal({
  item, onClose, onSave, saving, error,
}: {
  item: ApiContentItem
  onClose: () => void
  onSave: (input: ContentTagInput) => void
  saving: boolean
  error?: string
}) {
  const [topic, setTopic] = useState('')
  const [category, setCategory] = useState(item.category ?? ALL_CATEGORIES[0])
  const [keywordsText, setKeywordsText] = useState((item.keywords ?? []).join(', '))
  const [sentiment, setSentiment] = useState<ApiSentiment>(item.sentiment ?? 'neutral')
  const [targetAudience, setTargetAudience] = useState('general')
  const [complexity, setComplexity] = useState('medium')
  const [evergreenScore, setEvergreenScore] = useState(5)
  const [suitabilityScore, setSuitabilityScore] = useState(50)

  const keywords = keywordsText.split(',').map(k => k.trim()).filter(Boolean)
  const isValid = topic.trim() && category.trim() && keywords.length >= 5 && targetAudience.trim() && complexity.trim()

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ backgroundColor: 'rgba(15,23,42,0.5)' }} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="bg-white rounded-xl shadow-2xl w-[440px] overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <div>
            <p className="text-[13px] font-semibold text-slate-900 flex items-center gap-1.5"><TagIcon className="w-3.5 h-3.5" /> Tag Item</p>
            <p className="text-[9px] text-slate-400 mt-0.5">Required before this item can get a Trend Score. No AI call — deterministic.</p>
          </div>
          <button onClick={onClose} className="w-6 h-6 flex items-center justify-center rounded hover:bg-slate-100 shrink-0">
            <X className="w-3.5 h-3.5 text-slate-400" />
          </button>
        </div>
        <div className="px-4 py-4 flex flex-col gap-3 max-h-[70vh] overflow-y-auto">
          <p className="text-[10px] text-slate-500 leading-snug line-clamp-2 bg-slate-50 border border-slate-200 rounded px-2 py-1.5">{item.title ?? item.body.slice(0, 80)}</p>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">TOPIC (required)</label>
            <input value={topic} onChange={e => setTopic(e.target.value)} placeholder="e.g. Technology News"
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">CATEGORY</label>
            <select value={category} onChange={e => setCategory(e.target.value)}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 bg-white focus:outline-none focus:border-amber-500">
              {ALL_CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">KEYWORDS (comma-separated, min 5)</label>
            <input value={keywordsText} onChange={e => setKeywordsText(e.target.value)} placeholder="ai, tech, gadgets, innovation, news"
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            <span className="text-[9px] text-slate-400">{keywords.length} keyword{keywords.length !== 1 ? 's' : ''} {keywords.length < 5 && '(need at least 5)'}</span>
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[9px] font-semibold text-slate-400 tracking-wider">SENTIMENT</label>
            <select value={sentiment} onChange={e => setSentiment(e.target.value as ApiSentiment)}
              className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 bg-white focus:outline-none focus:border-amber-500">
              {(['positive', 'neutral', 'negative'] as ApiSentiment[]).map(s => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-[9px] font-semibold text-slate-400 tracking-wider">TARGET AUDIENCE</label>
              <input value={targetAudience} onChange={e => setTargetAudience(e.target.value)}
                className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[9px] font-semibold text-slate-400 tracking-wider">COMPLEXITY</label>
              <input value={complexity} onChange={e => setComplexity(e.target.value)}
                className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div className="flex flex-col gap-1">
              <label className="text-[9px] font-semibold text-slate-400 tracking-wider">EVERGREEN (1-10)</label>
              <input type="number" min={1} max={10} value={evergreenScore} onChange={e => setEvergreenScore(Math.max(1, Math.min(10, Number(e.target.value) || 1)))}
                className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[9px] font-semibold text-slate-400 tracking-wider">SHOW SUITABILITY (0-100)</label>
              <input type="number" min={0} max={100} value={suitabilityScore} onChange={e => setSuitabilityScore(Math.max(0, Math.min(100, Number(e.target.value) || 0)))}
                className="h-8 border border-slate-200 rounded-lg px-2.5 text-[12px] text-slate-800 focus:outline-none focus:border-amber-500" />
            </div>
          </div>
          {error && <p className="text-[10px] text-red-600 bg-red-50 border border-red-200 rounded px-2 py-1.5">{error}</p>}
        </div>
        <div className="flex items-center justify-end gap-2 px-4 py-3 border-t border-slate-100 bg-slate-50">
          <button onClick={onClose} className="text-[11px] text-slate-500 hover:text-slate-700 px-3 py-1.5">Cancel</button>
          <button
            onClick={() => onSave({
              topic: topic.trim(), category, keywords, sentiment,
              target_audience: targetAudience.trim(), complexity: complexity.trim(),
              evergreen_score: evergreenScore, show_suitability_score: suitabilityScore,
            })}
            disabled={!isValid || saving}
            className={`flex items-center gap-1.5 text-[11px] font-semibold rounded-lg px-3.5 py-1.5 transition-colors ${
              isValid && !saving ? 'text-white hover:opacity-90' : 'bg-slate-200 text-slate-400 cursor-not-allowed'
            }`}
            style={isValid && !saving ? { backgroundColor: '#723d46' } : {}}
          >
            {saving ? 'Saving…' : 'Save Tag'}
          </button>
        </div>
      </div>
    </div>
  )
}

function publishedAtMs(item: ApiContentItem): number {
  return new Date(item.published_at).getTime()
}
function ingestedAtMs(item: ApiContentItem): number {
  return new Date(item.ingested_at).getTime()
}
function isItemArchived(item: ApiContentItem, at: number): boolean {
  return at - publishedAtMs(item) > ARCHIVE_DAYS * 24 * 60 * 60 * 1000
}

/* ── Main page ───────────────────────────────────────────── */
export default function DataBankPage() {
  const router = useRouter()
  const { data, isLoading: itemsLoading, error: itemsError } = useContentItems({ limit: 100, mix_sources: true })
  const items = useMemo(() => data?.items ?? [], [data])
  const overrideMutation = useOverrideContentItem()
  const factCheckMutation = useUpdateFactCheckStatus()
  const classifyMutation = useClassifyContentItem()
  const [classifyingId, setClassifyingId] = useState<string | null>(null)
  const [classifyError, setClassifyError] = useState<Record<string, string>>({})
  const tagMutation = useUpsertContentTag()
  const [tagItem, setTagItem] = useState<ApiContentItem | null>(null)
  const [tagModalError, setTagModalError] = useState<string | undefined>()
  const trendScoreMutation = useGenerateTrendScore()
  const [scoringId, setScoringId] = useState<string | null>(null)
  const [scoreFeedback, setScoreFeedback] = useState<Record<string, string>>({})
  const [now] = useState(() => Date.now())
  const { data: registeredSources, isLoading: sourcesLoading, error: sourcesError } = useIntelligenceSources()
  const createSourceMutation = useCreateIntelligenceSource()
  const updateSourceMutation = useUpdateIntelligenceSource()
  const deleteSourceMutation = useDeleteIntelligenceSource()
  const ingestMutation = useTriggerIngestion()
  const [sourceModal, setSourceModal] = useState<{ mode: 'new' } | { mode: 'edit'; source: IntelligenceSource } | null>(null)
  const [sourceModalError, setSourceModalError] = useState<string | undefined>()
  const [fetchFeedback, setFetchFeedback] = useState<Record<string, string>>({})

  const handleSaveSource = async (input: IntelligenceSourceInput) => {
    setSourceModalError(undefined)
    try {
      if (sourceModal?.mode === 'edit') {
        await updateSourceMutation.mutateAsync({ sourceId: sourceModal.source.id, ...input })
      } else {
        await createSourceMutation.mutateAsync(input)
      }
      setSourceModal(null)
    } catch (e) {
      setSourceModalError(e instanceof Error ? e.message : 'Failed to save source')
    }
  }

  const handleDeleteSource = (source: IntelligenceSource) => {
    deleteSourceMutation.mutate(source.id)
  }

  const handleFetchNow = (source: IntelligenceSource) => {
    setFetchFeedback(f => ({ ...f, [source.id]: 'Fetching…' }))
    ingestMutation.mutate(
      { sourceId: source.id, sourceType: source.type },
      {
        onSuccess: (result) => setFetchFeedback(f => ({ ...f, [source.id]: `+${result.created} new items` })),
        onError: (e) => setFetchFeedback(f => ({ ...f, [source.id]: e instanceof Error ? e.message : 'Failed' })),
      }
    )
  }

  const [keyword, setKeyword] = useState('')
  const [sourceType, setSourceType] = useState<SourceType | 'All'>('All')
  const [category, setCategory] = useState<Category | 'All'>('All')
  const [sentiment, setSentiment] = useState<Sentiment | 'All'>('All')
  const [relevanceMin, setRelevanceMin] = useState(0)
  const [dateRange, setDateRange] = useState('all')
  const [activeTag, setActiveTag] = useState<string | null>(null)
  const [showArchived, setShowArchived] = useState(false)
  const [filterOpen, setFilterOpen] = useState(false)

  const [overrideItem, setOverrideItem] = useState<ApiContentItem | null>(null)
  const [auditLog, setAuditLog] = useState<AuditEntry[]>([])
  const [auditOpen, setAuditOpen] = useState(false)
  const [newSinceLastVisit, setNewSinceLastVisit] = useState(0)
  const [topicFilter, setTopicFilter] = useState<{ name: string; ids: Set<string> } | null>(null)
  const previousVisitRef = useRef(0)

  // Compute the badge count against the *previous* visit timestamp, then reset it —
  // done in an effect (not render) so server/client markup matches before hydration.
  useEffect(() => {
    try {
      const storedAudit: AuditEntry[] = JSON.parse(localStorage.getItem(DATABANK_AUDIT_LOG_KEY) ?? '[]')
      setAuditLog(storedAudit)
    } catch {
      // ignore parse errors
    }
    previousVisitRef.current = Number(localStorage.getItem(DATABANK_LAST_VISIT_KEY) ?? '0')
    localStorage.setItem(DATABANK_LAST_VISIT_KEY, String(Date.now()))
    window.dispatchEvent(new Event(DATABANK_VISITED_EVENT))

    // Pick up a "view constituent items" hand-off from a Trends topic card.
    try {
      const raw = localStorage.getItem(TRENDS_TO_DATABANK_KEY)
      if (raw) {
        const { topicName, contentItemIds } = JSON.parse(raw)
        setTopicFilter({ name: topicName, ids: new Set(contentItemIds) })
        localStorage.removeItem(TRENDS_TO_DATABANK_KEY)
      }
    } catch {
      // ignore parse errors
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Items load asynchronously, so the "new since last visit" count is
  // computed once they arrive, against the visit timestamp captured above.
  useEffect(() => {
    if (items.length === 0) return
    setNewSinceLastVisit(items.filter(i => ingestedAtMs(i) > previousVisitRef.current).length)
  }, [items])

  const handleFlagForFactCheck = (item: ApiContentItem) => {
    if (item.fact_check_status !== 'pending') return
    const at = Date.now()
    // Decorative-only fields (flagReason/flaggedBy/history) have no backend
    // model, so they're recorded in the local overlay for display on the
    // Fact Check page. The status itself is the real, backend-authoritative
    // write — that's what handleCreateBrief's gate actually reads.
    updateOverlay(item.id, cur => ({
      ...cur, flagReason: 'Manually flagged', flaggedBy: 'You', flaggedAt: at,
      history: [...cur.history, { id: `h-${at}`, at, actor: 'You', action: 'Flagged', note: 'Flagged from Data Bank' }],
    }))
    factCheckMutation.mutate({ contentItemId: item.id, status: 'flagged' })
  }

  const handleClassify = (item: ApiContentItem) => {
    setClassifyingId(item.id)
    setClassifyError(e => { const next = { ...e }; delete next[item.id]; return next })
    classifyMutation.mutate(item.id, {
      onSettled: () => setClassifyingId(null),
      onError: (err) => setClassifyError(e => ({ ...e, [item.id]: err instanceof Error ? err.message : 'Classification failed' })),
    })
  }

  const handleSaveTag = async (input: ContentTagInput) => {
    if (!tagItem) return
    setTagModalError(undefined)
    try {
      await tagMutation.mutateAsync({ contentItemId: tagItem.id, ...input })
      setTagItem(null)
    } catch (e) {
      setTagModalError(e instanceof Error ? e.message : 'Failed to save tag')
    }
  }

  const handleGenerateScore = (item: ApiContentItem) => {
    setScoringId(item.id)
    trendScoreMutation.mutate(item.id, {
      onSuccess: (score: unknown) => {
        const composite = (score as { composite_score: number }).composite_score
        setScoreFeedback(f => ({ ...f, [item.id]: `Score: ${composite}` }))
      },
      onError: (err) => setScoreFeedback(f => ({ ...f, [item.id]: err instanceof Error ? err.message : 'Failed' })),
      onSettled: () => setScoringId(null),
    })
  }

  const topTags = useMemo(() => {
    const freq = new Map<string, number>()
    items.forEach(i => (i.keywords ?? []).forEach(k => freq.set(k, (freq.get(k) ?? 0) + 1)))
    return Array.from(freq.entries()).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k]) => k)
  }, [items])

  const filtered = items.filter(item => {
    if (topicFilter && !topicFilter.ids.has(item.id)) return false
    const archived = isItemArchived(item, now)
    if (archived && !showArchived) return false
    if (!archived && showArchived) return false
    if (sourceType !== 'All' && (!item.source_type || API_SOURCE_TYPE_LABEL[item.source_type] !== sourceType)) return false
    if (category !== 'All' && item.category !== category) return false
    if (sentiment !== 'All' && (!item.sentiment || API_SENTIMENT_LABEL[item.sentiment] !== sentiment)) return false
    if ((item.relevance_score ?? 0) < relevanceMin) return false
    if (activeTag && !(item.keywords ?? []).includes(activeTag)) return false
    if (dateRange !== 'all') {
      const range = DATE_RANGES.find(r => r.key === dateRange)
      if (range?.ms && now - publishedAtMs(item) > range.ms) return false
    }
    if (keyword.trim()) {
      const q = keyword.trim().toLowerCase()
      const hay = `${item.title ?? ''} ${item.body} ${(item.keywords ?? []).join(' ')} ${item.source_name ?? ''}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })

  const activeFilterCount =
    (sourceType !== 'All' ? 1 : 0) + (category !== 'All' ? 1 : 0) + (sentiment !== 'All' ? 1 : 0) +
    (relevanceMin > 0 ? 1 : 0) + (dateRange !== 'all' ? 1 : 0) + (activeTag ? 1 : 0)

  const clearFilters = () => {
    setSourceType('All'); setCategory('All'); setSentiment('All')
    setRelevanceMin(0); setDateRange('all'); setActiveTag(null)
  }

  const classifiedItems = items.filter(i => i.relevance_score !== null)
  const avgRelevance = classifiedItems.length
    ? Math.round(classifiedItems.reduce((s, i) => s + (i.relevance_score ?? 0), 0) / classifiedItems.length)
    : 0
  const archivedCount = items.filter(i => isItemArchived(i, now)).length

  const handleCreateBrief = (item: ApiContentItem) => {
    if (isBlockedFromBriefApi(item.fact_check_status)) return
    try {
      localStorage.setItem(DATABANK_TO_BRIEF_KEY, JSON.stringify({
        id: item.id, title: item.title ?? item.body.slice(0, 80), category: item.category,
        sentiment: item.sentiment ? API_SENTIMENT_LABEL[item.sentiment] : undefined,
        relevanceScore: item.relevance_score ?? undefined,
        sourceType: item.source_type ? API_SOURCE_TYPE_LABEL[item.source_type] : undefined,
        source: item.source_name, sourceUrl: item.source_url,
        factCheckStatus: item.fact_check_status === 'verified' ? 'VERIFIED' : undefined,
      }))
    } catch {
      // ignore storage errors
    }
    router.push('/content/briefs?fromDataBank=1')
  }

  const handleOverrideSave = async (category: Category, relevanceScore: number) => {
    if (!overrideItem) return
    const entries: AuditEntry[] = []
    const itemTitle = overrideItem.title ?? overrideItem.body.slice(0, 80)
    if (category !== overrideItem.category) {
      entries.push({
        id: `aud-${Date.now()}-cat`, itemId: overrideItem.id, itemTitle,
        field: 'category', oldValue: overrideItem.category ?? '(uncategorized)', newValue: category,
        actor: 'You', at: Date.now(),
      })
    }
    if (relevanceScore !== overrideItem.relevance_score) {
      entries.push({
        id: `aud-${Date.now()}-rel`, itemId: overrideItem.id, itemTitle,
        field: 'relevanceScore', oldValue: String(overrideItem.relevance_score ?? '(none)'), newValue: String(relevanceScore),
        actor: 'You', at: Date.now(),
      })
    }
    // The backend is the source of truth and F5-audits the change itself;
    // this client-side log is a same-session convenience view only — there's
    // no GET endpoint yet to read audit history back from the server.
    if (entries.length > 0) {
      const updatedLog = [...auditLog, ...entries]
      setAuditLog(updatedLog)
      try {
        localStorage.setItem(DATABANK_AUDIT_LOG_KEY, JSON.stringify(updatedLog))
      } catch {
        // ignore storage errors
      }
    }
    try {
      await overrideMutation.mutateAsync({ contentItemId: overrideItem.id, category, relevance_score: relevanceScore })
    } catch {
      // best-effort: the override mutation surfaces no inline error UI yet: revisit if this proves confusing in practice.
    }
    setOverrideItem(null)
  }

  return (
    <div className="h-full overflow-y-auto bg-white">

      {/* ── Header ── */}
      <div className="px-6 pt-5 pb-4 border-b border-slate-200">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5 flex-wrap">
              <h1 className="text-[20px] font-bold text-slate-900 leading-tight">Content Data Bank</h1>
              <span className="text-[9px] font-bold px-1.5 py-0.5 rounded border border-amber-400 text-amber-600 bg-amber-50">M02</span>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed max-w-2xl">
              Every item ingested by the M01 adapters is normalised, auto-classified by <code className="text-[10px] bg-slate-100 px-1 rounded">sip.content_classify_v1</code>,
              deduplicated by URL hash, and stored here for {ARCHIVE_DAYS}+ days before archival. Pick an item and create a show brief directly from it.
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => setAuditOpen(true)}
              className="flex items-center gap-1.5 text-[11px] text-slate-600 border border-slate-300 rounded px-3 py-1.5 hover:bg-slate-50 font-medium"
            >
              <History className="w-3 h-3" /> Audit Log
              {auditLog.length > 0 && (
                <span className="text-[9px] font-bold bg-slate-700 text-white rounded-full px-1.5">{auditLog.length}</span>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* ── Adapter status strip ── */}
      <div className="px-6 py-4 border-b border-slate-100">
        <p className="text-[9px] font-bold text-slate-400 tracking-widest mb-2">SOURCE ADAPTERS · RUNNING CONTINUOUSLY</p>
        <div className="grid grid-cols-4 gap-3">
          {ADAPTERS.map(a => {
            const count = items.filter(i => i.source_type && API_SOURCE_TYPE_LABEL[i.source_type] === a.type).length
            return (
              <div key={a.type} className="border border-slate-200 rounded-lg px-3.5 py-3 flex items-center gap-3">
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${SOURCE_COLOR[a.type]}`}>
                  {a.icon}
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <p className="text-[11px] font-semibold text-slate-800 truncate">{a.label}</p>
                    <span className="live-dot w-1.5 h-1.5 rounded-full bg-green-500 shrink-0" />
                  </div>
                  <p className="text-[9px] text-slate-400">{a.freq} · {count} items</p>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* ── Registered sources (live from IntelligenceSource registry, F5-audited) ── */}
      <div className="px-6 py-4 border-b border-slate-100">
        <div className="flex items-center justify-between mb-2">
          <p className="text-[9px] font-bold text-slate-400 tracking-widest">REGISTERED SOURCES · LIVE FROM BACKEND</p>
          <button
            onClick={() => { setSourceModalError(undefined); setSourceModal({ mode: 'new' }) }}
            className="flex items-center gap-1 text-[10px] font-semibold text-white rounded px-2.5 py-1 hover:opacity-90"
            style={{ backgroundColor: '#723d46' }}
          >
            <Plus className="w-3 h-3" /> Add Source
          </button>
        </div>
        {sourcesLoading && <p className="text-[11px] text-slate-400">Loading registered sources…</p>}
        {sourcesError && (
          <p className="text-[11px] text-red-600">
            Couldn&apos;t load registered sources: {sourcesError instanceof Error ? sourcesError.message : 'unknown error'}
          </p>
        )}
        {registeredSources && (
          <div className="flex flex-wrap gap-2">
            {registeredSources.length === 0 && (
              <p className="text-[11px] text-slate-400">No sources registered yet.</p>
            )}
            {registeredSources.map((s: IntelligenceSource) => (
              <div
                key={s.id}
                className="flex items-center gap-1.5 border border-slate-200 rounded-full pl-2.5 pr-1.5 py-1 text-[10px] text-slate-600"
              >
                <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${s.active ? 'bg-green-500' : 'bg-slate-300'}`} />
                <span className="font-medium">{s.name}</span>
                <span className="text-slate-400">{s.type} · {s.region}</span>
                {fetchFeedback[s.id] && <span className="text-[9px] text-indigo-600 font-semibold">{fetchFeedback[s.id]}</span>}
                {isIngestible(s.type) && (
                  <button
                    onClick={() => handleFetchNow(s)}
                    disabled={ingestMutation.isPending}
                    title="Fetch new items now"
                    className="w-5 h-5 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-400 hover:text-slate-700 shrink-0"
                  >
                    <RefreshCw className="w-3 h-3" />
                  </button>
                )}
                <button
                  onClick={() => { setSourceModalError(undefined); setSourceModal({ mode: 'edit', source: s }) }}
                  title="Edit source"
                  className="w-5 h-5 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-400 hover:text-slate-700 shrink-0"
                >
                  <Pencil className="w-3 h-3" />
                </button>
                <button
                  onClick={() => handleDeleteSource(s)}
                  title="Delete source"
                  className="w-5 h-5 flex items-center justify-center rounded-full hover:bg-red-50 text-slate-400 hover:text-red-500 shrink-0"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ── Stats ── */}
      <div className="px-6 py-4 border-b border-slate-100">
        <div className="grid grid-cols-4 border border-slate-200 rounded-lg overflow-hidden divide-x divide-slate-200">
          {[
            { label: 'TOTAL ITEMS',           value: items.length,         color: 'text-slate-900', sub: 'in data bank' },
            { label: 'NEW SINCE LAST VISIT',  value: newSinceLastVisit,    color: 'text-amber-500', sub: 'resets on visit' },
            { label: 'AVG RELEVANCE SCORE',   value: avgRelevance,         color: 'text-blue-600',  sub: 'of 100' },
            { label: 'ARCHIVED (90+ DAYS)',   value: archivedCount,        color: 'text-slate-400', sub: 'retained, not deleted' },
          ].map((s, i) => (
            <div key={i} className="px-5 py-4 bg-white">
              <p className="text-[9px] font-semibold text-slate-400 tracking-widest mb-3">{s.label}</p>
              <p className={`text-[28px] font-bold leading-none mb-2 ${s.color}`}>{s.value}</p>
              <p className="text-[10px] text-slate-400">{s.sub}</p>
            </div>
          ))}
        </div>
      </div>

      {/* ── Topic filter banner (from Trends "view items" hand-off) ── */}
      {topicFilter && (
        <div className="mx-6 mt-4 flex items-center gap-2 bg-indigo-50 border border-indigo-200 rounded-lg px-3 py-2">
          <TrendingUp className="w-3.5 h-3.5 text-indigo-500 shrink-0" />
          <p className="text-[11px] text-indigo-700 flex-1">
            Showing {topicFilter.ids.size} item{topicFilter.ids.size !== 1 ? 's' : ''} for trend topic{' '}
            <span className="font-semibold">{topicFilter.name}</span>
          </p>
          <button onClick={() => setTopicFilter(null)} className="text-[10px] font-semibold text-indigo-600 hover:text-indigo-800">
            Clear filter ×
          </button>
        </div>
      )}

      {/* ── Filters ── */}
      <div className="px-6 pt-4 flex flex-col gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
            <input
              value={keyword}
              onChange={e => setKeyword(e.target.value)}
              placeholder="Search by keyword, tag, or source…"
              className="w-full h-8 pl-8 pr-3 border border-slate-200 rounded-lg text-[12px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500/30"
            />
          </div>

          <div className="relative">
            <button
              onClick={() => setFilterOpen(o => !o)}
              className={`flex items-center gap-1.5 text-[11px] font-semibold rounded-lg px-3 h-8 border transition-colors ${
                filterOpen || activeFilterCount > 0 ? 'bg-slate-900 text-white border-slate-900' : 'text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" /> Filters
              {activeFilterCount > 0 && (
                <span className="w-4 h-4 flex items-center justify-center text-[8px] font-bold rounded-full bg-amber-400 text-white">{activeFilterCount}</span>
              )}
              <ChevronDown className="w-3.5 h-3.5" />
            </button>

            {filterOpen && (
              <div className="absolute top-[calc(100%+6px)] right-0 z-40 bg-white border border-slate-200 rounded-xl shadow-xl p-4 flex flex-col gap-4 w-[420px]">
                <div className="flex flex-col gap-2">
                  <span className="text-[9px] font-bold text-slate-400 tracking-wider">SOURCE TYPE</span>
                  <div className="flex items-center gap-1 flex-wrap">
                    {(['All', 'X', 'RSS', 'NewsAPI', 'YouTube'] as (SourceType | 'All')[]).map(s => (
                      <button key={s} onClick={() => setSourceType(s)}
                        className={`text-[9px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                          sourceType === s ? 'bg-blue-600 text-white border-blue-600' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                        }`}>
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex flex-col gap-2">
                  <span className="text-[9px] font-bold text-slate-400 tracking-wider">CATEGORY</span>
                  <div className="flex items-center gap-1 flex-wrap">
                    {(['All', ...ALL_CATEGORIES] as (Category | 'All')[]).map(c => (
                      <button key={c} onClick={() => setCategory(c)}
                        className={`text-[9px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                          category === c ? 'bg-amber-500 text-white border-amber-500' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                        }`}>
                        {c}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex flex-col gap-2">
                  <span className="text-[9px] font-bold text-slate-400 tracking-wider">SENTIMENT</span>
                  <div className="flex items-center gap-1">
                    {(['All', 'Positive', 'Neutral', 'Negative'] as (Sentiment | 'All')[]).map(s => (
                      <button key={s} onClick={() => setSentiment(s)}
                        className={`text-[9px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                          sentiment === s ? 'bg-slate-800 text-white border-slate-800' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                        }`}>
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex flex-col gap-2">
                  <span className="text-[9px] font-bold text-slate-400 tracking-wider">MIN RELEVANCE SCORE</span>
                  <div className="flex items-center gap-1">
                    {RELEVANCE_THRESHOLDS.map(t => (
                      <button key={t} onClick={() => setRelevanceMin(t)}
                        className={`text-[9px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                          relevanceMin === t ? 'bg-green-600 text-white border-green-600' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                        }`}>
                        {t === 0 ? 'Any' : `${t}+`}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex flex-col gap-2">
                  <span className="text-[9px] font-bold text-slate-400 tracking-wider">PUBLISHED DATE RANGE</span>
                  <div className="flex items-center gap-1">
                    {DATE_RANGES.map(r => (
                      <button key={r.key} onClick={() => setDateRange(r.key)}
                        className={`text-[9px] font-semibold px-2.5 py-1 rounded-full border transition-colors ${
                          dateRange === r.key ? 'bg-indigo-600 text-white border-indigo-600' : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                        }`}>
                        {r.label}
                      </button>
                    ))}
                  </div>
                </div>

                {activeFilterCount > 0 && (
                  <>
                    <div className="h-px bg-slate-100" />
                    <button onClick={clearFilters} className="text-[9px] font-semibold text-slate-400 hover:text-slate-700 text-left">
                      Clear all filters ×
                    </button>
                  </>
                )}
              </div>
            )}
          </div>

          <button
            onClick={() => setShowArchived(a => !a)}
            className={`flex items-center gap-1.5 text-[11px] font-semibold rounded-lg px-3 h-8 border transition-colors ${
              showArchived ? 'bg-slate-700 text-white border-slate-700' : 'text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            <Archive className="w-3.5 h-3.5" /> {showArchived ? 'Viewing Archived' : 'Show Archived'}
          </button>
        </div>

        {/* Tag chips */}
        <div className="flex items-center gap-1.5 flex-wrap pb-3">
          <span className="text-[9px] font-semibold text-slate-400 mr-1">TOP TAGS:</span>
          {topTags.map(t => (
            <button
              key={t}
              onClick={() => setActiveTag(cur => cur === t ? null : t)}
              className={`text-[10px] font-medium px-2.5 py-0.5 rounded-full transition-colors ${
                activeTag === t ? 'bg-amber-500 text-white' : 'border border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* ── Table ── */}
      <div className="px-6 pb-8">
        {itemsLoading && <p className="text-[11px] text-slate-400 py-6">Loading content items…</p>}
        {itemsError && (
          <p className="text-[11px] text-red-600 py-6">
            Couldn&apos;t load content items: {itemsError instanceof Error ? itemsError.message : 'unknown error'}
          </p>
        )}
        {!itemsLoading && !itemsError && (
        <div className="border border-slate-200 rounded-lg overflow-hidden">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Item', 'Source', 'Published', 'Category', 'Sentiment', 'Relevance', 'Tags', 'Verification', ''].map(h => (
                  <th key={h} className="px-3 py-2 text-[9px] font-bold text-slate-400 tracking-widest whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map(item => {
                const archived = isItemArchived(item, now)
                const sentimentLabel = item.sentiment ? API_SENTIMENT_LABEL[item.sentiment] : null
                const sc = sentimentLabel ? SENTIMENT_CFG[sentimentLabel] : null
                const sourceTypeLabel = item.source_type ? API_SOURCE_TYPE_LABEL[item.source_type] : null
                const fcStatus: FCStatus | undefined = item.fact_check_status === 'pending' ? undefined : API_STATUS_TO_FC[item.fact_check_status]
                const blocked = isBlockedFromBriefApi(item.fact_check_status)
                return (
                  <tr key={item.id} className={`border-b border-slate-100 last:border-0 hover:bg-slate-50/60 transition-colors align-top ${archived ? 'opacity-60' : ''}`}>
                    <td className="px-3 py-3 max-w-[320px]">
                      <div className="flex items-start gap-1.5">
                        <div className="min-w-0">
                          <p className="text-[12px] font-semibold text-slate-800 leading-snug mb-0.5">{item.title ?? item.body.slice(0, 60)}</p>
                          <p className="text-[10px] text-slate-400 leading-snug line-clamp-2">{item.body}</p>
                          <div className="flex items-center gap-1.5 mt-1">
                            {item.source_url && (
                              <a href={item.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-0.5 text-[9px] text-blue-500 hover:underline">
                                <ExternalLink className="w-2.5 h-2.5" /> source
                              </a>
                            )}
                            {archived && (
                              <span className="inline-flex items-center gap-0.5 text-[8px] font-semibold text-slate-500 bg-slate-100 rounded px-1.5 py-0.5">
                                <Archive className="w-2.5 h-2.5" /> archived
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      {sourceTypeLabel && (
                        <span className={`inline-flex text-[8px] font-bold px-1.5 py-0.5 rounded ${SOURCE_COLOR[sourceTypeLabel]}`}>{sourceTypeLabel}</span>
                      )}
                      <p className="text-[10px] text-slate-500 mt-1">{item.source_name ?? 'Unknown source'}</p>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap" title={formatFullDate(publishedAtMs(item))}>
                      <span className="inline-flex items-center gap-1 text-[10px] text-slate-500">
                        <Clock className="w-3 h-3 text-slate-400" /> {timeAgo(publishedAtMs(item), now)}
                      </span>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <span className="text-[10px] font-medium text-slate-700 bg-slate-100 rounded px-2 py-0.5">{item.category ?? 'Uncategorized'}</span>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      {sc && sentimentLabel ? (
                        <span className={`inline-flex items-center gap-1 text-[9px] font-bold border rounded-full px-2 py-0.5 ${sc.badge}`}>
                          {sc.icon} {sentimentLabel}
                        </span>
                      ) : (
                        <span className="text-[9px] text-slate-400">Not classified</span>
                      )}
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      {item.relevance_score !== null ? (
                        <span className={`text-[11px] font-bold rounded-full px-2.5 py-0.5 ${relevanceStyle(item.relevance_score)}`}>{item.relevance_score}</span>
                      ) : (
                        <span className="text-[11px] text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-3 py-3 max-w-[180px]">
                      <div className="flex flex-wrap gap-1">
                        {(item.keywords ?? []).slice(0, 3).map(k => (
                          <span key={k} className="text-[8px] text-slate-500 bg-slate-50 border border-slate-200 rounded px-1.5 py-0.5">{k}</span>
                        ))}
                      </div>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      {fcStatus ? (
                        <span className={`inline-flex items-center gap-1 text-[9px] font-bold border rounded-full px-2 py-0.5 ${VERIFICATION_CFG[fcStatus].badge}`}>
                          {VERIFICATION_CFG[fcStatus].icon} {VERIFICATION_CFG[fcStatus].label}
                        </span>
                      ) : (
                        <button
                          onClick={() => handleFlagForFactCheck(item)}
                          title="Flag as needing verification before use in a brief or script"
                          className="flex items-center gap-1 text-[9px] font-semibold text-slate-500 border border-slate-200 rounded-full px-2 py-0.5 hover:bg-slate-50"
                        >
                          <ShieldAlert className="w-3 h-3" /> Flag for Fact Check
                        </button>
                      )}
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => handleClassify(item)}
                          disabled={classifyingId === item.id}
                          title="Classify with AI (sip.content_classify_v1)"
                          className={`flex items-center gap-1 text-[10px] font-semibold rounded px-2 py-1.5 border transition-colors ${
                            classifyingId === item.id ? 'bg-slate-100 text-slate-400 border-slate-200 cursor-wait' : 'text-indigo-700 border-indigo-200 hover:bg-indigo-50'
                          }`}
                        >
                          <Sparkles className="w-3 h-3" /> {classifyingId === item.id ? '…' : 'Classify'}
                        </button>
                        <button
                          onClick={() => { setTagModalError(undefined); setTagItem(item) }}
                          title="Tag topic (required before Trend Score — no AI needed)"
                          className="flex items-center gap-1 text-[10px] font-semibold rounded px-2 py-1.5 border border-teal-200 text-teal-700 hover:bg-teal-50 transition-colors"
                        >
                          <TagIcon className="w-3 h-3" /> Tag
                        </button>
                        <button
                          onClick={() => handleGenerateScore(item)}
                          disabled={!item.topic || scoringId === item.id}
                          title={!item.topic ? 'Tag this item first' : 'Generate deterministic Trend Score (no AI needed)'}
                          className={`flex items-center gap-1 text-[10px] font-semibold rounded px-2 py-1.5 border transition-colors ${
                            !item.topic ? 'bg-slate-100 text-slate-300 border-slate-200 cursor-not-allowed'
                            : scoringId === item.id ? 'bg-slate-100 text-slate-400 border-slate-200 cursor-wait'
                            : 'text-green-700 border-green-200 hover:bg-green-50'
                          }`}
                        >
                          <TrendingUp className="w-3 h-3" /> {scoringId === item.id ? '…' : 'Score'}
                        </button>
                        <button
                          onClick={() => setOverrideItem(item)}
                          title="Override category / relevance"
                          className="w-7 h-7 flex items-center justify-center rounded border border-slate-200 text-slate-500 hover:bg-slate-50 shrink-0"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleCreateBrief(item)}
                          disabled={blocked}
                          title={blocked ? 'Blocked — marked False by Fact Check' : fcStatus === 'DISPUTED' ? 'Disputed — will carry a warning label in the brief' : undefined}
                          className={`flex items-center gap-1 text-[10px] font-semibold rounded px-2.5 py-1.5 transition-colors whitespace-nowrap shrink-0 ${
                            blocked ? 'bg-slate-200 text-slate-400 cursor-not-allowed' : 'text-white hover:opacity-90'
                          }`}
                          style={blocked ? {} : { backgroundColor: '#723d46' }}
                        >
                          {blocked ? <><Lock className="w-3 h-3" /> Blocked</> : <>Create Brief <ArrowUpRight className="w-3 h-3" /></>}
                        </button>
                      </div>
                      {classifyError[item.id] && (
                        <p className="text-[9px] text-red-600 mt-1 max-w-[220px]">{classifyError[item.id]}</p>
                      )}
                      {scoreFeedback[item.id] && (
                        <p className={`text-[9px] mt-1 max-w-[220px] ${scoreFeedback[item.id].startsWith('Score:') ? 'text-green-600 font-semibold' : 'text-red-600'}`}>
                          {scoreFeedback[item.id]}
                        </p>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          {filtered.length === 0 && (
            <div className="py-16 text-center text-slate-400 text-[12px]">
              No items match the selected filters.
            </div>
          )}
        </div>
        )}
        <p className="text-[10px] text-slate-400 mt-2">{filtered.length} of {items.length} items shown</p>
      </div>

      {overrideItem && (
        <OverridePopover item={overrideItem} onClose={() => setOverrideItem(null)} onSave={handleOverrideSave} />
      )}
      {auditOpen && (
        <AuditDrawer entries={auditLog} onClose={() => setAuditOpen(false)} />
      )}
      {sourceModal && (
        <SourceModal
          mode={sourceModal.mode}
          initial={sourceModal.mode === 'edit' ? sourceModal.source : undefined}
          onClose={() => setSourceModal(null)}
          onSave={handleSaveSource}
          saving={createSourceMutation.isPending || updateSourceMutation.isPending}
          error={sourceModalError}
        />
      )}
      {tagItem && (
        <TagModal
          item={tagItem}
          onClose={() => setTagItem(null)}
          onSave={handleSaveTag}
          saving={tagMutation.isPending}
          error={tagModalError}
        />
      )}
    </div>
  )
}
