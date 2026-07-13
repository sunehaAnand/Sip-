import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type OnCameraComfort = 'low' | 'medium' | 'high'

export interface ApiGuestProfile {
  id: string
  name: string
  title: string
  domain_expertise: string[]
  social_presence: string
  previous_appearances: number
  on_camera_comfort: OnCameraComfort
  language_preference: string
  email: string | null
  whatsapp_phone: string | null
}

export interface RankedGuest {
  guest: ApiGuestProfile
  match_score: number
  justification: string
}

export interface GuestRecommendationResponse {
  ranked_guests: RankedGuest[]
  confidence: number
}

export function useRecommendGuests() {
  return useMutation({
    mutationFn: (input: { topic: string; episode_number: number; angle: string }) =>
      apiFetch<GuestRecommendationResponse>('/guests/recommend', {
        method: 'POST',
        body: JSON.stringify({ ...input, past_guest_ids: [] }),
      }),
  })
}

/* ── Guest roster (global, not per-brief) ──────────────────── */

export interface GuestProfileInput {
  name: string
  title: string
  domain_expertise: string[]
  social_presence: string
  previous_appearances?: number
  on_camera_comfort: OnCameraComfort
  language_preference: string
  email?: string
  whatsapp_phone?: string
}

export function useGuestProfiles() {
  return useQuery({
    queryKey: ['guests'],
    queryFn: () => apiFetch<ApiGuestProfile[]>('/guests'),
  })
}

export function useCreateGuestProfile() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: GuestProfileInput) => apiFetch<ApiGuestProfile>('/guests', { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['guests'] }),
  })
}

/** Fire-and-forget — the backend has no persisted "confirmed for this brief"
 * record, just a notification trigger. There is no list of which guests are
 * linked to a given brief; this only sends the request. */
export function useRequestGuestConfirmation() {
  return useMutation({
    mutationFn: ({ briefId, guestId }: { briefId: string; guestId: string }) =>
      apiFetch<{ status: string }>(`/show-briefs/${briefId}/guests/${guestId}/request-confirmation`, { method: 'POST' }),
  })
}

/* ── Guest question bank (per guest, not per-brief) ─────────── */

export type QuestionCategory = 'icebreaker' | 'background' | 'core_topic' | 'challenging' | 'closing'
export const QUESTION_CATEGORIES: QuestionCategory[] = ['icebreaker', 'background', 'core_topic', 'challenging', 'closing']

export interface ApiGuestQuestion {
  id: string
  guest_profile_id: string
  category: QuestionCategory
  text: string
  notes: string | null
  order_index: number
  created_by: string
  created_at: string
  updated_at: string
}

export function useGuestQuestions(guestId: string | null) {
  return useQuery({
    queryKey: ['guest-questions', guestId],
    queryFn: () => apiFetch<ApiGuestQuestion[]>(`/guests/${guestId}/questions`),
    enabled: !!guestId,
  })
}

export function useCreateGuestQuestion(guestId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { category: QuestionCategory; text: string; notes?: string; order_index?: number }) =>
      apiFetch<ApiGuestQuestion>(`/guests/${guestId}/questions`, { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['guest-questions', guestId] }),
  })
}
