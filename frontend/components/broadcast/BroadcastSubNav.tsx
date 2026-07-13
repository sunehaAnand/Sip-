'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

const SUB_ITEMS = [
  { label: 'Schedule',       href: '/broadcast/schedule'                                        },
  { label: 'Live Monitor',   href: '/broadcast/live-monitor',   live: true                     },
  { label: 'Approval Board', href: '/broadcast/approval-board', badge: '7', badgeRed: true     },
]

export default function BroadcastSubNav() {
  const pathname = usePathname()
  return (
    <div style={{ backgroundColor: '#723d46' }} className="h-8 flex items-center px-4 gap-1 shrink-0">
      <span className="text-[9px] font-semibold text-white/50 tracking-widest mr-2 shrink-0">BROADCAST:</span>
      {SUB_ITEMS.map(item => {
        const active = pathname === item.href || pathname.startsWith(item.href + '/')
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
            {item.badge && (
              <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded-full ${item.badgeRed ? 'bg-red-600 text-white' : 'bg-slate-600 text-white'}`}>
                {item.badge}
              </span>
            )}
            {item.live && (
              <span className="live-dot w-1.5 h-1.5 rounded-full bg-red-500 inline-block" />
            )}
            {active && <span className="absolute left-2 right-2 bottom-0 h-[3px] bg-white rounded-full" />}
          </Link>
        )
      })}
    </div>
  )
}
