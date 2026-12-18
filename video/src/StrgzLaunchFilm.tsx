import React from 'react'
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion'
import storyboard from '../storyboard.json'
import './fonts.css'

const COLORS = {
  bg: '#0d0d0f',
  surface: '#161618',
  surface2: '#1c1c1f',
  fg: '#ededed',
  muted: 'rgba(237, 237, 237, 0.6)',
  eyebrow: '#bdbdbd',
  line: 'rgba(237, 237, 237, 0.14)',
  green: '#00d294',
  amber: '#fcbb00',
  red: '#fb2c36',
}

const FONT_SANS = "'Onest', ui-sans-serif, system-ui, sans-serif"
const FONT_MONO = "'Geist Mono', ui-monospace, monospace"

export const AVAILABLE_CLIPS: Record<string, boolean> = {
  'clips/clip-1-chaos.mp4': true,
  'clips/clip-2-human-edit.mp4': true,
  'clips/clip-3-rewind.mp4': true,
  'clips/clip-4-voice-red.mp4': true,
}

const GrainOverlay: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: 'none',
      opacity: 0.035,
      backgroundImage:
        "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")",
      backgroundRepeat: 'repeat',
      backgroundSize: '180px 180px',
    }}
  />
)

const AsciiRule: React.FC = () => (
  <div
    style={{
      fontFamily: FONT_MONO,
      fontSize: 16,
      letterSpacing: '0.28em',
      color: 'rgba(237, 237, 237, 0.25)',
      whiteSpace: 'nowrap',
      overflow: 'hidden',
    }}
  >
    {'- . . - + . . '.repeat(14)}
  </div>
)

type SceneSpec = (typeof storyboard.scenes)[number]
type CalloutTone = 'neutral' | 'green' | 'amber' | 'red'

const TONE_COLOR: Record<CalloutTone, string> = {
  neutral: COLORS.fg,
  green: COLORS.green,
  amber: COLORS.amber,
  red: COLORS.red,
}

const ClipScene: React.FC<{ scene: SceneSpec; durationInFrames: number }> = ({
  scene,
  durationInFrames,
}) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const enter = spring({ frame, fps, config: { damping: 24, stiffness: 140 } })
  const opacity = interpolate(frame, [0, 8, durationInFrames - 8, durationInFrames], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })
  const zoom = interpolate(frame, [0, durationInFrames], [1.0, 1.045], {
    extrapolateRight: 'clamp',
  })

  const useVideo = scene.asset && AVAILABLE_CLIPS[scene.asset]
  const fallbackImg = 'fallbackAsset' in scene ? scene.fallbackAsset : undefined
  const badges = 'calloutBadges' in scene && scene.calloutBadges ? scene.calloutBadges : []
  const sceneSec = scene.startSec + frame / fps
  const activeBadge = [...badges].reverse().find((b) => sceneSec >= b.atSec)

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.bg,
        opacity,
        padding: 44,
        justifyContent: 'center',
        alignItems: 'center',
      }}
    >
      <div
        style={{
          position: 'relative',
          width: '100%',
          height: '100%',
          borderRadius: 16,
          overflow: 'hidden',
          border: `1px solid ${COLORS.line}`,
          backgroundColor: COLORS.surface,
          transform: `scale(${0.97 + 0.03 * enter})`,
        }}
      >
        {useVideo ? (
          <OffthreadVideo
            src={staticFile(scene.asset)}
            muted
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              transform: `scale(${zoom})`,
            }}
          />
        ) : fallbackImg ? (
          <Img
            src={staticFile(fallbackImg)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              transform: `scale(${zoom})`,
            }}
          />
        ) : null}

        {activeBadge && (
          <div
            style={{
              position: 'absolute',
              left: 36,
              bottom: 32,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 12,
              padding: '13px 22px',
              borderRadius: 9999,
              backgroundColor: 'rgba(13, 13, 15, 0.9)',
              border: `1px solid ${COLORS.line}`,
              fontFamily: FONT_MONO,
              fontSize: 19,
              letterSpacing: '0.07em',
              color: COLORS.fg,
            }}
          >
            <span
              style={{
                width: 10,
                height: 10,
                borderRadius: 9999,
                backgroundColor: TONE_COLOR[(activeBadge.tone as CalloutTone) ?? 'neutral'],
              }}
            />
            {activeBadge.text}
          </div>
        )}
      </div>
    </AbsoluteFill>
  )
}

const ArchScene: React.FC<{ scene: SceneSpec; durationInFrames: number }> = ({
  scene,
  durationInFrames,
}) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const enter = spring({ frame, fps, config: { damping: 22, stiffness: 120 } })
  const opacity = interpolate(frame, [0, 10, durationInFrames - 10, durationInFrames], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  const nodes = [
    { top: 'AGENTS', title: 'Grok · Mazed · Any MCP' },
    { top: 'PROXY', title: 'Strg+Z /mcp', highlight: true },
    { top: 'REALITY', title: 'Calendar · Slack · Stripe · Gmail · Any Tool' },
  ]

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg, opacity }}>
      {scene.asset && (
        <Img
          src={staticFile(scene.asset)}
          style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: 0.25 }}
        />
      )}
      <AbsoluteFill
        style={{
          background: 'radial-gradient(65% 65% at 50% 50%, rgba(13,13,15,0.4), rgba(13,13,15,0.96))',
          justifyContent: 'center',
          padding: '0 120px',
          gap: 36,
          transform: `translateY(${(1 - enter) * 20}px)`,
        }}
      >
        {'overlayEyebrow' in scene && scene.overlayEyebrow && (
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 18,
              letterSpacing: '0.12em',
              color: COLORS.eyebrow,
            }}
          >
            {scene.overlayEyebrow}
          </div>
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
          {nodes.map((node, i) => (
            <React.Fragment key={node.top}>
              <div
                style={{
                  flex: i === 2 ? 1.3 : 1,
                  padding: '28px 32px',
                  borderRadius: 12,
                  backgroundColor: node.highlight ? COLORS.surface2 : COLORS.surface,
                  border: `1px solid ${node.highlight ? COLORS.green : COLORS.line}`,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 10,
                }}
              >
                <span
                  style={{
                    fontFamily: FONT_MONO,
                    fontSize: 14,
                    letterSpacing: '0.12em',
                    color: node.highlight ? COLORS.green : COLORS.eyebrow,
                  }}
                >
                  {node.top}
                </span>
                <span style={{ fontFamily: FONT_SANS, fontSize: 28, fontWeight: 500, color: COLORS.fg }}>
                  {node.title}
                </span>
              </div>
              {i < nodes.length - 1 && (
                <span style={{ fontFamily: FONT_MONO, fontSize: 28, color: COLORS.muted }}>→</span>
              )}
            </React.Fragment>
          ))}
        </div>

        {'headlineMuted' in scene && scene.headlineMuted && (
          <div style={{ fontFamily: FONT_SANS, fontSize: 32, color: COLORS.muted }}>
            {scene.headlineMuted}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  )
}

const KeyframeScene: React.FC<{ scene: SceneSpec; durationInFrames: number }> = ({
  scene,
  durationInFrames,
}) => {
  const frame = useCurrentFrame()
  const { fps } = useVideoConfig()
  const enter = spring({ frame, fps, config: { damping: 24, stiffness: 120 } })
  const scale = interpolate(frame, [0, durationInFrames], [1.0, 1.06], {
    extrapolateRight: 'clamp',
  })
  const opacity = interpolate(frame, [0, 10, durationInFrames - 10, durationInFrames], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  })

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg, opacity }}>
      {scene.asset && (
        <Img
          src={staticFile(scene.asset)}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            transform: `scale(${scale})`,
            opacity: scene.visualType === 'kinetic' ? 0.55 : 0.88,
          }}
        />
      )}
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(180deg, rgba(13,13,15,0.22) 0%, rgba(13,13,15,0.5) 60%, rgba(13,13,15,0.92) 100%)',
        }}
      />
      <AbsoluteFill
        style={{
          justifyContent:
            scene.visualType === 'kinetic' || scene.visualType === 'endcard' ? 'center' : 'flex-end',
          padding: '96px 120px',
          gap: 20,
          transform: `translateY(${(1 - enter) * 24}px)`,
        }}
      >
        {'overlayEyebrow' in scene && scene.overlayEyebrow && (
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 18,
              letterSpacing: '0.12em',
              color: COLORS.eyebrow,
              textTransform: 'uppercase',
            }}
          >
            {scene.overlayEyebrow}
          </div>
        )}
        {'headlineStrong' in scene && scene.headlineStrong && (
          <div
            style={{
              fontFamily: FONT_SANS,
              fontSize: scene.visualType === 'kinetic' ? 88 : 66,
              fontWeight: 500,
              lineHeight: 1.12,
              letterSpacing: '-0.025em',
              color: COLORS.fg,
              maxWidth: 1500,
            }}
          >
            <span>{scene.headlineStrong}</span>{' '}
            {'headlineMuted' in scene && scene.headlineMuted && (
              <span style={{ color: COLORS.muted, fontWeight: 400 }}>{scene.headlineMuted}</span>
            )}
          </div>
        )}
        <AsciiRule />
        {'footerMeta' in scene && scene.footerMeta && (
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 16,
              letterSpacing: '0.1em',
              color: COLORS.muted,
            }}
          >
            {scene.footerMeta}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  )
}

export const StrgzLaunchFilm: React.FC = () => {
  const { fps } = useVideoConfig()
  const drop = storyboard.audio.musicDropSilence

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg, fontFamily: FONT_SANS }}>
      <Audio
        src={staticFile(storyboard.audio.musicBed)}
        volume={(f) => {
          const sec = f / fps
          if (sec >= drop.startSec && sec <= drop.endSec) return 0
          return storyboard.audio.musicBedVolume
        }}
      />

      {storyboard.scenes.map((scene) => {
        const from = Math.round(scene.startSec * fps)
        const durationInFrames = Math.max(1, Math.round((scene.endSec - scene.startSec) * fps))
        return (
          <React.Fragment key={scene.id}>
            <Sequence from={from} durationInFrames={durationInFrames}>
              {scene.visualType === 'clip' ? (
                <ClipScene scene={scene} durationInFrames={durationInFrames} />
              ) : scene.visualType === 'architecture' ? (
                <ArchScene scene={scene} durationInFrames={durationInFrames} />
              ) : (
                <KeyframeScene scene={scene} durationInFrames={durationInFrames} />
              )}
            </Sequence>
            {(scene.sfx ?? []).map((cue, idx) => (
              <Sequence key={`${scene.id}-sfx-${idx}`} from={Math.round(cue.atSec * fps)}>
                <Audio src={staticFile(cue.file)} volume={cue.volume} />
              </Sequence>
            ))}
          </React.Fragment>
        )
      })}

      <GrainOverlay />
    </AbsoluteFill>
  )
}
