import vo from '../../public/vo/vo.json'

// Scene lengths: at least the visual minimum, stretched to fit the scene's voice-over line.
export type VoLine = { file: string; at: number; dur: number; text: string; words: { w: string; start: number; end: number }[] }
export const VO = vo as unknown as Record<string, VoLine>

const MIN: Record<string, number> = {
  '01-hook': 2.4,
  '02-prompt': 3.9,
  '03-five-apps': 7.0,
  '04-held': 4.2,
  '05-person': 4.2,
  '06-wrong-client': 3.6,
  '07-rewind': 11.0,
  '08-conflict': 5.0,
  '09-inferred': 4.6,
  '10-honest-red': 4.2,
  '11-how': 4.2,
  '12-grok-build': 4.2,
  '13-why-now': 4.0,
  '14-end': 5.5,
}
// Breath after the line before the cut (the end card holds longer).
const TAIL: Record<string, number> = { '14-end': 1.9, '06-wrong-client': 0.35 }

export const SCENE_IDS = Object.keys(MIN)
export const DUR: Record<string, number> = Object.fromEntries(
  SCENE_IDS.map((id) => {
    const v = VO[id]
    const need = v ? v.at + v.dur + (TAIL[id] ?? 0.3) : 0
    return [id, Math.round(Math.max(MIN[id], need) * 30) / 30]
  }),
)

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9+]/g, '')

/** Seconds into scene `id` where its line says `word` (the nth time), or `fallback` when there is no line. */
export function at(id: string, word: string, fallback: number, nth = 0, edge: 'start' | 'end' = 'start'): number {
  const v = VO[id]
  if (!v) return fallback
  const hits = v.words.filter((x) => norm(x.w) === norm(word))
  const h = hits[nth]
  if (!h) return fallback
  return v.at + (edge === 'start' ? h.start : h.end)
}

/** Seconds into scene `id` where its line ends. */
export const lineEnd = (id: string, fallback: number) => (VO[id] ? VO[id].at + VO[id].dur : fallback)
