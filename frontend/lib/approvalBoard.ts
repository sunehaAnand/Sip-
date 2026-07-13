/* M10 Broadcast Approval — Broadcast > Approval Board.
   The 3-gate clearance state machine: Legal → Editorial → Management.
   Nothing is scheduled until all 3 gates pass. Each gate has a 48h SLA
   window (reminder at 36h, escalation at 48h). Decisions write an F5 audit
   entry and fire an F2 notification to the relevant role. */

export type Gate = 'legal' | 'editorial' | 'management'

export interface ChecklistItem {
  id: string
  label: string
}

export const GATE_CHECKLISTS: Record<Gate, ChecklistItem[]> = {
  legal: [
    { id: 'l1', label: 'No defamation or unverified claims' },
    { id: 'l2', label: 'No copyright violations (music, footage, images)' },
    { id: 'l3', label: 'Guest consent forms on file' },
    { id: 'l4', label: 'No sub-judice content (active court cases)' },
    { id: 'l5', label: 'Sensitive subject handling compliant' },
  ],
  editorial: [
    { id: 'e1', label: 'Tone and language appropriate' },
    { id: 'e2', label: 'Politikos editorial standards met' },
    { id: 'e3', label: 'Facts verified against Data Bank' },
    { id: 'e4', label: 'Guest representation balanced' },
    { id: 'e5', label: 'Telugu language quality correct' },
    { id: 'e6', label: 'No bias or misrepresentation' },
  ],
  management: [
    { id: 'm1', label: 'Strategic alignment with Politikos positioning' },
    { id: 'm2', label: 'Right timing to publish this week' },
    { id: 'm3', label: 'Platform selection approved' },
    { id: 'm4', label: 'No reputational risk' },
    { id: 'm5', label: 'Resource and budget cleared' },
  ],
}

export const GATE_LABEL: Record<Gate, string> = {
  legal: 'Legal', editorial: 'Editorial', management: 'Management',
}
export const GATE_NUMBER: Record<Gate, string> = {
  legal: 'Gate 1', editorial: 'Gate 2', management: 'Gate 3',
}
export const GATE_ORDER: Gate[] = ['legal', 'editorial', 'management']

export const REVIEWER_POOL: Record<Gate, string[]> = {
  legal: ['J. Torres', 'M. Chen', 'A. Nair'],
  editorial: ["Jyothi Ma'am", 'S. Reddy (Backup Editor)'],
  management: ['Venu Sir', 'Ravi Sir'],
}

export const SLA_WINDOW_HOURS = 48
export const SLA_REMINDER_HOURS = 36

export type CardStatus = 'in_review' | 'flagged' | 'on_hold'

export interface EpisodeCard {
  id: string
  ep: string
  title: string
  type: string
  duration: string
  gate: Gate
  hoursInGate: number
  reviewer: string
  status: CardStatus
  slaPaused?: boolean
  escalated?: boolean
  readyTag?: boolean
  checklist: Record<string, boolean>
  notes: string
  holdNote?: string
  flagReason?: string
}

export const CARDS_SEED: EpisodeCard[] = [
  {
    id: 'c-042', ep: 'EP.042', title: 'Urban Pulse', type: 'Doc', duration: '45 min',
    gate: 'legal', hoursInGate: 28, reviewer: 'J. Torres', status: 'in_review',
    checklist: {}, notes: '',
  },
  {
    id: 'c-044', ep: 'EP.044', title: 'Tech Tomorrow', type: 'Doc', duration: '32 min',
    gate: 'legal', hoursInGate: 0, reviewer: 'M. Chen', status: 'in_review',
    checklist: {}, notes: '',
  },
  {
    id: 'c-039', ep: 'EP.039', title: 'Water Crisis', type: 'Doc', duration: '38 min',
    gate: 'editorial', hoursInGate: 52, reviewer: "Jyothi Ma'am", status: 'in_review',
    checklist: {}, notes: '',
  },
  {
    id: 'c-041', ep: 'EP.041', title: 'Body Lab EP12', type: 'Game Show', duration: '28 min',
    gate: 'editorial', hoursInGate: 6, reviewer: "Jyothi Ma'am", status: 'in_review',
    checklist: {}, notes: '',
  },
  {
    id: 'c-035', ep: 'EP.035', title: 'Shamirpet Stories', type: 'Doc', duration: '52 min',
    gate: 'management', hoursInGate: 10, reviewer: 'Venu Sir', status: 'in_review', readyTag: true,
    checklist: {}, notes: '',
  },
  {
    id: 'c-033', ep: 'EP.033', title: 'Evidence Table', type: 'Panel', duration: '55 min',
    gate: 'management', hoursInGate: 14, reviewer: 'Ravi Sir', status: 'flagged', slaPaused: true,
    flagReason: 'Held for external legal opinion — defamation claim raised on segment 2 re-cut.',
    checklist: {}, notes: '',
  },
]

export interface AuditEvent {
  event: string
  by: string
  at: string
  isSystem?: boolean
}

export const AUDIT_SEED: AuditEvent[] = [
  { event: 'EP.042 Urban Pulse — Post-Production QC 9/9 items PASS — auto-entered Approval Board at Gate 1 (Legal)', by: 'System', at: 'Jul 4, 3:40 AM', isSystem: true },
  { event: 'F2: Notification sent to Legal team — "EP.042 Urban Pulse ready for legal review"', by: 'System', at: 'Jul 4, 3:41 AM', isSystem: true },
  { event: 'EP.033 Evidence Table — flagged at Management for external legal opinion, SLA paused', by: 'Ravi Sir', at: 'Jul 3, 6:10 PM' },
]

export function formatSlaLabel(c: EpisodeCard): { text: string; tone: 'red' | 'amber' | 'green' | 'slate' } {
  if (c.status === 'flagged') return { text: '🚩 Flagged', tone: 'red' }
  if (c.status === 'on_hold') return { text: '⏸ On Hold', tone: 'amber' }
  if (c.readyTag) return { text: '✅ Ready', tone: 'green' }
  if (c.hoursInGate === 0) return { text: 'Just submitted', tone: 'slate' }
  if (c.hoursInGate >= SLA_WINDOW_HOURS) return { text: `${c.hoursInGate - SLA_WINDOW_HOURS}h overdue`, tone: 'red' }
  /* Past the halfway point of the window gets a visual nudge; the 36h mark separately fires the SLA reminder notification. */
  if (c.hoursInGate >= SLA_WINDOW_HOURS / 2) return { text: `⚠️ ${SLA_WINDOW_HOURS - c.hoursInGate}h left`, tone: 'amber' }
  return { text: `${SLA_WINDOW_HOURS - c.hoursInGate}h left`, tone: 'slate' }
}

export function formatSubmitted(hoursInGate: number): string {
  if (hoursInGate === 0) return 'Just submitted'
  if (hoursInGate < 24) return `Submitted ${hoursInGate}h ago`
  return `Submitted ${Math.round(hoursInGate / 24)}d ago`
}
