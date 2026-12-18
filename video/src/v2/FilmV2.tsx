import React from 'react'
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useVideoConfig } from 'remotion'
import { C, SANS } from './kit'
import { Build, Conflict, End, FiveApps, Held, HonestRed, Hook, How, Inferred, Person, Prompt, Rewind, WhyNow, Wrong } from './scenes'

// The v2 cut: animated app mockups, one treatment per scene. Durations in seconds.
const SCENES: { id: string; dur: number; C: React.FC<{ dur: number }>; music?: number }[] = [
  { id: '01-hook', dur: 2.4, C: Hook },
  { id: '02-prompt', dur: 3.9, C: Prompt },
  { id: '03-five-apps', dur: 7.0, C: FiveApps },
  { id: '04-held', dur: 4.2, C: Held },
  { id: '05-person', dur: 4.2, C: Person },
  { id: '06-wrong-client', dur: 2.4, C: Wrong, music: 0 },
  { id: '07-rewind', dur: 11.0, C: Rewind },
  { id: '08-conflict', dur: 5.0, C: Conflict },
  { id: '09-inferred', dur: 4.6, C: Inferred },
  { id: '10-honest-red', dur: 4.2, C: HonestRed },
  { id: '11-how', dur: 4.2, C: How },
  { id: '12-grok-build', dur: 4.2, C: Build },
  { id: '13-why-now', dur: 4.0, C: WhyNow },
  { id: '14-end', dur: 5.5, C: End },
]

const STARTS = SCENES.reduce<number[]>((acc, s, i) => [...acc, i === 0 ? 0 : acc[i - 1] + SCENES[i - 1].dur], [])
export const V2_TOTAL_SEC = SCENES.reduce((n, s) => n + s.dur, 0)
export const V2_SCENES = SCENES.map((s, i) => ({ id: s.id, start: STARTS[i], dur: s.dur }))

const MUSIC = 0.4

export const StrgzFilmV2: React.FC = () => {
  const { fps } = useVideoConfig()
  const total = Math.round(V2_TOTAL_SEC * fps)
  const silent = SCENES.map((s, i) => ({ s, i })).filter(({ s }) => s.music === 0)
  const volume = (f: number) => {
    const t = f / fps
    let v = MUSIC
    for (const { s, i } of silent) {
      const a = STARTS[i]
      const b = a + s.dur
      // Hard drop on the cut, swell back in over the next scene's first half second.
      if (t >= a && t < b) v = 0
      else if (t >= b && t < b + 0.5) v = MUSIC * interpolate(t, [b, b + 0.5], [0, 1])
    }
    return v * interpolate(f, [0, 6, total - 50, total], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  }
  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: SANS }}>
      <Audio src={staticFile('audio/bed-obsidian.wav')} volume={volume} />
      {SCENES.map((s, i) => {
        const from = Math.round(STARTS[i] * fps)
        const to = Math.round((STARTS[i] + s.dur) * fps)
        return (
          <Sequence key={s.id} from={from} durationInFrames={to - from} name={s.id}>
            <s.C dur={s.dur} />
          </Sequence>
        )
      })}
    </AbsoluteFill>
  )
}
