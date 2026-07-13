import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import TopNav from '@/components/layout/TopNav'
import MainNav from '@/components/layout/MainNav'
import Providers from './providers'

const inter = Inter({ subsets: ['latin'], variable: '--font-inter', display: 'swap' })

export const metadata: Metadata = {
  title: 'MediaMind — Show Intelligence Platform',
  description: 'End-to-end content production intelligence platform by Politikos',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="bg-slate-100 text-slate-900 antialiased" style={{ fontFamily: 'var(--font-inter), sans-serif' }}>
        <Providers>
          <div className="flex flex-col h-screen min-h-0 overflow-hidden">
            <TopNav />
            <MainNav />
            <main className="flex-1 min-h-0 overflow-hidden bg-slate-100">
              {children}
            </main>
          </div>
        </Providers>
      </body>
    </html>
  )
}
