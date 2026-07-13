import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type ApiEquipmentType = 'camera' | 'microphone' | 'lighting' | 'tripod' | 'switcher' | 'monitor' | 'cable_kit'
export type ApiEquipmentStatus = 'available' | 'in_repair' | 'retired'

export interface ApiEquipmentItem {
  id: string
  name: string
  equipment_type: ApiEquipmentType
  serial_number: string | null
  status: ApiEquipmentStatus
  notes: string | null
}

export interface ApiEquipmentBooking {
  id: string
  equipment_item_id: string
  show_brief_id: string
  call_time: string
  wrap_time: string
  notes: string | null
  booked_by: string
  created_at: string
  updated_at: string
}

/** Global equipment catalog — not per-brief. */
export function useEquipmentCatalog() {
  return useQuery({
    queryKey: ['equipment-catalog'],
    queryFn: () => apiFetch<ApiEquipmentItem[]>('/equipment'),
  })
}

/** All bookings across every equipment item, for one show brief. */
export function useEquipmentBookingsForBrief(briefId: string | null) {
  return useQuery({
    queryKey: ['equipment-bookings', briefId],
    queryFn: () => apiFetch<ApiEquipmentBooking[]>(`/show-briefs/${briefId}/equipment-bookings`),
    enabled: !!briefId,
  })
}

export function useCreateEquipmentBooking() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ equipmentItemId, ...input }: { equipmentItemId: string; show_brief_id: string; call_time: string; wrap_time: string; notes?: string }) =>
      apiFetch<ApiEquipmentBooking>(`/equipment/${equipmentItemId}/bookings`, { method: 'POST', body: JSON.stringify(input) }),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ['equipment-bookings', vars.show_brief_id] })
    },
  })
}

export function useDeleteEquipmentBooking() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ equipmentItemId, bookingId }: { equipmentItemId: string; bookingId: string; briefId: string }) =>
      apiFetch(`/equipment/${equipmentItemId}/bookings/${bookingId}`, { method: 'DELETE' }),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ['equipment-bookings', vars.briefId] })
    },
  })
}
