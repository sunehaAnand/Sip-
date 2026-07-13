import ContentSubNav from '@/components/content/ContentSubNav'

export default function ContentLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-full overflow-hidden">
      <ContentSubNav />
      <div className="flex-1 overflow-hidden">
        {children}
      </div>
    </div>
  )
}
