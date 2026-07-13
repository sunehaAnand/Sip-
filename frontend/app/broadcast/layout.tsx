import BroadcastSubNav from '@/components/broadcast/BroadcastSubNav'

export default function BroadcastLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-full min-h-0 overflow-hidden">
      <BroadcastSubNav />
      <div className="flex-1 min-h-0 overflow-hidden">{children}</div>
    </div>
  )
}
