import AnalyticsSubNav from '@/components/analytics/AnalyticsSubNav'

export default function AnalyticsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-full overflow-hidden">
      <AnalyticsSubNav />
      <div className="flex-1 overflow-hidden">{children}</div>
    </div>
  )
}
