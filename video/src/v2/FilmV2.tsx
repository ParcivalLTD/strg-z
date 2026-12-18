import React from 'react'
import { AbsoluteFill, Audio, Sequence, interpolate, staticFile, useVideoConfig } from 'remotion'
import { C, SANS } from './kit'
import { Build, Conflict, End, FiveApps, Held, HonestRed, Hook, How, Inferred, Person, Prompt, Rewind, WhyNow, Wrong } from './scenes'
import { DUR, VO } from './timeline'

// The v2 cut: animated app mockups, one treatment per scene, narrated. Each scene is as long as its
// voice-over line needs (src/v2/timeline.ts); vo/script.json holds the lines.
const SCENES: { id: string; C: React.FC<{ dur: number }> }[] = [
  { id: '01-hook', C: Hook },
  { id: '02-prompt', C: Prompt },
  { id: '03-five-apps', C: FiveApps },
  { id: '04-held', C: Held },
  { id: '05-person', C: Person },
  { id: '06-wrong-client', C: Wrong },
  { id: '07-rewind', C: Rewind },
  { id: '08-conflict', C: Conflict },
  { id: '09-inferred', C: Inferred },
  { id: '10-honest-red', C: HonestRed },
  { id: '11-how', C: How },
  { id: '12-grok-build', C: Build },
  { id: '13-why-now', C: WhyNow },
  { id: '14-end', C: End },
]

const STARTS = SCENES.reduce<number[]>((acc, s, i) => [...acc, i === 0 ? 0 : acc[i - 1] + DUR[SCENES[i - 1].id]], [])
export const V2_TOTAL_SEC = SCENES.reduce((n, s) => n + DUR[s.id], 0)
const startOf = (id: string) => STARTS[SCENES.findIndex((s) => s.id === id)]

// Music: a calm loop under the setup, silence on "Wrong client.", a driving loop from the rewind on.
const WRONG = startOf('06-wrong-client')
const DRIVE = startOf('07-rewind')
const MUSIC = 0.5 // between lines
const UNDER_VO = 0.17 // under narration
const SPEECH = SCENES.filter((s) => VO[s.id]).map((s) => {
  const a = startOf(s.id) + VO[s.id].at
  return [a, a + VO[s.id].dur] as const
})
const duck = (t: number) => {
  let d = 1
  for (const [a, b] of SPEECH) {
    const k = interpolate(t, [a - 0.25, a, b, b + 0.35], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
    d = Math.min(d, 1 - k * (1 - UNDER_VO / MUSIC))
  }
  return d
}

export const StrgzFilmV2: React.FC = () => {
  const { fps } = useVideoConfig()
  const total = Math.round(V2_TOTAL_SEC * fps)
  const calmVol = (f: number) => {
    const t = f / fps
    return MUSIC * duck(t) * interpolate(t, [0, 0.4, WRONG - 0.05, WRONG], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  }
  const driveVol = (f: number) => {
    const t = DRIVE + f / fps
    return MUSIC * duck(t) * interpolate(t, [DRIVE, DRIVE + 0.6, V2_TOTAL_SEC - 2.2, V2_TOTAL_SEC], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
  }
  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: SANS }}>
      <Sequence from={0} durationInFrames={Math.round(WRONG * fps)} name="music-calm">
        <Audio src={staticFile('audio/el-music-calm.mp3')} loop volume={calmVol} />
      </Sequence>
      <Sequence from={Math.round(DRIVE * fps)} durationInFrames={total - Math.round(DRIVE * fps)} name="music-drive">
        <Audio src={staticFile('audio/el-music-drive.mp3')} loop volume={driveVol} />
      </Sequence>
      {SCENES.map((s, i) => {
        const from = Math.round(STARTS[i] * fps)
        const to = Math.round((STARTS[i] + DUR[s.id]) * fps)
        const vo = VO[s.id]
        return (
          <React.Fragment key={s.id}>
            <Sequence from={from} durationInFrames={to - from} name={s.id}>
              <s.C dur={DUR[s.id]} />
            </Sequence>
            {vo && (
              <Sequence from={from + Math.round(vo.at * fps)} durationInFrames={Math.round((vo.dur + 0.2) * fps)} name={`vo-${s.id}`}>
                <Audio src={staticFile(vo.file)} volume={1} />
              </Sequence>
            )}
          </React.Fragment>
        )
      })}
    </AbsoluteFill>
  )
}
