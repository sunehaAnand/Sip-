import PlatformSubNav from '@/components/platform/PlatformSubNav'

export default function PlatformLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-full overflow-hidden">
      <PlatformSubNav />
      <div className="flex-1 overflow-hidden">{children}</div>
    </div>
  )
}
