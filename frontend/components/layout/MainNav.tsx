'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

const NAV_ITEMS = [
  { label: 'Dashboard',    href: '/' },
  { label: 'Intelligence', href: '/intelligence' },
  { label: 'Content',      href: '/content' },
  { label: 'Production',   href: '/production' },
  { label: 'Broadcast',    href: '/broadcast' },
  { label: 'Analytics',    href: '/analytics' },
  { label: 'Platform',     href: '/platform' },
]

export default function MainNav() {
  const pathname = usePathname()

  return (
    <nav className="h-9 flex items-center px-4 gap-1 shrink-0 bg-white border-b border-slate-200">
      <ul className="flex items-center h-full gap-1">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href || (item.href !== '/' && pathname.startsWith(item.href))
          return (
            <li key={item.href}>
              <Link
                href={item.href}
                style={active ? { borderColor: '#723d46', color: '#723d46' } : undefined}
                className={
                  active
                    ? 'inline-flex items-center h-7 px-3.5 border-b-2 text-[12px] font-semibold'
                    : 'inline-flex items-center h-7 px-3.5 border-b-2 border-transparent text-[12px] font-medium text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition-colors'
                }
              >
                {item.label}
              </Link>
            </li>
          )
        })}
      </ul>
    </nav>
  )
}
