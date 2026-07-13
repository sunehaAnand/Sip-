import ProductionSubNav from '@/components/production/ProductionSubNav'

export default function ProductionLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-full overflow-hidden">
      <ProductionSubNav />
      <div className="flex-1 overflow-hidden">{children}</div>
    </div>
  )
}
