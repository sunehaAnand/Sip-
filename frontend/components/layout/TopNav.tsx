'use client'

import { Bell, Search, Sparkles } from 'lucide-react'

export default function TopNav() {
  return (
    <header
      className="h-12 flex items-center px-4 gap-4 shrink-0 border-b border-[#5a2f37]"
      style={{ backgroundColor: '#723d46' }}
    >
      {/* Logo */}
      <div className="flex items-center gap-2 min-w-[150px]">
        <div className="w-6 h-6 rounded bg-white/20 flex items-center justify-center shrink-0">
          <span className="text-white font-bold text-[10px]">M</span>
        </div>
        <div className="flex flex-col leading-none">
          <span className="text-white font-semibold text-[12px] tracking-wide">MediaMind</span>
          <span className="text-white/50 text-[9px]">SAAS V2.4</span>
        </div>
      </div>

      {/* Search */}
      <div className="flex-1 max-w-xl mx-auto">
        <div className="relative flex items-center">
          <Search className="absolute left-2.5 w-3 h-3 text-white/50" />
          <input
            type="text"
            placeholder="Search productions, assets, talent..."
            className="w-full h-7 bg-white/10 border border-white/20 rounded pl-8 pr-12 text-[11px] text-white placeholder:text-white/40 focus:outline-none focus:bg-white/20 focus:border-white/30 transition-colors"
          />
          <span className="absolute right-2.5 text-[9px] text-white/40 bg-white/10 border border-white/20 rounded px-1 py-0.5 font-mono">
            ⌘K
          </span>
        </div>
      </div>

      {/* Right actions */}
      <div className="flex items-center gap-3 min-w-[190px] justify-end">
        <button className="flex items-center gap-1 bg-white/15 border border-white/25 text-white text-[11px] font-medium px-2.5 py-1 rounded hover:bg-white/25 transition-colors">
          <Sparkles className="w-3 h-3" />
          AI Ask
        </button>

        <button className="relative text-white/70 hover:text-white transition-colors">
          <Bell className="w-4 h-4" />
          <span className="absolute -top-1 -right-1.5 bg-red-400 text-white text-[8px] font-bold rounded-full w-3.5 h-3.5 flex items-center justify-center">
            5
          </span>
        </button>

        <div className="flex items-center gap-1.5 cursor-pointer">
          <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center text-white text-[10px] font-semibold">
            SM
          </div>
          <div className="flex flex-col leading-none">
            <span className="text-white text-[11px] font-medium">Sarah Mitchel</span>
            <span className="text-white/50 text-[9px]">Producer · Admin</span>
          </div>
        </div>
      </div>
    </header>
  )
}
