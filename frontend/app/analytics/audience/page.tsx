'use client'

import { useState } from 'react'
import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend,
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
} from 'recharts'
import {
  Users, TrendingUp, Globe, Smartphone, Monitor, Tv,
  Download, Sparkles, ChevronDown, Filter,
} from 'lucide-react'

/* ── Tooltip style ───────────────────────────────────────── */
const TT = {
  contentStyle: {
    backgroundColor: '#ffffff',
    border: '1px solid #e2e8f0',
    borderRadius: '8px',
    color: '#0f172a',
    fontSize: '11px',
    boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
  },
}

/* ── Filter options ──────────────────────────────────────── */
const DATE_RANGES = ['Last 7 days', 'Last 30 days', 'Last 90 days', 'This Year'] as const
const PLATFORMS   = ['All Platforms', 'YouTube', 'Instagram', 'Facebook', 'X', 'Spotify'] as const
type DateRange = typeof DATE_RANGES[number]
type Platform  = typeof PLATFORMS[number]

/* ── Growth data ─────────────────────────────────────────── */
const GROWTH_DATA = [
  { date: 'Jun 1',  total: 184, newV: 42, returning: 142 },
  { date: 'Jun 5',  total: 201, newV: 58, returning: 143 },
  { date: 'Jun 9',  total: 219, newV: 51, returning: 168 },
  { date: 'Jun 13', total: 248, newV: 74, returning: 174 },
  { date: 'Jun 17', total: 262, newV: 66, returning: 196 },
  { date: 'Jun 21', total: 291, newV: 83, returning: 208 },
  { date: 'Jun 25', total: 318, newV: 91, returning: 227 },
  { date: 'Jun 29', total: 347, newV: 109, returning: 238 },
]

/* ── Age data ────────────────────────────────────────────── */
const AGE_DATA = [
  { group: '13–17', pct: 6  },
  { group: '18–24', pct: 21 },
  { group: '25–34', pct: 34 },
  { group: '35–44', pct: 22 },
  { group: '45–54', pct: 11 },
  { group: '55+',   pct: 6  },
]

/* ── Gender data ─────────────────────────────────────────── */
const GENDER_DATA = [
  { name: 'Male',   value: 54, color: '#3b82f6' },
  { name: 'Female', value: 41, color: '#ec4899' },
  { name: 'Other',  value: 5,  color: '#94a3b8' },
]

/* ── Device data ─────────────────────────────────────────── */
const DEVICE_DATA = [
  { name: 'Mobile',  value: 61, color: '#f59e0b' },
  { name: 'Desktop', value: 27, color: '#6366f1' },
  { name: 'TV App',  value: 12, color: '#10b981' },
]

/* ── Platform audience ───────────────────────────────────── */
const PLATFORM_DATA = [
  { platform: 'YouTube',   audience: 1840, growth: 12, color: '#ef4444' },
  { platform: 'Instagram', audience: 920,  growth: 28, color: '#ec4899' },
  { platform: 'Facebook',  audience: 640,  growth: 4,  color: '#3b82f6' },
  { platform: 'X',         audience: 380,  growth: 19, color: '#0f172a' },
  { platform: 'Spotify',   audience: 210,  growth: 34, color: '#22c55e' },
]

/* ── Geographic data ─────────────────────────────────────── */
const GEO_DATA = [
  { state: 'Telangana',   pct: 38, viewers: '1.32M', bar: 'bg-amber-500'  },
  { state: 'Andhra Pradesh', pct: 27, viewers: '937K', bar: 'bg-amber-400' },
  { state: 'Maharashtra',  pct: 11, viewers: '381K', bar: 'bg-blue-400'  },
  { state: 'Karnataka',    pct: 8,  viewers: '277K', bar: 'bg-indigo-400' },
  { state: 'Tamil Nadu',   pct: 6,  viewers: '208K', bar: 'bg-purple-400' },
  { state: 'Other',        pct: 10, viewers: '347K', bar: 'bg-slate-300'  },
]

/* ── Watch time heatmap data (hour × day) ────────────────── */
const DAYS    = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
const HOURS   = ['6am','8am','10am','12pm','2pm','4pm','6pm','8pm','10pm']
const HEAT_RAW = [
  [10,12,18,22,30,48,80,92,70],
  [11,14,20,26,34,52,84,96,74],
  [9, 13,17,24,32,50,82,94,72],
  [10,12,19,25,31,49,81,93,71],
  [12,15,21,28,38,58,88,98,76],
  [14,18,26,40,52,70,90,88,62],
  [13,17,24,38,50,68,88,86,60],
]

function heatColor(v: number) {
  if (v >= 90) return 'bg-amber-500'
  if (v >= 70) return 'bg-amber-400'
  if (v >= 50) return 'bg-amber-300'
  if (v >= 30) return 'bg-amber-200'
  if (v >= 15) return 'bg-amber-100'
  return 'bg-slate-100'
}

/* ── Behaviour radar ─────────────────────────────────────── */
const RADAR_DATA = [
  { trait: 'Binge Watch',  score: 68 },
  { trait: 'Live Viewer',  score: 42 },
  { trait: 'Sharer',       score: 55 },
  { trait: 'Commenter',    score: 38 },
  { trait: 'Subscriber',   score: 74 },
  { trait: 'Re-watcher',   score: 31 },
]

/* ── Language data ───────────────────────────────────────── */
const LANG_DATA = [
  { lang: 'Telugu',  pct: 61, color: '#f59e0b' },
  { lang: 'English', pct: 28, color: '#6366f1' },
  { lang: 'Hindi',   pct: 7,  color: '#10b981' },
  { lang: 'Other',   pct: 4,  color: '#94a3b8' },
]

/* ── Shared section header ───────────────────────────────── */
function SectionHeader({ title, sub }: { title: string; sub?: string }) {
  return (
    <div className="flex items-center justify-between mb-3">
      <span className="text-[12px] font-bold text-slate-800">{title}</span>
      {sub && <span className="text-[9px] text-slate-400">{sub}</span>}
    </div>
  )
}

/* ── Page ────────────────────────────────────────────────── */
export default function AudiencePage() {
  const [dateRange, setDateRange] = useState<DateRange>('Last 30 days')
  const [platform,  setPlatform]  = useState<Platform>('All Platforms')

  return (
    <div className="h-full flex flex-col overflow-hidden bg-slate-100">

      {/* ── Filter bar ── */}
      <div className="bg-white border-b border-slate-200 px-4 py-2 flex items-center gap-3 shrink-0 flex-wrap">
        <div className="flex items-center gap-2">
          <Users className="w-3.5 h-3.5 text-slate-500" />
          <span className="text-[12px] font-bold text-slate-800">Audience</span>
        </div>

        <div className="flex items-center gap-0.5 border border-slate-200 rounded-lg overflow-hidden">
          <span className="text-[9px] text-slate-400 px-2">Period:</span>
          {DATE_RANGES.map(d => (
            <button key={d} onClick={() => setDateRange(d)}
              className={`text-[9px] font-semibold px-2.5 py-1.5 transition-colors ${dateRange === d ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-slate-50'}`}>
              {d}
            </button>
          ))}
        </div>

        <div className="relative flex items-center gap-1 border border-slate-200 rounded-lg px-2.5 py-1.5 bg-white cursor-pointer hover:bg-slate-50">
          <Filter className="w-2.5 h-2.5 text-slate-400" />
          <select
            value={platform}
            onChange={e => setPlatform(e.target.value as Platform)}
            className="text-[9px] font-semibold text-slate-600 bg-transparent outline-none cursor-pointer appearance-none pr-4">
            {PLATFORMS.map(p => <option key={p}>{p}</option>)}
          </select>
          <ChevronDown className="w-2.5 h-2.5 text-slate-400 absolute right-2" />
        </div>

        <div className="ml-auto flex items-center gap-2">
          <button className="flex items-center gap-1.5 text-[10px] font-semibold text-indigo-700 bg-indigo-50 border border-indigo-200 rounded px-3 py-1.5 hover:bg-indigo-100">
            <Sparkles className="w-3 h-3" /> AI Insights
          </button>
          <button className="flex items-center gap-1.5 text-[10px] font-semibold text-slate-600 bg-white border border-slate-200 rounded px-3 py-1.5 hover:bg-slate-50">
            <Download className="w-3 h-3" /> Export
          </button>
        </div>
      </div>

      {/* ── Scrollable body ── */}
      <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-4">

        {/* KPI strip */}
        <div className="grid grid-cols-5 gap-3">
          {[
            { icon: <Users       className="w-4 h-4 text-blue-500"   />, value: '3.47M',  label: 'Total Audience',    delta: '↑ 19%', up: true  },
            { icon: <TrendingUp  className="w-4 h-4 text-green-500"  />, value: '109K',   label: 'New This Period',   delta: '↑ 31%', up: true  },
            { icon: <Users       className="w-4 h-4 text-purple-500" />, value: '68%',    label: 'Returning Viewers', delta: '↑ 4pts', up: true  },
            { icon: <Globe       className="w-4 h-4 text-amber-500"  />, value: '14',     label: 'States Reached',    delta: '↑ 2',   up: true  },
            { icon: <Smartphone  className="w-4 h-4 text-rose-500"   />, value: '61%',    label: 'Mobile Share',      delta: '↓ 2pts', up: false },
          ].map((k, i) => (
            <div key={i} className="bg-white border border-slate-200 rounded-xl px-4 py-3 flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-slate-100 flex items-center justify-center shrink-0">
                {k.icon}
              </div>
              <div>
                <div className="flex items-end gap-1.5">
                  <span className="text-[20px] font-bold text-slate-900 leading-none">{k.value}</span>
                  <span className={`text-[9px] font-semibold mb-0.5 ${k.up ? 'text-green-600' : 'text-red-500'}`}>{k.delta}</span>
                </div>
                <p className="text-[9px] text-slate-400 mt-0.5">{k.label}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Row 1: Growth + Demographics */}
        <div className="grid grid-cols-3 gap-4">

          {/* Audience growth */}
          <div className="col-span-2 bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Audience Growth" sub="New vs. returning viewers" />
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={GROWTH_DATA} margin={{ top: 4, right: 4, left: -24, bottom: 0 }}>
                  <defs>
                    <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}    />
                    </linearGradient>
                    <linearGradient id="newGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#10b981" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0}    />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 9 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: '#94a3b8', fontSize: 9 }} axisLine={false} tickLine={false} unit="K" />
                  <Tooltip {...TT} formatter={(v: number, n: string) => [`${v}K`, n === 'total' ? 'Total' : n === 'newV' ? 'New' : 'Returning']} />
                  <Legend iconSize={8} iconType="circle" formatter={v => <span style={{ color: '#64748b', fontSize: '9px' }}>{v === 'newV' ? 'New' : v === 'returning' ? 'Returning' : 'Total'}</span>} />
                  <Area type="monotone" dataKey="total"     stroke="#3b82f6" strokeWidth={2} fill="url(#totalGrad)" dot={false} name="total"     />
                  <Area type="monotone" dataKey="newV"      stroke="#10b981" strokeWidth={2} fill="url(#newGrad)"   dot={false} name="newV"      />
                  <Area type="monotone" dataKey="returning" stroke="#f59e0b" strokeWidth={1.5} fill="none"          dot={false} strokeDasharray="4 3" name="returning" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Gender split */}
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Gender Split" />
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={GENDER_DATA} cx="45%" cy="50%" innerRadius={44} outerRadius={66} paddingAngle={3} dataKey="value">
                    {GENDER_DATA.map((e, i) => <Cell key={i} fill={e.color} />)}
                  </Pie>
                  <Legend layout="vertical" align="right" verticalAlign="middle"
                    formatter={v => <span style={{ color: '#64748b', fontSize: '10px' }}>{v}</span>}
                    iconSize={8} iconType="circle" />
                  <Tooltip {...TT} formatter={(v: number) => [`${v}%`, '']} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Row 2: Age + Device + Language */}
        <div className="grid grid-cols-3 gap-4">

          {/* Age distribution */}
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Age Distribution" />
            <div className="h-40">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={AGE_DATA} layout="vertical" margin={{ top: 0, right: 24, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                  <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 9 }} axisLine={false} tickLine={false} unit="%" />
                  <YAxis type="category" dataKey="group" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} width={38} />
                  <Tooltip {...TT} formatter={(v: number) => [`${v}%`, 'Audience']} />
                  <Bar dataKey="pct" fill="#f59e0b" radius={[0,3,3,0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Device breakdown */}
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Device Breakdown" />
            <div className="h-40">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={DEVICE_DATA} cx="45%" cy="50%" innerRadius={40} outerRadius={62} paddingAngle={3} dataKey="value">
                    {DEVICE_DATA.map((e, i) => <Cell key={i} fill={e.color} />)}
                  </Pie>
                  <Legend layout="vertical" align="right" verticalAlign="middle"
                    formatter={v => <span style={{ color: '#64748b', fontSize: '10px' }}>{v}</span>}
                    iconSize={8} iconType="circle" />
                  <Tooltip {...TT} formatter={(v: number) => [`${v}%`, '']} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex items-center justify-around mt-2 border-t border-slate-100 pt-2">
              {[
                { icon: <Smartphone className="w-3.5 h-3.5 text-amber-500" />, label: 'Mobile',  val: '61%' },
                { icon: <Monitor    className="w-3.5 h-3.5 text-indigo-500" />,label: 'Desktop', val: '27%' },
                { icon: <Tv         className="w-3.5 h-3.5 text-green-500" />, label: 'TV App',  val: '12%' },
              ].map((d, i) => (
                <div key={i} className="flex flex-col items-center gap-0.5">
                  {d.icon}
                  <span className="text-[11px] font-bold text-slate-800">{d.val}</span>
                  <span className="text-[8px] text-slate-400">{d.label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Language preference */}
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Language Preference" sub="Telugu · English · Hindi" />
            <div className="flex flex-col gap-3 mt-1">
              {LANG_DATA.map((l, i) => (
                <div key={i}>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[10px] font-semibold text-slate-700">{l.lang}</span>
                    <span className="text-[10px] font-bold text-slate-800">{l.pct}%</span>
                  </div>
                  <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div className="h-full rounded-full transition-all" style={{ width: `${l.pct}%`, backgroundColor: l.color }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Row 3: Platform audience + Behaviour radar */}
        <div className="grid grid-cols-3 gap-4">

          {/* Platform audience */}
          <div className="col-span-2 bg-white border border-slate-200 rounded-xl overflow-hidden">
            <div className="px-4 py-3 border-b border-slate-200">
              <SectionHeader title="Audience by Platform" sub="Followers / subscribers" />
            </div>
            <div className="divide-y divide-slate-100">
              {PLATFORM_DATA.map((p, i) => (
                <div key={i} className="flex items-center gap-4 px-4 py-3">
                  <div className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: p.color }} />
                  <span className="text-[11px] font-semibold text-slate-700 w-24 shrink-0">{p.platform}</span>
                  <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div className="h-full rounded-full" style={{ width: `${(p.audience / 1840) * 100}%`, backgroundColor: p.color }} />
                  </div>
                  <span className="text-[12px] font-bold text-slate-800 w-14 text-right shrink-0">{p.audience.toLocaleString()}K</span>
                  <span className={`text-[9px] font-semibold w-12 text-right shrink-0 ${p.growth >= 20 ? 'text-green-600' : p.growth >= 10 ? 'text-amber-600' : 'text-slate-400'}`}>
                    ↑ {p.growth}%
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Behaviour radar */}
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Viewer Behaviour" sub="avg score index" />
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={RADAR_DATA} margin={{ top: 4, right: 16, left: 16, bottom: 4 }}>
                  <PolarGrid stroke="#e2e8f0" />
                  <PolarAngleAxis dataKey="trait" tick={{ fill: '#64748b', fontSize: 9 }} />
                  <Radar dataKey="score" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.25} strokeWidth={2} />
                  <Tooltip {...TT} formatter={(v: number) => [`${v}`, 'Score']} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Row 4: Watch-time heatmap + Geo */}
        <div className="grid grid-cols-3 gap-4">

          {/* Watch-time heatmap */}
          <div className="col-span-2 bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Peak Watch Times" sub="relative audience volume by hour & day" />
            <div className="overflow-x-auto">
              <table className="w-full border-separate" style={{ borderSpacing: '3px' }}>
                <thead>
                  <tr>
                    <th className="text-[8px] font-semibold text-slate-400 text-left pb-1 w-10" />
                    {HOURS.map(h => (
                      <th key={h} className="text-[8px] font-semibold text-slate-400 text-center pb-1">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {DAYS.map((day, di) => (
                    <tr key={day}>
                      <td className="text-[9px] font-semibold text-slate-500 pr-2">{day}</td>
                      {HEAT_RAW[di].map((v, hi) => (
                        <td key={hi} className={`rounded ${heatColor(v)}`} style={{ width: 32, height: 22 }}>
                          <div className="w-full h-full" title={`${day} ${HOURS[hi]}: ${v}`} />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="flex items-center gap-2 mt-3">
                <span className="text-[9px] text-slate-400">Low</span>
                {['bg-amber-100','bg-amber-200','bg-amber-300','bg-amber-400','bg-amber-500'].map((c,i) => (
                  <div key={i} className={`w-6 h-3 rounded ${c}`} />
                ))}
                <span className="text-[9px] text-slate-400">High</span>
              </div>
            </div>
          </div>

          {/* Geographic breakdown */}
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <SectionHeader title="Top States" sub="by viewership" />
            <div className="flex flex-col gap-3">
              {GEO_DATA.map((g, i) => (
                <div key={i}>
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-1.5">
                      <span className="text-[9px] font-bold text-slate-400 w-3">{i + 1}</span>
                      <span className="text-[10px] font-semibold text-slate-700">{g.state}</span>
                    </div>
                    <div className="text-right">
                      <span className="text-[10px] font-bold text-slate-800">{g.viewers}</span>
                      <span className="text-[9px] text-slate-400 ml-1">({g.pct}%)</span>
                    </div>
                  </div>
                  <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                    <div className={`h-full rounded-full ${g.bar}`} style={{ width: `${g.pct}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>
    </div>
  )
}
