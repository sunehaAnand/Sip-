'use client'

import { useMemo } from 'react'
import { FileText, Clock, CheckCircle2, Database } from 'lucide-react'
import StatCard from '@/components/dashboard/StatCard'
import RecentActivity from '@/components/dashboard/RecentActivity'
import IntelligentInsights from '@/components/dashboard/IntelligentInsights'
import { ProductionOutputChart, StageDistributionChart } from '@/components/dashboard/Charts'
import PipelineBar from '@/components/layout/PipelineBar'
import { useShowBriefs } from '@/lib/api/showBriefs'
import { useContentItems } from '@/lib/api/contentItems'

const BRIEFS_LIMIT = 500
const CONTENT_ITEMS_LIMIT = 100 // backend caps /content-items at 100 (le=100)

export default function DashboardPage() {
  const { data: briefs, isLoading: briefsLoading } = useShowBriefs({ limit: BRIEFS_LIMIT })
  const { data: contentData, isLoading: itemsLoading, error: itemsError } = useContentItems({ limit: CONTENT_ITEMS_LIMIT })

  const counts = useMemo(() => {
    const list = briefs ?? []
    return {
      total: list.length,
      pending: list.filter(b => b.status === 'pending_approval').length,
      approved: list.filter(b => b.status === 'approved').length,
    }
  }, [briefs])

  const contentCount = contentData?.items.length ?? 0
  const briefsSuffix = (n: number) => (n >= BRIEFS_LIMIT ? `${n}+` : String(n))
  const contentSuffix = (n: number) => (n >= CONTENT_ITEMS_LIMIT ? `${n}+` : String(n))

  return (
    <div className="flex flex-col h-full overflow-hidden">
      <PipelineBar />
      <div className="flex flex-1 overflow-hidden">
        {/* Main content */}
        <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3 min-w-0">
          <div className="grid grid-cols-4 gap-3">
            <StatCard
              title="Show Briefs"
              icon={<FileText className="w-4 h-4" />}
              value={briefsLoading ? '…' : briefsSuffix(counts.total)}
              subStats="GET /show-briefs"
              delay={0}
            />
            <StatCard
              title="Pending Approval"
              icon={<Clock className="w-4 h-4" />}
              value={briefsLoading ? '…' : String(counts.pending)}
              subStats="awaiting a stage sign-off"
              delay={60}
            />
            <StatCard
              title="Approved Briefs"
              icon={<CheckCircle2 className="w-4 h-4" />}
              value={briefsLoading ? '…' : String(counts.approved)}
              subStats="cleared all 3 stages"
              delay={120}
            />
            <StatCard
              title="Content Items"
              icon={<Database className="w-4 h-4" />}
              value={itemsLoading ? '…' : itemsError ? '—' : contentSuffix(contentCount)}
              subStats={itemsError ? (itemsError as Error).message : 'in the Data Bank'}
              delay={180}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <ProductionOutputChart />
            <StageDistributionChart />
          </div>
          <RecentActivity />
        </div>
        {/* Right sidebar */}
        <div className="w-[280px] shrink-0 border-l border-slate-200 p-3 overflow-hidden flex flex-col bg-white">
          <IntelligentInsights />
        </div>
      </div>
    </div>
  )
}
