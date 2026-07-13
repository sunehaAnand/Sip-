'use client'

import { useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  Sparkles, Database, ArrowUpRight, Layers, Zap, Archive, Info,
} from 'lucide-react'
import { TRENDS_TO_DATABANK_KEY, TRENDS_ACTIVE_TOPIC_KEY, TRENDS_TO_BRIEF_KEY, TRENDS_ACTIVE_TOPIC_EVENT } from '@/lib/trends'
import { useTopTrendTopics, type ApiTopicRanking } from '@/lib/api/trendScores'

const CATEGORIES = ['All', 'Politics', 'Economy', 'Health', 'Environment', 'Technology', 'Sports', 'Civic', 'Foreign', 'General', 'Economics']

// Mirrors the backend's SourceType values (app/models/intelligence_source.py)
// and the color scheme used for the same badges on the Data Bank page.
const SOURCE_TYPE_LABEL: Record<string, string> = {
  x: 'X', rss: 'RSS', news_api: 'NewsAPI', youtube: 'YouTube', manual: 'Manual',
}
const SOURCE_TYPE_COLOR: Record<string, string> = {
  x: 'bg-slate-900 text-white',
  rss: 'bg-orange-500 text-white',
  news_api: 'bg-blue-600 text-white',
  youtube: 'bg-red-600 text-white',
  manual: 'bg-slate-400 text-white',
}

function scoreColor(score: number) {
  if (score >= 70) return 'text-green-600'
  if (score >= 45) return 'text-amber-500'
  return 'text-slate-400'
}

function SubBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[8px] font-semibold text-slate-400 w-24 shrink-0 tracking-wide">{label}</span>
      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${value}%` }} />
      </div>
      <span className="text-[9px] font-bold text-slate-600 w-6 text-right shrink-0">{value}</span>
    </div>
  )
}

function TopicCard({
  topic, rankNum, onViewInDataBank, onCreateBrief, onFindFormats,
}: {
  topic: ApiTopicRanking
  rankNum: number
  onViewInDataBank: (t: ApiTopicRanking) => void
  onCreateBrief: (t: ApiTopicRanking) => void
  onFindFormats: (t: ApiTopicRanking) => void
}) {
  return (
    <div className={`bg-white border border-slate-200 rounded-xl p-4 flex flex-col gap-3 ${topic.any_breaking ? 'border-red-300 ring-1 ring-red-100' : ''}`}>
      {/* Top row */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="w-5 h-5 rounded-full bg-slate-100 flex items-center justify-center text-[10px] font-bold text-slate-600 shrink-0">{rankNum}</span>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 flex-wrap">
              <h3 className="text-[13px] font-bold text-slate-900 leading-snug truncate">{topic.topic}</h3>
              {topic.any_breaking && (
                <span className="inline-flex items-center gap-1 text-[8px] font-bold text-white bg-red-600 rounded-full px-1.5 py-0.5 shrink-0">
                  <span className="live-dot w-1.5 h-1.5 rounded-full bg-white inline-block" /> BREAKING
                </span>
              )}
            </div>
            <span className="text-[9px] text-slate-400">{topic.dominant_category || 'Uncategorized'}</span>
          </div>
        </div>
        <div className="text-right shrink-0">
          <p className={`text-[26px] font-bold leading-none ${scoreColor(topic.decayed_score)}`}>{topic.decayed_score}</p>
          <p className="text-[8px] text-slate-400 tracking-wider">TRENDSCORE</p>
        </div>
      </div>

      {topic.any_ai_boosted && (
        <div className="flex items-start gap-1.5 bg-indigo-50 border border-indigo-200 rounded-lg px-2.5 py-1.5">
          <Sparkles className="w-3 h-3 text-indigo-500 shrink-0 mt-0.5" />
          <p className="text-[9px] text-indigo-700 leading-snug">AI-enhanced via sip.trend_signal_v1 — at least one item in this topic has a contextual boost applied.</p>
        </div>
      )}

      {/* Sub-bars */}
      <div className="flex flex-col gap-1.5">
        <SubBar label="VELOCITY" value={topic.avg_velocity} color="bg-blue-500" />
        <SubBar label="ENGAGEMENT" value={topic.avg_engagement} color="bg-purple-500" />
        <SubBar label="POLITICAL REL." value={topic.avg_political_relevance} color="bg-amber-500" />
      </div>

      {/* Which platforms fed this topic */}
      {Object.keys(topic.source_type_counts).length > 0 && (
        <div className="flex items-center gap-1 flex-wrap">
          {Object.entries(topic.source_type_counts).map(([type, count]) => (
            <span
              key={type}
              className={`inline-flex items-center gap-1 text-[8px] font-bold px-1.5 py-0.5 rounded ${SOURCE_TYPE_COLOR[type] ?? 'bg-slate-400 text-white'}`}
            >
              {SOURCE_TYPE_LABEL[type] ?? type} × {count}
            </span>
          ))}
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center gap-1.5 pt-1 border-t border-slate-100">
        <button
          onClick={() => onViewInDataBank(topic)}
          className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1.5 hover:bg-slate-50"
        >
          <Database className="w-3 h-3" /> {topic.item_count} items
        </button>
        <button
          onClick={() => onCreateBrief(topic)}
          className="flex items-center gap-1 text-[9px] font-semibold text-white rounded px-2 py-1.5 hover:opacity-90"
          style={{ backgroundColor: '#723d46' }}
        >
          Create Brief <ArrowUpRight className="w-3 h-3" />
        </button>
        <button
          onClick={() => onFindFormats(topic)}
          className="flex items-center gap-1 text-[9px] font-semibold text-slate-600 border border-slate-200 rounded px-2 py-1.5 hover:bg-slate-50"
        >
          <Layers className="w-3 h-3" /> Find Formats
        </button>
      </div>
    </div>
  )
}

export default function TrendsPage() {
  const router = useRouter()
  const [category, setCategory] = useState('All')
  const [bannerDismissed, setBannerDismissed] = useState(false)
  const { data, isLoading, error } = useTopTrendTopics(20)

  const topics = useMemo(() => data?.topics ?? [], [data])
  const breaking = useMemo(() => topics.find(t => t.any_breaking), [topics])
  const visible = topics.filter(t => category === 'All' || t.dominant_category === category)
  const avgScore = topics.length ? Math.round(topics.reduce((s, t) => s + t.decayed_score, 0) / topics.length) : 0

  const handleViewInDataBank = (topic: ApiTopicRanking) => {
    try {
      localStorage.setItem(TRENDS_TO_DATABANK_KEY, JSON.stringify({ topicName: topic.topic, contentItemIds: topic.item_ids }))
    } catch {
      // ignore storage errors
    }
    router.push('/intelligence/data-bank?fromTrends=1')
  }

  const handleCreateBrief = (topic: ApiTopicRanking) => {
    try {
      localStorage.setItem(TRENDS_TO_BRIEF_KEY, JSON.stringify({
        topicName: topic.topic, category: topic.dominant_category,
        compositeScore: topic.decayed_score, contentItemCount: topic.item_count,
      }))
    } catch {
      // ignore storage errors
    }
    router.push('/content/briefs?fromTrends=1')
  }

  const handleFindFormats = (topic: ApiTopicRanking) => {
    try {
      localStorage.setItem(TRENDS_ACTIVE_TOPIC_KEY, JSON.stringify({ name: topic.topic, category: topic.dominant_category }))
    } catch {
      // ignore storage errors
    }
    window.dispatchEvent(new Event(TRENDS_ACTIVE_TOPIC_EVENT))
    router.push('/intelligence/format-library')
  }

  return (
    <div className="h-full overflow-y-auto bg-slate-50">

      {/* Breakout alert banner */}
      {breaking && !bannerDismissed && (
        <div className="bg-red-600 text-white px-6 py-2.5 flex items-center gap-3">
          <Zap className="w-4 h-4 shrink-0" />
          <p className="text-[12px] font-semibold flex-1">
            Breakout detected — <span className="underline underline-offset-2">{breaking.topic}</span> · TrendScore {breaking.decayed_score} and rising
          </p>
          <button onClick={() => handleCreateBrief(breaking)} className="text-[10px] font-bold bg-white text-red-700 rounded px-2.5 py-1 hover:bg-red-50 shrink-0">
            Create Brief →
          </button>
          <button onClick={() => setBannerDismissed(true)} className="text-[10px] text-white/80 hover:text-white shrink-0">Dismiss</button>
        </div>
      )}

      {/* Header */}
      <div className="bg-white px-6 pt-5 pb-4 border-b border-slate-200">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5 flex-wrap">
              <h1 className="text-[20px] font-bold text-slate-900 leading-tight">Trend Discovery</h1>
              <span className="text-[9px] font-bold px-1.5 py-0.5 rounded border border-amber-400 text-amber-600 bg-amber-50">M03</span>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed max-w-2xl">
              Ranks topics (grouped by Data Bank items&apos; classified topic) by decayed TrendScore — decay runs on every read over a 48h window.
              Enhanced with <code className="text-[10px] bg-slate-100 px-1 rounded">sip.trend_signal_v1</code> for contextual boost and breaking-news detection where available.
            </p>
            <p className="text-[9px] text-slate-400 mt-1.5 flex items-center gap-1">
              <Info className="w-3 h-3" /> {data ? `Ranked as of ${new Date(data.generated_at).toLocaleString('en-IN')}` : 'Loading…'}
            </p>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="px-6 py-4 border-b border-slate-100 bg-white">
        <div className="grid grid-cols-3 border border-slate-200 rounded-lg overflow-hidden divide-x divide-slate-200">
          {[
            { label: 'TOPICS TRACKED',  value: topics.length, color: 'text-slate-900' },
            { label: 'BREAKING NOW',    value: breaking ? 1 : 0, color: breaking ? 'text-red-600' : 'text-slate-400' },
            { label: 'AVG TRENDSCORE',  value: avgScore, color: 'text-blue-600' },
          ].map((s, i) => (
            <div key={i} className="px-5 py-4 bg-white">
              <p className="text-[9px] font-semibold text-slate-400 tracking-widest mb-3">{s.label}</p>
              <p className={`text-[28px] font-bold leading-none ${s.color}`}>{s.value}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Filters */}
      <div className="px-6 pt-4 pb-2 flex items-center gap-2 flex-wrap bg-white border-b border-slate-100">
        <span className="text-[9px] font-semibold text-slate-400 mr-1">CATEGORY:</span>
        {CATEGORIES.map(c => (
          <button key={c} onClick={() => setCategory(c)}
            className={`text-[10px] font-medium px-2.5 py-0.5 rounded-full transition-colors ${
              category === c ? 'bg-amber-500 text-white' : 'border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}>
            {c}
          </button>
        ))}
      </div>

      {/* Trend cards grid */}
      <div className="p-6">
        {isLoading && <p className="text-[11px] text-slate-400 py-6">Loading trend rankings…</p>}
        {error && (
          <p className="text-[11px] text-red-600 py-6">
            Couldn&apos;t load trend rankings: {error instanceof Error ? error.message : 'unknown error'}
          </p>
        )}
        {!isLoading && !error && (
          <div className="grid grid-cols-3 gap-4">
            {visible.map((t, i) => (
              <TopicCard
                key={t.topic}
                topic={t}
                rankNum={i + 1}
                onViewInDataBank={handleViewInDataBank}
                onCreateBrief={handleCreateBrief}
                onFindFormats={handleFindFormats}
              />
            ))}
          </div>
        )}
        {!isLoading && !error && visible.length === 0 && (
          <div className="py-16 text-center text-slate-400 text-[12px]">
            <Archive className="w-5 h-5 mx-auto mb-2 text-slate-300" />
            No topics match this category — or no ContentItem has been trend-scored yet (requires classification + the M03 scoring engine to have run).
          </div>
        )}
      </div>
    </div>
  )
}
