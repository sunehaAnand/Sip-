import IntelligenceSubNav from '@/components/intelligence/IntelligenceSubNav'

export default function IntelligenceLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-full overflow-hidden">
      <IntelligenceSubNav />
      <div className="flex-1 overflow-hidden">
        {children}
      </div>
    </div>
  )
}
