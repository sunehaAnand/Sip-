'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

const SUB_ITEMS = [
  { label: 'Pre-Production',  href: '/production/pre-production'  },
  { label: 'Production Day',  href: '/production/production-day'  },
  { label: 'Post-Production', href: '/production/post-production' },
]

export default function ProductionSubNav() {
  const pathname = usePathname()
  return (
    <div style={{ backgroundColor: '#723d46' }} className="h-8 flex items-center px-4 gap-1 shrink-0">
      <span className="text-[9px] font-semibold text-white/50 tracking-widest mr-2 shrink-0">PRODUCTION:</span>
      {SUB_ITEMS.map(item => {
        const active = pathname.startsWith(item.href)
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
            {active && <span className="absolute left-2 right-2 bottom-0 h-[3px] bg-white rounded-full" />}
          </Link>
        )
      })}
    </div>
  )
}
