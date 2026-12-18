import React from 'react'
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion'
import '../fonts.css'

// Black on white like the app; green / amber / red only as signals.
export const C = {
  bg: '#ffffff',
  ink: '#0a0a0a',
  muted: 'rgba(10, 10, 10, 0.5)',
  faint: 'rgba(10, 10, 10, 0.28)',
  line: 'rgba(10, 10, 10, 0.12)',
  soft: '#f4f4f5',
  green: '#16a34a',
  greenBg: '#e8f6ee',
  amber: '#d97706',
  amberBg: '#fdf1dc',
  red: '#e5484d',
  redBg: '#fdecec',
}
export const SANS = "'Onest', ui-sans-serif, system-ui, sans-serif"
export const MONO = "'Geist Mono', ui-monospace, monospace"

export const easeOut = Easing.bezier(0.22, 1, 0.36, 1)
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1)
export const easeIn = Easing.bezier(0.55, 0, 1, 0.45)

export function useTime() {
  const f = useCurrentFrame()
  const { fps } = useVideoConfig()
  return { f, t: f / fps, fps }
}

/** 0→1 (or from→to) between seconds a and b, clamped. */
export const iv = (t: number, a: number, b: number, from = 0, to = 1, e = easeOut) =>
  interpolate(t, [a, b], [from, to], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: e })

/** Spring that starts at second `at`. */
export const sp = (t: number, at: number, fps: number, cfg?: { damping?: number; stiffness?: number; mass?: number }) =>
  spring({ frame: Math.max(0, (t - at) * fps), fps, config: { damping: 15, stiffness: 190, mass: 0.8, ...cfg } })

export const lerp = (a: number, b: number, p: number) => a + (b - a) * p

/** The first n characters of text, n growing at cps from second `start`. */
export const typed = (text: string, t: number, start: number, cps: number) =>
  text.slice(0, Math.max(0, Math.min(text.length, Math.floor((t - start) * cps))))

// ---------- sound ----------

export type SfxName =
  | 'click'
  | 'sub-hit'
  | 'rewind-tick'
  | 'conflict-stop'
  | 'verify-chime'
  | 'el-key'
  | 'el-whoosh'
  | 'el-pop'
  | 'el-rewind'
  | 'el-confirm'
  | 'el-impact'
  | 'el-alert'
  | 'el-riser'
  | 'el-typing'
export const Sfx: React.FC<{ at: number; name: SfxName; volume?: number }> = ({ at, name, volume = 0.6 }) => {
  const { fps } = useVideoConfig()
  return (
    <Sequence from={Math.round(at * fps)} durationInFrames={Math.round(2.6 * fps)} layout="none">
      <Audio src={staticFile(name.startsWith('el-') ? `audio/${name}.mp3` : `audio/sfx-${name}.wav`)} volume={volume} />
    </Sequence>
  )
}

// ---------- glyphs ----------

const PATHS: Record<string, React.ReactNode> = {
  undo: (
    <>
      <path d="M9 14 4 9l5-5" />
      <path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11" />
    </>
  ),
  hash: <path d="M4 9h16M4 15h16M10 3 8 21M16 3l-2 18" />,
  calendar: (
    <>
      <rect x="3" y="4" width="18" height="18" rx="2" />
      <path d="M16 2v4M8 2v4M3 10h18" />
    </>
  ),
  mail: (
    <>
      <rect x="2" y="4" width="20" height="16" rx="2" />
      <path d="m22 7-10 6L2 7" />
    </>
  ),
  card: (
    <>
      <rect x="2" y="5" width="20" height="14" rx="2" />
      <path d="M2 10h20" />
    </>
  ),
  board: (
    <>
      <rect x="3" y="3" width="5" height="16" rx="1" />
      <rect x="10" y="3" width="5" height="10" rx="1" />
      <rect x="17" y="3" width="4" height="13" rx="1" />
    </>
  ),
  check: <path d="M20 6 9 17l-5-5" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="10" />
      <path d="M12 6v6l4 2" />
    </>
  ),
  mic: (
    <>
      <rect x="9" y="2" width="6" height="12" rx="3" />
      <path d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v3" />
    </>
  ),
  arrowRight: <path d="M5 12h14M12 5l7 7-7 7" />,
  arrowUp: <path d="M12 19V5M5 12l7-7 7 7" />,
  search: (
    <>
      <circle cx="11" cy="11" r="8" />
      <path d="m21 21-4.3-4.3" />
    </>
  ),
  pencil: <path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" />,
  inbox: (
    <>
      <path d="M22 12h-6l-2 3h-4l-2-3H2" />
      <path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" />
    </>
  ),
  star: <path d="m12 2 3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01z" />,
  send: <path d="m22 2-7 20-4-9-9-4ZM22 2 11 13" />,
  file: <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6" />,
  chevL: <path d="m15 18-6-6 6-6" />,
  chevR: <path d="m9 18 6-6-6-6" />,
  chevD: <path d="m6 9 6 6 6-6" />,
  menu: <path d="M4 6h16M4 12h16M4 18h16" />,
  user: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21v-1a8 8 0 0 1 16 0v1" />
    </>
  ),
  x: <path d="M18 6 6 18M6 6l12 12" />,
  grip: <path d="M8 9l4-4 4 4M8 15l4 4 4-4" />,
  bolt: <path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z" />,
  eye: (
    <>
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  ban: (
    <>
      <circle cx="12" cy="12" r="10" />
      <path d="m4.9 4.9 14.2 14.2" />
    </>
  ),
}
export type IconName = keyof typeof PATHS

export const Icon: React.FC<{ name: IconName; size?: number; color?: string; stroke?: number; style?: React.CSSProperties }> = ({
  name,
  size = 24,
  color = 'currentColor',
  stroke = 2,
  style,
}) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke={color}
    strokeWidth={stroke}
    strokeLinecap="round"
    strokeLinejoin="round"
    style={{ flexShrink: 0, ...style }}
  >
    {PATHS[name]}
  </svg>
)

/** The Strg+Z mark: black circle, white undo arrow. */
export const Logo: React.FC<{ size?: number }> = ({ size = 40 }) => (
  <div
    style={{
      width: size,
      height: size,
      borderRadius: size,
      background: C.ink,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    <Icon name="undo" size={size * 0.55} color="#fff" stroke={2.4} />
  </div>
)

// ---------- pills ----------

export type Tone = 'ink' | 'white' | 'soft' | 'green' | 'amber' | 'red'
const TONES: Record<Tone, { bg: string; fg: string; border?: string }> = {
  ink: { bg: C.ink, fg: '#fff' },
  white: { bg: '#fff', fg: C.ink, border: C.line },
  soft: { bg: C.soft, fg: C.ink },
  green: { bg: C.greenBg, fg: '#11823b' },
  amber: { bg: C.amberBg, fg: '#a85a04' },
  red: { bg: C.redBg, fg: '#c92a30' },
}

export const Pill: React.FC<{
  children: React.ReactNode
  tone?: Tone
  size?: number
  style?: React.CSSProperties
  mono?: boolean
}> = ({ children, tone = 'ink', size = 28, style, mono }) => {
  const c = TONES[tone]
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: size * 0.4,
        padding: `${size * 0.42}px ${size * 0.9}px`,
        borderRadius: 9999,
        background: c.bg,
        color: c.fg,
        border: c.border ? `1.5px solid ${c.border}` : undefined,
        fontFamily: mono ? MONO : SANS,
        fontSize: size,
        fontWeight: 500,
        letterSpacing: mono ? '0' : '-0.01em',
        whiteSpace: 'nowrap',
        lineHeight: 1.15,
        ...style,
      }}
    >
      {children}
    </div>
  )
}

/** A pill that springs in at second `at` (scale + rise). */
export const PopPill: React.FC<React.ComponentProps<typeof Pill> & { at: number; from?: 'below' | 'scale' }> = ({
  at,
  from = 'below',
  ...rest
}) => {
  const { t, fps } = useTime()
  const s = sp(t, at, fps)
  if (t < at) return null
  const tf = from === 'scale' ? `scale(${0.6 + 0.4 * s})` : `translateY(${(1 - s) * 26}px)`
  return <div style={{ transform: tf, opacity: Math.min(1, s * 1.4), display: 'inline-flex' }}><Pill {...rest} /></div>
}

/** Green "re-read" stamp that lands with a punch. */
export const Stamp: React.FC<{ at: number; tone?: 'green' | 'amber'; text?: string; size?: number }> = ({
  at,
  tone = 'green',
  text,
  size = 26,
}) => {
  const { t, fps } = useTime()
  if (t < at) return null
  const s = sp(t, at, fps, { damping: 11, stiffness: 260, mass: 0.7 })
  const col = tone === 'green' ? C.green : C.amber
  return (
    <div
      style={{
        transform: `scale(${2.2 - 1.2 * s}) rotate(${-8 + 4 * s}deg)`,
        opacity: Math.min(1, s * 2),
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        padding: `${size * 0.4}px ${size * 0.85}px`,
        borderRadius: 9999,
        background: '#fff',
        color: col,
        border: `3px solid ${col}`,
        fontFamily: SANS,
        fontWeight: 500,
        fontSize: size,
        whiteSpace: 'nowrap',
        boxShadow: '0 10px 30px rgba(0,0,0,0.12)',
      }}
    >
      <Icon name={tone === 'green' ? 'check' : 'user'} size={size * 0.95} color={col} stroke={3} />
      {text ?? (tone === 'green' ? 're-read ✓ undone' : 'someone edited this')}
    </div>
  )
}

// ---------- cursor ----------

export const Cursor: React.FC<{ x: number; y: number; press?: number; tag?: string; color?: string; size?: number }> = ({
  x,
  y,
  press = 0,
  tag,
  color = C.ink,
  size = 40,
}) => (
  <div style={{ position: 'absolute', left: x, top: y, transform: `scale(${1 - 0.18 * press})`, transformOrigin: '0 0' }}>
    <svg width={size} height={size} viewBox="0 0 24 26" style={{ filter: 'drop-shadow(0 4px 8px rgba(0,0,0,0.25))' }}>
      <path d="M3 2 L3 21 L8 16.5 L11.5 24 L14.6 22.6 L11.2 15.2 L18 15.2 Z" fill={color} stroke="#fff" strokeWidth={1.6} strokeLinejoin="round" />
    </svg>
    {tag && (
      <div
        style={{
          position: 'absolute',
          left: size * 0.6,
          top: size * 0.85,
          padding: '6px 14px',
          borderRadius: 9999,
          background: color,
          color: '#fff',
          fontFamily: SANS,
          fontWeight: 500,
          fontSize: 20,
          whiteSpace: 'nowrap',
        }}
      >
        {tag}
      </div>
    )}
  </div>
)

/** Cursor path helper: position from a list of [t, x, y] keys (eased), press 0..1 around click times. */
export function cursorAt(t: number, keys: [number, number, number][], clicks: number[] = []) {
  let x = keys[0][1]
  let y = keys[0][2]
  for (let i = 0; i < keys.length - 1; i++) {
    const [ta, xa, ya] = keys[i]
    const [tb, xb, yb] = keys[i + 1]
    if (t >= ta && t <= tb) {
      const p = easeInOut(Math.min(1, Math.max(0, (t - ta) / (tb - ta))))
      x = lerp(xa, xb, p)
      y = lerp(ya, yb, p)
      break
    }
    if (t > tb) {
      x = xb
      y = yb
    }
  }
  let press = 0
  for (const c of clicks) press = Math.max(press, iv(t, c - 0.08, c, 0, 1) * iv(t, c, c + 0.14, 1, 0))
  return { x, y, press }
}

// ---------- framing ----------

/** Small honesty note, bottom right. */
export const Note: React.FC<{ text?: string; dark?: boolean }> = ({ text = 're-created from a live run', dark }) => (
  <div
    style={{
      position: 'absolute',
      right: 34,
      bottom: 26,
      fontFamily: MONO,
      fontSize: 17,
      color: dark ? 'rgba(255,255,255,0.5)' : C.faint,
      letterSpacing: '0.02em',
    }}
  >
    {text}
  </div>
)

export type Enter = 'none' | 'flash' | 'whipFromLeft' | 'whipFromRight' | 'whipFromBottom' | 'iris' | 'zoom' | 'fade'
export type Exit = 'none' | 'flash' | 'whipToLeft' | 'whipToRight' | 'whipToTop' | 'fade' | 'zoomThrough'

/** One scene: background, plus its way in and its way out. */
export const Shot: React.FC<{
  dur: number
  enter?: Enter
  exit?: Exit
  bg?: string
  children: React.ReactNode
}> = ({ dur, enter = 'none', exit = 'none', bg = C.bg, children }) => {
  const { t } = useTime()
  const W = 1920
  const H = 1080
  let tx = 0
  let ty = 0
  let scale = 1
  let blur = 0
  let opacity = 1
  let clip: string | undefined
  let flash = 0
  const ein = 0.27
  const eout = 0.23
  if (enter === 'whipFromLeft' || enter === 'whipFromRight' || enter === 'whipFromBottom') {
    const p = iv(t, 0, ein, 1, 0, easeOut)
    blur = 46 * p
    if (enter === 'whipFromLeft') tx = -W * 0.55 * p
    if (enter === 'whipFromRight') tx = W * 0.55 * p
    if (enter === 'whipFromBottom') ty = H * 0.6 * p
  } else if (enter === 'flash') {
    flash = iv(t, 0, 0.35, 1, 0, easeOut)
  } else if (enter === 'iris') {
    const r = iv(t, 0, 0.45, 0, 80, easeOut)
    clip = `circle(${r}% at 50% 50%)`
  } else if (enter === 'zoom') {
    const p = iv(t, 0, 0.35, 1, 0, easeOut)
    scale = 1 + 0.22 * p
    opacity = 1 - p
  } else if (enter === 'fade') {
    opacity = iv(t, 0, 0.3, 0, 1)
  }
  const te = dur - eout
  if (exit === 'whipToLeft' || exit === 'whipToRight' || exit === 'whipToTop') {
    const p = iv(t, te, dur, 0, 1, easeIn)
    blur = Math.max(blur, 46 * p)
    if (exit === 'whipToLeft') tx += -W * 0.55 * p
    if (exit === 'whipToRight') tx += W * 0.55 * p
    if (exit === 'whipToTop') ty += -H * 0.6 * p
  } else if (exit === 'flash') {
    flash = Math.max(flash, iv(t, dur - 0.3, dur, 0, 1, easeIn))
  } else if (exit === 'fade') {
    opacity *= iv(t, dur - 0.35, dur, 1, 0)
  } else if (exit === 'zoomThrough') {
    const p = iv(t, dur - 0.3, dur, 0, 1, easeIn)
    scale *= 1 + 0.6 * p
    opacity *= 1 - p
  }
  return (
    <AbsoluteFill style={{ background: bg, overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
          filter: blur > 0.5 ? `blur(${blur}px)` : undefined,
          opacity,
          clipPath: clip,
          background: bg,
        }}
      >
        {children}
      </AbsoluteFill>
      {flash > 0 && <AbsoluteFill style={{ background: '#fff', opacity: flash }} />}
    </AbsoluteFill>
  )
}

/** Camera over a stage: focus point (fx, fy) at the centre of a vw×vh viewport, scaled by s. */
export type Cam = { t: number; fx: number; fy: number; s: number }
export function camAt(t: number, keys: Cam[]) {
  if (t <= keys[0].t) return keys[0]
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i]
    const b = keys[i + 1]
    if (t < b.t) {
      const p = easeInOut((t - a.t) / (b.t - a.t))
      return { t, fx: lerp(a.fx, b.fx, p), fy: lerp(a.fy, b.fy, p), s: lerp(a.s, b.s, p) }
    }
  }
  return keys[keys.length - 1]
}
export const camStyle = (c: { fx: number; fy: number; s: number }, vw: number, vh: number): React.CSSProperties => ({
  position: 'absolute',
  left: 0,
  top: 0,
  width: vw,
  height: vh,
  transformOrigin: '0 0',
  transform: `translate(${vw / 2}px, ${vh / 2}px) scale(${c.s}) translate(${-c.fx}px, ${-c.fy}px)`,
})
