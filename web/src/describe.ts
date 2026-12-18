// Turns a journal row into the plain sentence the history list shows (references/design.md, Copy):
// past tense, names the real thing, no tool names or raw IDs.
import type { Action, Colour, Status } from './api'

const PAST: Record<string, string> = {
  add: 'Added',
  archive: 'Archived',
  assign: 'Assigned',
  book: 'Booked',
  cancel: 'Canceled',
  charge: 'Charged',
  close: 'Closed',
  comment: 'Commented',
  create: 'Created',
  delete: 'Deleted',
  edit: 'Edited',
  email: 'Emailed',
  invite: 'Invited',
  move: 'Moved',
  open: 'Opened',
  post: 'Posted',
  push: 'Pushed',
  remove: 'Removed',
  rename: 'Renamed',
  reply: 'Replied',
  schedule: 'Scheduled',
  send: 'Sent',
  update: 'Updated',
}

const RAW_ID = /^[A-Z0-9]{8,}$/

function str(v: unknown): string | null {
  return typeof v === 'string' && v.trim() ? v.trim() : null
}

function pastTense(text: string): string {
  const m = text.match(/^(\w+)\b(.*)$/)
  if (!m) return text
  const verb = PAST[m[1].toLowerCase()]
  return verb ? verb + m[2] : text.charAt(0).toUpperCase() + text.slice(1)
}

/** "2026-12-19T09:00:00+01:00" → "Sat 19 Dec, 09:00"; anything else is left as written. */
function niceWhen(when: string): string {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(when)) return when
  const d = new Date(when)
  if (Number.isNaN(d.getTime())) return when
  const day = d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
  const time = d.toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', hour12: false })
  return `${day}, ${time}`
}

export function describe(a: Action): string {
  const t = a.title.replace(/\s*\(now\)$/, '').trim()
  const args = (a.args ?? {}) as Record<string, unknown>
  let m: RegExpMatchArray | null

  if (a.tool.startsWith('board_')) {
    const card = str(args.title)
    if (a.tool.includes('create') && card) return `Added “${card}” to the board`
    if (a.tool.includes('move') && card && str(args.column)) return `Moved “${card}” to ${args.column}`
    if (t === a.tool) return 'Changed the project board'
    return pastTense(t.replace(/^Board:\s*/i, ''))
  }
  if (a.tool.includes('create_event')) {
    const [name, when] = t.split(' · ')
    return `Added “${name}” to your calendar` + (when ? `, ${niceWhen(when)}` : '')
  }
  if ((m = t.match(/^Charge (€[\d.,]+) to (.+)$/))) return `Charged ${m[1]} to ${m[2]}`
  if ((m = t.match(/^Charge (.+) (€[\d.,]+)$/))) return `Charged ${m[2]} to ${m[1]}`
  if ((m = t.match(/^Email(?: to)? ([^:]+): (.+)$/))) return `Emailed ${m[1]}: ${m[2]}`
  if ((m = t.match(/^Post in ([^:]+): (.+)$/))) {
    const where = RAW_ID.test(m[1]) ? 'Slack' : m[1]
    return `Posted in ${where}: ${m[2]}`
  }
  if ((m = t.match(/^(#[\w-]+): (.+)$/))) return `Posted in ${m[1]}: ${m[2]}`
  return pastTense(t)
}

export const CLASS_WORD: Record<Colour, string> = {
  green: 'Fully undoable',
  amber: 'Undo leaves a trace',
  red: 'Can only be corrected',
}

/** The status word a row shows; null means "show the undo class instead". */
export function statusWord(a: Action, now: number): string | null {
  const s: Status = a.status
  switch (s) {
    case 'held': {
      if (!a.hold_until) return 'Sends soon'
      const left = Math.max(0, Math.ceil((Date.parse(a.hold_until) - now) / 1000))
      return `Sends in ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`
    }
    case 'pending':
      return 'Needs your OK'
    case 'undoing':
      return 'Undoing…'
    case 'undone':
      return a.verify?.ok ? 'Undone · checked' : 'Undone'
    case 'compensated':
      return 'Corrected'
    case 'blocked':
      return 'Blocked'
    case 'conflict':
      return 'Changed by someone else'
    case 'failed':
      return 'Couldn’t undo'
    default:
      return null
  }
}

export function glyphOf(a: Action): string {
  return a.tool.startsWith('board_') ? 'board' : String(a.service)
}
