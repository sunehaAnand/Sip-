import { Clock, Layers, Archive, Sparkles } from 'lucide-react'

interface FormatCardProps {
  icon: string
  name: string
  description: string
  formatType: string
  version: string
  duration: string
  segments: number
  archived?: boolean
  onOpen?: () => void
  /** Present only on the single AI-recommended card when arriving from Trends. */
  aiRecommended?: boolean
  aiJustification?: string
  aiConfidence?: number
}

export default function FormatCard({
  icon, name, description, formatType, version,
  duration, segments,
  archived = false, onOpen,
  aiRecommended, aiJustification, aiConfidence,
}: FormatCardProps) {
  return (
    <div className={`bg-white rounded-xl shadow-sm flex flex-col overflow-hidden border transition-shadow hover:shadow-md ${
      aiRecommended ? 'border-amber-500 border-l-4' : 'border-slate-200'
    } ${archived ? 'opacity-60' : ''}`}>
      {/* Header */}
      <div className="p-4 flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="w-9 h-9 rounded-lg bg-slate-100 flex items-center justify-center text-xl shrink-0">
            {icon}
          </div>
          <div>
            <div className="flex items-center gap-1.5 flex-wrap">
              <h3 className="text-[13px] font-semibold text-slate-900 leading-snug">{name}</h3>
              {archived && (
                <span className="inline-flex items-center gap-0.5 text-[8px] font-bold text-slate-500 bg-slate-100 rounded px-1.5 py-0.5">
                  <Archive className="w-2.5 h-2.5" /> Archived
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-400 mt-0.5">{description}</p>
          </div>
        </div>
        <div className="flex flex-col items-end gap-1 shrink-0">
          <span className="text-[10px] font-bold bg-slate-800 text-white px-2 py-0.5 rounded">
            {version}
          </span>
          {aiRecommended && (
            <span className="text-[10px] font-bold px-2 py-0.5 rounded"
              style={{ backgroundColor: '#723d46', color: 'white' }}>
              AI Recommended
            </span>
          )}
        </div>
      </div>

      {/* Meta */}
      <div className="px-4 flex items-center gap-4 text-[10px] text-slate-400">
        <span className="flex items-center gap-1"><Clock className="w-3 h-3" />{duration}</span>
        <span className="flex items-center gap-1"><Layers className="w-3 h-3" />{segments} segments</span>
        <span className="text-slate-300">·</span>
        <span className="truncate">{formatType}</span>
      </div>

      {/* AI justification — only on the recommended card */}
      {aiRecommended && aiJustification && (
        <div className="px-4 mt-3">
          <div className="flex items-start gap-1.5 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5">
            <Sparkles className="w-3 h-3 text-amber-600 shrink-0 mt-0.5" />
            <p className="text-[10px] text-amber-800 leading-snug">
              {aiJustification} {aiConfidence !== undefined && <span className="font-semibold">({aiConfidence}% confidence)</span>}
            </p>
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="px-4 py-3 mt-3 border-t border-slate-100 flex items-center justify-end">
        <button
          onClick={onOpen}
          className="text-[11px] font-medium text-slate-600 border border-slate-200 rounded px-3 py-1 hover:bg-slate-50 hover:border-slate-300 transition-colors flex items-center gap-1"
        >
          Open <span>›</span>
        </button>
      </div>
    </div>
  )
}
