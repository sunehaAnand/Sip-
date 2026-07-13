'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import {
  SEED_ITEMS, DATABANK_LAST_VISIT_KEY, DATABANK_VISITED_EVENT, unseenCount,
} from '@/lib/dataBank'
import {
  FACT_CHECK_UPDATED_EVENT, loadOverlays, mergeFCItem, isInFactCheckQueue, queueCount, hasOverdue,
} from '@/lib/factCheck'
import { SEED_TOPICS, breakingTopic } from '@/lib/trends'
import { useContentItems } from '@/lib/api/contentItems'

const SUB_ITEMS = [
  { label: 'Data Bank',     href: '/intelligence/data-bank' },
  { label: 'Fact Check',    href: '/intelligence/fact-check' },
  { label: 'Trends',        href: '/intelligence/trends' },
  { label: 'Format Library',href: '/intelligence/format-library' },
]

export default function IntelligenceSubNav() {
  const pathname = usePathname()
  const [dataBankBadge, setDataBankBadge] = useState(0)
  const [breaking, setBreaking] = useState(false)
  const [overlays, setOverlays] = useState(() => loadOverlays())
  const { data } = useContentItems({ limit: 100 })

  useEffect(() => {
    function recomputeDataBank() {
      const lastVisit = Number(localStorage.getItem(DATABANK_LAST_VISIT_KEY) ?? '0')
      setDataBankBadge(unseenCount(SEED_ITEMS, lastVisit))
    }
    recomputeDataBank()
    setBreaking(!!breakingTopic(SEED_TOPICS))
    function recomputeOverlays() { setOverlays(loadOverlays()) }
    window.addEventListener(DATABANK_VISITED_EVENT, recomputeDataBank)
    window.addEventListener(FACT_CHECK_UPDATED_EVENT, recomputeOverlays)
    return () => {
      window.removeEventListener(DATABANK_VISITED_EVENT, recomputeDataBank)
      window.removeEventListener(FACT_CHECK_UPDATED_EVENT, recomputeOverlays)
    }
  }, [])

  const fcItems = (data?.items ?? [])
    .filter(it => isInFactCheckQueue(it, overlays))
    .map(it => mergeFCItem(it, overlays[it.id]))
  const fcBadge = queueCount(fcItems)
  const fcOverdue = hasOverdue(fcItems)

  return (
    <div style={{ backgroundColor: '#723d46' }} className="h-8 flex items-center px-4 gap-1 shrink-0">
      <span className="text-[9px] font-semibold text-white/50 tracking-widest mr-2 shrink-0">INTELLIGENCE:</span>
      {SUB_ITEMS.map((item) => {
        const active = pathname === item.href || pathname.startsWith(item.href)
        const badge = item.href === '/intelligence/data-bank'
          ? (dataBankBadge > 0 ? String(dataBankBadge) : undefined)
          : item.href === '/intelligence/fact-check'
          ? (fcBadge > 0 ? String(fcBadge) : undefined)
          : undefined
        const badgeColor = item.href === '/intelligence/fact-check'
          ? (fcOverdue ? 'bg-amber-500 text-white' : 'bg-slate-700 text-white')
          : 'bg-amber-500 text-white'
        const showBreakingDot = item.href === '/intelligence/trends' && breaking
        return (
          <Link
            key={item.href}
            href={item.href}
            style={active ? { backgroundColor: 'rgba(255,255,255,0.18)' } : undefined}
            className={`relative inline-flex items-center gap-1.5 px-3 h-6 rounded-md text-[11px] font-medium transition-colors shrink-0 ${
              active
                ? 'text-white font-semibold'
                : 'text-white/60 hover:text-white hover:bg-white/10'
            }`}
          >
            {item.label}
            {badge && (
              <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded-full ${badgeColor}`}>
                {badge}
              </span>
            )}
            {showBreakingDot && (
              <span title="Breaking news detected" className="live-dot w-1.5 h-1.5 rounded-full bg-orange-500 inline-block" />
            )}
            {active && <span className="absolute left-2 right-2 bottom-0 h-[3px] bg-white rounded-full" />}
          </Link>
        )
      })}
    </div>
  )
}
