/* Shared M07 script-creation types, option lists, and auto-value helpers.
   Used by the "New Script" overlay in both Content > Scripts and
   Production > Pre-Production's per-episode Script tab. */

export type ScriptStage = 'Outline' | 'Draft 1' | 'Draft 2' | 'Review' | 'Approval' | 'Final' | 'Locked'
export type ScriptStatus = 'In Progress' | 'Blocked' | 'On Hold' | 'Completed'
export type DocumentType = 'Research' | 'Legal' | 'Guest Bio' | 'Reference' | 'Other'

export const STAGES: ScriptStage[] = ['Outline', 'Draft 1', 'Draft 2', 'Review', 'Approval', 'Final', 'Locked']
export const STATUS_OPTIONS: ScriptStatus[] = ['In Progress', 'Blocked', 'On Hold', 'Completed']
export const DOCUMENT_TYPES: DocumentType[] = ['Research', 'Legal', 'Guest Bio', 'Reference', 'Other']
export const FORMAT_TYPES = [
  'Interview', 'Panel Discussion', 'Documentary', 'Talk Show', 'Magazine Show',
  'Breaking News', 'Explainer', 'Game Show', 'Debate',
]
export const LANGUAGES = ['Telugu', 'English', 'Hindi', 'Tamil', 'Urdu', 'Other']
export const WRITERS = ['S. Mitchel', 'J. Chen', 'M. Lee', 'A. Osei', 'Asura']
export const EDITORS = ['Abhinaya', 'R. Fernandes', 'K. Iyer', 'T. Reyes']

export const CURRENT_USER = 'Shanmukha'

/** Editable fields on the New Script overlay. */
export interface ScriptFormInput {
  scriptName: string
  showName: string
  episodeNumber: string
  seasonNumber: string
  language: string
  concept: string
  formatType: string
  totalDurationMin: string
  directorsNotes: string
  assignedWriter: string
  assignedEditor: string
  currentStage: ScriptStage
  documentFileName: string
  documentType: DocumentType | ''
  scriptDueDate: string
  airDate: string
  status: ScriptStatus
}

export const EMPTY_SCRIPT_FORM: ScriptFormInput = {
  scriptName: '', showName: '', episodeNumber: '', seasonNumber: '',
  language: 'Telugu', concept: '', formatType: '', totalDurationMin: '',
  directorsNotes: '', assignedWriter: '', assignedEditor: '', currentStage: 'Draft 1',
  documentFileName: '', documentType: '', scriptDueDate: '', airDate: '', status: 'In Progress',
}

/** System-computed fields, resolved at creation time (never user-entered). */
export interface ScriptAutoFields {
  id: string
  createdBy: string
  createdOn: string
  version: string
  lastUpdated: string
  wordCount: number
}

export function nextScriptId(existingCount: number): string {
  return `SCR-${String(existingCount + 43).padStart(4, '0')}`
}

export function formatCreatedOn(at: Date = new Date()): string {
  return at.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
}

export function formatLastUpdated(at: Date = new Date()): string {
  return `Today ${at.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true })}`
}

export function makeAutoFields(existingCount: number): ScriptAutoFields {
  const now = new Date()
  return {
    id: nextScriptId(existingCount),
    createdBy: CURRENT_USER,
    createdOn: formatCreatedOn(now),
    version: 'v1.0',
    lastUpdated: formatLastUpdated(now),
    wordCount: 0,
  }
}
