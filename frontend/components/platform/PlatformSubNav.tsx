'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

const SUB_ITEMS = [
  { label: 'Publishing Queue', href: '/platform/publishing-queue', badge: '6', badgeColor: 'bg-amber-500 text-white' },
  { label: 'Schedule',          href: '/platform/schedule'          },
  { label: 'Platform Accounts', href: '/platform/accounts'          },
]

export default function PlatformSubNav() {
  const pathname = usePathname()
  return (
    <div style={{ backgroundColor: '#723d46' }} className="h-8 flex items-center px-4 gap-1 shrink-0">
      <span className="text-[9px] font-semibold text-white/50 tracking-widest mr-2 shrink-0">PLATFORM:</span>
      {SUB_ITEMS.map(item => {
        const active = pathname === item.href || pathname.startsWith(item.href + '/')
        return (
          <Link key={item.href} href={item.href}
            style={active ? { backgroundColor: 'rgba(255,255,255,0.18)' } : undefined}
            className={`relative inline-flex items-center gap-1.5 px-3 h-6 rounded-md text-[11px] font-medium transition-colors shrink-0 ${
              active
                ? 'text-white font-semibold'
                : 'text-white/60 hover:text-white hover:bg-white/10'
            }`}>
            {item.label}
            {item.badge && (
              <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded-full ${item.badgeColor}`}>
                {item.badge}
              </span>
            )}
            {active && <span className="absolute left-2 right-2 bottom-0 h-[3px] bg-white rounded-full" />}
          </Link>
        )
      })}
    </div>
  )
}
