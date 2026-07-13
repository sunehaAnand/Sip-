/* Shared M07/M08 production context and equipment rosters.
   Single source of truth for "which episodes are shooting today" (multiple
   shows can be in production in parallel, on different studios/dates) and
   their gear lists, so Pre-Production (booking-time view) and Production Day
   (live-shoot view) never show two different, disconnected mock datasets
   for the same episode. */

export interface ProductionDayEpisode {
  id: string
  showId: string
  showTitle: string
  format: string
  category: string
  season: string
  episodeNumber: number
  episodeTitle: string
  shootDate: string
  studio: string
  thumb: string
  director: string
}

export const TODAY_LABEL = 'Jul 20, 2026'

/** Episodes whose Pre-Production is cleared and shoot date is today —
 *  more than one show can be filming in parallel on different studios. */
export const TODAY_SHOOTS: ProductionDayEpisode[] = [
  {
    id: 'UP-S2E02', showId: 'UP', showTitle: 'Urban Pulse',
    format: 'Documentary', category: 'Society & Culture', season: 'Season 2',
    episodeNumber: 2, episodeTitle: 'Urban Pulse — City Beat',
    shootDate: TODAY_LABEL, studio: 'Studio A',
    thumb: 'bg-gradient-to-br from-amber-400 to-orange-500', director: 'J. Chen',
  },
  {
    id: 'WGS-S2E03', showId: 'WGS', showTitle: 'Wellness Game Show',
    format: 'Game Show', category: 'Health & Lifestyle', season: 'Season 2',
    episodeNumber: 3, episodeTitle: 'Stress Detox Games',
    shootDate: TODAY_LABEL, studio: 'Studio B',
    thumb: 'bg-gradient-to-br from-green-400 to-teal-500', director: 'A. Rao',
  },
]

export interface PastShoot extends ProductionDayEpisode {
  scenesComplete: number
  scenesTotal: number
  incidentsLogged: number
  signedOffBy: string
}

/** Episodes that already completed their shoot day — now in Post-Production. */
export const PAST_SHOOTS: PastShoot[] = [
  {
    id: 'UP-S2E01', showId: 'UP', showTitle: 'Urban Pulse',
    format: 'Documentary', category: 'Society & Culture', season: 'Season 2',
    episodeNumber: 1, episodeTitle: 'Tech Revolution',
    shootDate: 'Jul 5, 2026', studio: 'Studio A',
    thumb: 'bg-gradient-to-br from-amber-400 to-orange-500', director: 'J. Chen',
    scenesComplete: 6, scenesTotal: 6, incidentsLogged: 1, signedOffBy: 'J. Chen',
  },
  {
    id: 'WGS-S2E02', showId: 'WGS', showTitle: 'Wellness Game Show',
    format: 'Game Show', category: 'Health & Lifestyle', season: 'Season 2',
    episodeNumber: 2, episodeTitle: 'Sleep & Recovery Sprint',
    shootDate: 'Jun 28, 2026', studio: 'Studio B',
    thumb: 'bg-gradient-to-br from-green-400 to-teal-500', director: 'A. Rao',
    scenesComplete: 5, scenesTotal: 5, incidentsLogged: 0, signedOffBy: 'A. Rao',
  },
  {
    id: 'WGS-S2E01', showId: 'WGS', showTitle: 'Wellness Game Show',
    format: 'Game Show', category: 'Health & Lifestyle', season: 'Season 2',
    episodeNumber: 1, episodeTitle: 'Mindful Eating Challenge',
    shootDate: 'Jun 20, 2026', studio: 'Studio B',
    thumb: 'bg-gradient-to-br from-green-400 to-teal-500', director: 'A. Rao',
    scenesComplete: 5, scenesTotal: 5, incidentsLogged: 2, signedOffBy: 'A. Rao',
  },
]

/** Every episode whose Production Day is marked COMPLETE — visible in
 *  Post-Production so an editor can pick which show to work on next. */
export const POST_PRODUCTION_QUEUE: ProductionDayEpisode[] = PAST_SHOOTS

export type EquipCategory = 'Cameras' | 'Audio' | 'Lighting' | 'Other'

export interface EquipmentBooking {
  id: string
  name: string
  category: EquipCategory
  assignment: string
  conflict: boolean
  conflictDetail?: string
  /** Booked for the day but not needed unless something else fails (e.g. backup gear). */
  standby?: boolean
}

/** Gear list per episode — booked in Pre-Production, then tracked live in
 *  Production Day. Same items, same conflicts, in both places. */
export const EQUIPMENT_BY_EPISODE: Record<string, EquipmentBooking[]> = {
  'UP-S2E02': [
    { id: 'cam-a',      name: 'ARRI ALEXA 35 — A-Cam',        category: 'Cameras',  assignment: 'Studio A · Scene 3',      conflict: false },
    { id: 'cam-b',      name: 'Sony FX9 — B-Cam',             category: 'Cameras',  assignment: 'Studio A · Handheld',     conflict: false },
    { id: 'cam-c',      name: 'DJI Ronin 4D — C-Cam',         category: 'Cameras',  assignment: 'Studio A',                conflict: true, conflictDetail: 'Double-booked: SC3 + SC4' },
    { id: 'aud-boom',   name: 'Sennheiser MKH50 — Boom',      category: 'Audio',    assignment: 'Studio A · Op: M. Reyes', conflict: false },
    { id: 'aud-lav',    name: 'Rode Wireless GO II — Lav',    category: 'Audio',    assignment: 'Battery 12% — replacing', conflict: false },
    { id: 'light-key',  name: 'Aputure 600D — Key Light',     category: 'Lighting', assignment: 'Studio A · Scene 3',      conflict: false },
    { id: 'light-fill', name: 'Skypanel S60 — Fill',          category: 'Lighting', assignment: 'Studio A · Scene 3',      conflict: false },
    { id: 'other-tp',   name: 'Teleprompter Rig',             category: 'Other',    assignment: 'Studio A · Anchor desk',  conflict: false },
    { id: 'other-iem',  name: 'Wireless IEM Pack — Director', category: 'Other',    assignment: 'Studio A',                conflict: true, conflictDetail: 'Assigned to two crew simultaneously' },
    { id: 'other-ssd',  name: 'Backup Recorder — SSD A2',     category: 'Other',    assignment: 'Standby — not in use',    conflict: false, standby: true },
  ],
  'WGS-S2E03': [
    { id: 'cam-d',     name: 'Sony FX6 — A-Cam',           category: 'Cameras',  assignment: 'Studio B · Game Floor',   conflict: false },
    { id: 'cam-e',     name: 'Sony FX3 — B-Cam',           category: 'Cameras',  assignment: 'Studio B · Crane',        conflict: false },
    { id: 'aud-host',  name: 'DPA Headset Mic — Host',     category: 'Audio',    assignment: 'Studio B · Host',         conflict: false },
    { id: 'aud-cont',  name: 'Shure Contestant Mic Set',   category: 'Audio',    assignment: 'Studio B',                conflict: true, conflictDetail: 'Same mic pack booked for both contestants' },
    { id: 'light-gf',  name: 'LED Panel Wall — Game Floor',category: 'Lighting', assignment: 'Studio B · Game Floor',   conflict: false },
    { id: 'other-buz', name: 'Buzzer / Scoring Rig',       category: 'Other',    assignment: 'Studio B · Game Floor',   conflict: false, standby: true },
  ],
}

/** M07 booking-stage status: what Pre-Production shows before the shoot starts. */
export type BookingStatus = 'Booked' | 'Available' | 'Conflict' | 'Pending'
export function getBookingStatus(item: EquipmentBooking): BookingStatus {
  if (item.conflict) return 'Conflict'
  if (item.standby) return 'Pending'
  return 'Booked'
}

/** M08 live-shoot status: what Production Day shows once cameras are rolling. */
export type LiveEquipStatus = 'ACTIVE' | 'OK' | 'CONFLICT' | 'OFFLINE'
export function getLiveStatus(item: EquipmentBooking): LiveEquipStatus {
  if (item.conflict) return 'CONFLICT'
  if (item.standby) return 'OFFLINE'
  return item.category === 'Audio' ? 'OK' : 'ACTIVE'
}
