/* M12 Posting Decision — Analytics > Posting Decisions.
   Before an episode cleared by the Broadcast Approval Board can be
   scheduled, the publisher must log a Posting Decision: a justification,
   the platforms it's going out on, and a priority. Emergency overrides that
   bypass the Approval Board require a secondary Editorial Lead approval.
   Every decision is logged permanently (F5) and cannot be edited. */

import { PLATFORMS, CLEARED_EPISODES, type Platform, type ClearedEpisode } from './broadcastSchedule'

export { PLATFORMS, CLEARED_EPISODES }
export type { Platform, ClearedEpisode }

export const JUSTIFICATION_REASONS = [
  'Breaking News',
  'Editorial Value',
  'Scheduled Content',
  'Contractual Obligation',
  'Audience Request',
  'Evergreen Content',
  'Other',
] as const
export type JustificationReason = typeof JUSTIFICATION_REASONS[number]

export const PRIORITIES = ['Urgent', 'High', 'Normal', 'Low'] as const
export type Priority = typeof PRIORITIES[number]

export const OVERRIDE_TYPES = [
  'Editorial emergency',
  'Breaking news exception',
  'Technical error recovery',
] as const
export type OverrideType = typeof OVERRIDE_TYPES[number]

export const CURRENT_USER = 'Sarah Mitchel'
export const EDITORIAL_LEAD = "Jyothi Ma'am"
export const TODAY_LABEL = 'Jul 6, 2026'

export type OverrideStatus = 'pending' | 'approved' | 'rejected'

export interface OverrideInfo {
  reason: string
  type: OverrideType
  status: OverrideStatus
  resolvedBy?: string
  resolvedAt?: string
}

export type DecisionStatus = 'Logged' | 'Pending Override Approval' | 'Override Rejected'

export interface PostingDecision {
  id: string
  episodeId: string
  episodeTitle: string
  justification: JustificationReason
  otherJustificationText?: string
  description: string
  platforms: Platform[]
  priority: Priority
  decidedBy: string
  decidedAt: string
  override?: OverrideInfo
  status: DecisionStatus
}

export const DECISION_HISTORY_SEED: PostingDecision[] = [
  {
    id: 'pd-1', episodeId: 'EP.039', episodeTitle: 'Water Crisis',
    justification: 'Breaking News',
    description: 'Municipal water-supply cut affecting 4 zones broke overnight — publishing ahead of the regular slot to stay ahead of the news cycle.',
    platforms: ['YouTube', 'X (Twitter)', 'WhatsApp Channel'],
    priority: 'Urgent', decidedBy: 'Sarah Mitchel', decidedAt: 'Jul 6, 7:10 AM',
    status: 'Logged',
  },
  {
    id: 'pd-2', episodeId: 'EP.035', episodeTitle: 'Shamirpet Stories',
    justification: 'Scheduled Content',
    description: 'Regular Friday documentary slot — no timing changes, standard platform mix.',
    platforms: ['YouTube', 'Instagram', 'Facebook', 'Spotify'],
    priority: 'Normal', decidedBy: 'Sarah Mitchel', decidedAt: 'Jul 4, 9:00 AM',
    status: 'Logged',
  },
  {
    id: 'pd-3', episodeId: 'EP.033', episodeTitle: 'Evidence Table',
    justification: 'Editorial Value',
    description: 'Panel discussion on judicial backlog — high editorial priority per this week\'s editorial meeting notes.',
    platforms: ['YouTube', 'LinkedIn', 'X (Twitter)'],
    priority: 'High', decidedBy: 'Sarah Mitchel', decidedAt: 'Jul 3, 4:20 PM',
    override: { reason: 'Legal flag on segment 2 was still open when this needed to go out ahead of a competing outlet\'s story; Approval Board Gate 1 had not yet completed.', type: 'Editorial emergency', status: 'approved', resolvedBy: "Jyothi Ma'am", resolvedAt: 'Jul 3, 4:45 PM' },
    status: 'Logged',
  },
  {
    id: 'pd-4', episodeId: 'EP.041', episodeTitle: 'Body Lab EP12',
    justification: 'Audience Request',
    description: 'Repeated audience requests via comments/DMs for a follow-up on the nutrition segment from EP10.',
    platforms: ['YouTube', 'Instagram', 'Instagram Reels'],
    priority: 'Low', decidedBy: 'Sarah Mitchel', decidedAt: 'Jul 2, 11:15 AM',
    status: 'Logged',
  },
]

export function emptyOverride(): OverrideInfo {
  return { reason: '', type: 'Editorial emergency', status: 'pending' }
}
