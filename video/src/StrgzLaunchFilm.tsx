import React from 'react'
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  getStaticFiles,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion'
import storyboard from '../storyboard.json'
import './fonts.css'

// Black on white, like the app. Semantic colours only for green / amber / red.
const C = {
  bg: '#ffffff',
  ink: '#0a0a0a',
  muted: 'rgba(10, 10, 10, 0.45)',
  line: 'rgba(10, 10, 10, 0.12)',
  soft: '#f4f4f5',
  green: '#16a34a',
  amber: '#d97706',
  red: '#e5484d',
}
const SANS = "'Onest', ui-sans-serif, system-ui, sans-serif"
const MONO = "'Geist Mono', ui-monospace, monospace"

type Tone = 'neutral' | 'green' | 'amber' | 'red'
type Segment = {
  at: number
  src: string
  in?: number
  rate?: number
  label?: string
  audio?: boolean
  demo?: boolean
  fallback?: string
  fallbackIn?: number
  fallbackDemo?: boolean
  zoom?: { scale: number; x: number; y: number }
  fit?: 'contain' | 'cover'
  pos?: string
}
type Pill = { at: number; text: string; tone?: string }
type Cue = { at: number; file: string; volume: number }
type Scene = {
  id: string
  type: string
  dur: number
  segments?: Segment[]
  left?: Segment[]
  right?: Segment[]
  pills?: Pill[]
  sfx?: Cue[]
  title?: { strong: string; muted?: string; at?: number; dark?: boolean }
  eyebrow?: string
  nodes?: string[]
  stats?: { value: string; label: string }[]
  source?: string
  tagline?: string
  footer?: string
  backdrop?: { src: string; fallback?: string }
  speedPill?: string
  silence?: boolean
  duck?: number
}

const SCENES = (storyboard.scenes as (Scene & { skip?: boolean })[]).filter((s) => !s.skip)
export const STARTS = SCENES.reduce<number[]>((acc, s, i) => {
  acc.push(i === 0 ? 0 : acc[i - 1] + SCENES[i - 1].dur)
  return acc
}, [])
export const TOTAL_SEC = SCENES.reduce((t, s) => t + s.dur, 0)

const files = new Set(getStaticFiles().map((f) => f.name))
const has = (p?: string) => !!p && files.has(p)
const isVideo = (p: string) => /\.(mp4|webm|mov)$/i.test(p)

/** What actually plays for a segment: its own file, else its fallback. */
function resolve(seg: Segment) {
  if (has(seg.src)) return { src: seg.src, inSec: seg.in ?? 0, demo: !!seg.demo }
  if (seg.fallback && has(seg.fallback))
    return { src: seg.fallback, inSec: seg.fallbackIn ?? 0, demo: !!seg.fallbackDemo }
  return null
}

const toneColor = (t?: string) =>
  t === 'green' ? C.green : t === 'amber' ? C.amber : t === 'red' ? C.red : C.ink

// ---------- small pieces ----------

const Chip: React.FC<{ children: React.ReactNode; dark?: boolean; size?: number }> = ({
  children,
  dark,
  size = 20,
}) => (
  <span
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 10,
      padding: `${size * 0.4}px ${size * 0.85}px`,
      borderRadius: 9999,
      fontFamily: SANS,
      fontSize: size,
      fontWeight: 500,
      color: dark ? '#fff' : C.ink,
      background: dark ? C.ink : '#fff',
      border: dark ? 'none' : `1px solid ${C.line}`,
      whiteSpace: 'nowrap',
    }}
  >
    {children}
  </span>
)

const Media: React.FC<{ seg: Segment; fit?: 'contain' | 'cover' }> = ({ seg, fit = 'contain' }) => {
  const r = resolve(seg)
  const { fps } = useVideoConfig()
  if (!r) return <AbsoluteFill style={{ background: C.soft }} />
  const z = seg.zoom
  const style: React.CSSProperties = {
    width: '100%',
    height: '100%',
    objectFit: seg.fit ?? fit,
    objectPosition: seg.pos,
    transform: z ? `scale(${z.scale})` : undefined,
    transformOrigin: z ? `${z.x * 100}% ${z.y * 100}%` : undefined,
  }
  return (
    <AbsoluteFill>
      {isVideo(r.src) ? (
        <OffthreadVideo
          src={staticFile(r.src)}
          trimBefore={Math.round(r.inSec * fps)}
          playbackRate={seg.rate ?? 1}
          muted={!seg.audio}
          style={style}
        />
      ) : (
        <Img src={staticFile(r.src)} style={style} />
      )}
      {r.demo && (
        <div style={{ position: 'absolute', top: 16, right: 16 }}>
          <Chip size={16}>demo data</Chip>
        </div>
      )}
    </AbsoluteFill>
  )
}

/** A rounded window card that plays a list of segments back to back, with the current label above it. */
const Track: React.FC<{
  segs: Segment[]
  dur: number
  box: { left: number; top: number; width: number; height: number }
  corner?: string
}> = ({ segs, dur, box, corner }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const t = frame / fps
  const current = [...segs].reverse().find((s) => t >= s.at) ?? segs[0]
  const label = current.label ?? [...segs].reverse().find((s) => t >= s.at && s.label)?.label
  return (
    <>
      {label && (
        <div style={{ position: 'absolute', left: box.left, top: box.top - 52 }}>
          <Chip size={20}>
            <span style={{ width: 9, height: 9, borderRadius: 9, background: C.green }} />
            {label}
          </Chip>
        </div>
      )}
      <div
        style={{
          position: 'absolute',
          ...box,
          borderRadius: 18,
          overflow: 'hidden',
          border: `1px solid ${C.line}`,
          background: '#fff',
          boxShadow: '0 18px 50px rgba(0,0,0,0.08)',
        }}
      >
        {segs.map((s, i) => {
          const from = Math.round(s.at * fps)
          const to = Math.round((segs[i + 1]?.at ?? dur) * fps)
          return (
            <Sequence key={i} from={from} durationInFrames={Math.max(1, to - from)}>
              <Media seg={s} />
            </Sequence>
          )
        })}
        {corner && (
          <div style={{ position: 'absolute', top: 16, left: 16 }}>
            <Chip size={16} dark>
              {corner}
            </Chip>
          </div>
        )}
      </div>
    </>
  )
}

/** Caption pills: the newest one whose time has come, springing in at the bottom centre. */
const Pills: React.FC<{ pills?: Pill[]; dur: number }> = ({ pills = [], dur }) => {
  const { fps } = useVideoConfig()
  return (
    <>
      {pills.map((p, i) => {
        const from = Math.round(p.at * fps)
        const to = Math.round((pills[i + 1]?.at ?? dur) * fps)
        return (
          <Sequence key={i} from={from} durationInFrames={Math.max(1, to - from)}>
            <PillView pill={p} />
          </Sequence>
        )
      })}
    </>
  )
}

const PillView: React.FC<{ pill: Pill }> = ({ pill }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const s = spring({ frame, fps, config: { damping: 20, stiffness: 170 } })
  return (
    <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 46 }}>
      <div
        style={{
          transform: `translateY(${(1 - s) * 24}px)`,
          opacity: s,
          display: 'inline-flex',
          alignItems: 'center',
          gap: 16,
          padding: '18px 34px',
          borderRadius: 9999,
          background: C.ink,
          color: '#fff',
          fontFamily: SANS,
          fontSize: 34,
          fontWeight: 500,
          letterSpacing: '-0.01em',
          boxShadow: '0 12px 40px rgba(0,0,0,0.25)',
        }}
      >
        {pill.tone && pill.tone !== 'neutral' && (
          <span style={{ width: 14, height: 14, borderRadius: 14, background: toneColor(pill.tone) }} />
        )}
        {pill.text}
      </div>
    </AbsoluteFill>
  )
}

const Title: React.FC<{ strong: string; muted?: string; size?: number; dark?: boolean }> = ({
  strong,
  muted,
  size = 96,
  dark,
}) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const s = spring({ frame, fps, config: { damping: 22, stiffness: 120 } })
  return (
    <div
      style={{
        transform: `translateY(${(1 - s) * 22}px)`,
        opacity: s,
        fontFamily: SANS,
        fontSize: size,
        fontWeight: 500,
        lineHeight: 1.1,
        letterSpacing: '-0.03em',
        color: dark ? '#fff' : C.ink,
        maxWidth: 1600,
        textAlign: 'center',
      }}
    >
      {strong}
      {muted && (
        <>
          <br />
          <span style={{ color: dark ? 'rgba(255,255,255,0.6)' : C.muted, fontWeight: 400 }}>{muted}</span>
        </>
      )}
    </div>
  )
}

// ---------- scene types ----------

const SceneView: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const total = Math.round(scene.dur * fps)
  const fade = interpolate(frame, [0, 6, total - 6, total], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  let body: React.ReactNode = null
  if (scene.type === 'split') {
    const top = 120
    const h = 800
    const w = 870
    body = (
      <>
        <Track segs={scene.left ?? []} dur={scene.dur} box={{ left: 60, top, width: w, height: h }} corner={scene.speedPill} />
        <Track segs={scene.right ?? []} dur={scene.dur} box={{ left: 990, top, width: w, height: h }} />
      </>
    )
  } else if (scene.type === 'full') {
    const bleed = scene.id === '00-hook'
    body = bleed ? (
      <AbsoluteFill>
        {(scene.segments ?? []).map((s, i) => (
          <Media key={i} seg={s} fit="cover" />
        ))}
        <AbsoluteFill style={{ background: 'rgba(0,0,0,0.25)' }} />
        {scene.title && (
          <Sequence from={Math.round((scene.title.at ?? 0) * fps)}>
            <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
              <Title strong={scene.title.strong} muted={scene.title.muted} size={150} dark />
            </AbsoluteFill>
          </Sequence>
        )}
      </AbsoluteFill>
    ) : (
      <Track segs={scene.segments ?? []} dur={scene.dur} box={{ left: 160, top: 110, width: 1600, height: 820 }} />
    )
  } else if (scene.type === 'title') {
    body = (
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 36 }}>
        {scene.eyebrow && (
          <div style={{ fontFamily: MONO, fontSize: 26, letterSpacing: '0.14em', color: C.muted, textTransform: 'uppercase' }}>
            {scene.eyebrow}
          </div>
        )}
        {scene.title && <Title strong={scene.title.strong} muted={scene.title.muted} />}
      </AbsoluteFill>
    )
  } else if (scene.type === 'arch') {
    body = <Arch scene={scene} />
  } else if (scene.type === 'stat') {
    body = <Stat scene={scene} />
  } else if (scene.type === 'end') {
    body = <End scene={scene} />
  }

  return (
    <AbsoluteFill style={{ background: C.bg, opacity: fade }}>
      {body}
      <Pills pills={scene.pills} dur={scene.dur} />
    </AbsoluteFill>
  )
}

const Arch: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const nodes = scene.nodes ?? []
  return (
    <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 80 }}>
      {scene.title && <Title strong={scene.title.strong} muted={scene.title.muted} size={84} />}
      <div style={{ display: 'flex', alignItems: 'center', gap: 28 }}>
        {nodes.map((n, i) => {
          const s = spring({ frame: frame - 8 - i * 7, fps, config: { damping: 20, stiffness: 150 } })
          const mid = i === 1
          return (
            <React.Fragment key={n}>
              <div
                style={{
                  opacity: s,
                  transform: `translateY(${(1 - s) * 16}px)`,
                  padding: '26px 40px',
                  borderRadius: 9999,
                  fontFamily: SANS,
                  fontSize: 32,
                  fontWeight: 500,
                  color: mid ? '#fff' : C.ink,
                  background: mid ? C.ink : '#fff',
                  border: mid ? 'none' : `1px solid ${C.line}`,
                }}
              >
                {n}
              </div>
              {i < nodes.length - 1 && (
                <span style={{ opacity: s, fontFamily: SANS, fontSize: 40, color: C.muted }}>→</span>
              )}
            </React.Fragment>
          )
        })}
      </div>
    </AbsoluteFill>
  )
}

const Stat: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  return (
    <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 60 }}>
      <div style={{ display: 'flex', gap: 140 }}>
        {(scene.stats ?? []).map((st, i) => {
          const s = spring({ frame: frame - i * 12, fps, config: { damping: 20, stiffness: 120 } })
          return (
            <div key={st.value} style={{ opacity: s, transform: `translateY(${(1 - s) * 20}px)`, width: 640 }}>
              <div style={{ fontFamily: SANS, fontSize: 220, fontWeight: 500, letterSpacing: '-0.05em', color: C.ink, lineHeight: 1 }}>
                {st.value}
              </div>
              <div style={{ fontFamily: SANS, fontSize: 38, color: C.muted, lineHeight: 1.25, marginTop: 18 }}>{st.label}</div>
            </div>
          )
        })}
      </div>
      {scene.source && (
        <div style={{ fontFamily: MONO, fontSize: 20, color: C.muted, letterSpacing: '0.04em' }}>{scene.source}</div>
      )}
    </AbsoluteFill>
  )
}

const End: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const back = scene.backdrop
  const s = spring({ frame: frame - 30, fps, config: { damping: 22, stiffness: 120 } })
  return (
    <AbsoluteFill style={{ background: C.ink }}>
      {back && (
        <AbsoluteFill style={{ opacity: 0.45 }}>
          <Media seg={{ at: 0, src: back.src, fallback: back.fallback }} fit="cover" />
        </AbsoluteFill>
      )}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 44 }}>
        {scene.title && <Title strong={scene.title.strong} muted={scene.title.muted} size={92} dark />}
        {scene.tagline && (
          <div style={{ opacity: s }}>
            <Chip size={34}>{scene.tagline}</Chip>
          </div>
        )}
      </AbsoluteFill>
      {scene.footer && (
        <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 60 }}>
          <div style={{ fontFamily: MONO, fontSize: 22, color: 'rgba(255,255,255,0.7)', letterSpacing: '0.04em' }}>
            {scene.footer}
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  )
}

// ---------- the film ----------

export const StrgzLaunchFilm: React.FC = () => {
  const { fps } = useVideoConfig()
  const totalFrames = Math.round(TOTAL_SEC * fps)
  const musicVolume = (f: number) => {
    const t = f / fps
    const i = STARTS.findIndex((st, k) => t >= st && t < st + SCENES[k].dur)
    const sc = SCENES[Math.max(0, i)]
    const base = sc.silence ? 0 : sc.duck ?? storyboard.audio.musicVolume
    const fadeOut = interpolate(f, [totalFrames - 45, totalFrames], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    })
    return base * fadeOut
  }

  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: SANS }}>
      {has(storyboard.audio.music) && <Audio src={staticFile(storyboard.audio.music)} volume={musicVolume} />}
      {SCENES.map((scene, i) => {
        const from = Math.round(STARTS[i] * fps)
        const dur = Math.round(scene.dur * fps)
        return (
          <React.Fragment key={scene.id}>
            <Sequence from={from} durationInFrames={dur} name={scene.id}>
              <SceneView scene={scene} />
            </Sequence>
            {(scene.sfx ?? []).filter((c) => has(c.file)).map((c, k) => (
              <Sequence key={`${scene.id}-sfx-${k}`} from={from + Math.round(c.at * fps)} durationInFrames={Math.round(2 * fps)}>
                <Audio src={staticFile(c.file)} volume={c.volume} />
              </Sequence>
            ))}
          </React.Fragment>
        )
      })}
    </AbsoluteFill>
  )
}
