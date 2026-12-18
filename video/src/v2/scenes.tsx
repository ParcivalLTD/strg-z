import React from 'react'
import { AbsoluteFill, Img, staticFile } from 'remotion'
import {
  C,
  Cam,
  Cursor,
  Icon,
  IconName,
  Logo,
  MONO,
  Note,
  Pill,
  PopPill,
  SANS,
  Sfx,
  Shot,
  Stamp,
  camAt,
  camStyle,
  cursorAt,
  easeIn,
  easeInOut,
  iv,
  lerp,
  sp,
  typed,
  useTime,
} from './kit'
import {
  ACME_ROWS,
  BoardMock,
  CalendarMock,
  Fit,
  GmailMock,
  HRow,
  HistoryPanel,
  HoldRing,
  NATIVE,
  ROW_H,
  SlackMock,
  StripeMock,
  calEventBox,
  fmtHold,
} from './mocks'
import { DUR, at as vat, lineEnd } from './timeline'

type P = { dur: number }

// ---------------- shared: the bento of five apps ----------------

type App = 'slack' | 'calendar' | 'stripe' | 'gmail' | 'board'
const TILES: Record<App, { x: number; y: number; w: number; h: number; big: boolean }> = {
  slack: { x: 40, y: 70, w: 660, h: 470, big: true },
  calendar: { x: 720, y: 70, w: 660, h: 470, big: true },
  stripe: { x: 40, y: 560, w: 433.33, h: 470, big: false },
  gmail: { x: 493.33, y: 560, w: 433.33, h: 470, big: false },
  board: { x: 946.67, y: 560, w: 433.33, h: 470, big: false },
}
const centerOf = (a: App) => ({ fx: TILES[a].x + TILES[a].w / 2, fy: TILES[a].y + TILES[a].h / 2 })

const Tile: React.FC<{
  app: App
  lit?: number
  ring?: { color: string; a: number }
  punch?: number
  children: React.ReactNode
  overlay?: React.ReactNode
  scan?: number | null
}> = ({ app, lit = 1, ring, punch = 0, children, overlay, scan }) => {
  const b = TILES[app]
  const n = b.big ? NATIVE.big : NATIVE.small
  return (
    <div style={{ position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h, transform: `scale(${1 + 0.035 * punch})` }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          borderRadius: 18,
          overflow: 'hidden',
          border: `1.5px solid ${C.line}`,
          background: '#fff',
          boxShadow: [
            ring && ring.a > 0 ? `0 0 0 ${4 * ring.a}px ${ring.color}` : '',
            `0 ${10 + 14 * lit}px ${30 + 20 * lit}px rgba(0,0,0,${0.04 + 0.06 * lit})`,
          ]
            .filter(Boolean)
            .join(', '),
        }}
      >
        <Fit w={b.w} h={b.h} nw={n.w} nh={n.h}>
          {children}
        </Fit>
        {lit < 1 && <div style={{ position: 'absolute', inset: 0, background: '#fff', opacity: 0.62 * (1 - lit) }} />}
        {scan != null && scan > 0 && scan < 1 && (
          <div style={{ position: 'absolute', top: 0, bottom: 0, left: `${scan * 100}%`, width: 0 }}>
            <div style={{ position: 'absolute', top: 0, bottom: 0, right: 0, width: 120, background: 'linear-gradient(90deg, rgba(22,163,74,0), rgba(22,163,74,0.16))' }} />
            <div style={{ position: 'absolute', top: 0, bottom: 0, left: -2, width: 4, background: C.green, boxShadow: `0 0 18px ${C.green}` }} />
          </div>
        )}
      </div>
      {overlay && <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{overlay}</div>}
    </div>
  )
}

// ---------------- 1. hook ----------------

export const Hook: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const P = vat('01-hook', 'undo', 0.5)
  const press = iv(t, P - 0.08, P, 0, 1, easeIn) * iv(t, P, P + 0.3, 1, 0)
  const push = 1.06 + 0.1 * iv(t, 0, dur, 0, 1, easeInOut)
  const s = sp(t, vat('01-hook', 'button', 0.85, 0, 'end') + 0.15, fps, { damping: 20, stiffness: 140 })
  return (
    <Shot dur={dur} exit="flash" bg="#000">
      <AbsoluteFill style={{ transform: `scale(${push * (1 - 0.035 * press)}) translateY(${8 * press}px)` }}>
        <Img src={staticFile('keyframes/01-hero-keycaps.png')} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: '#fff', opacity: 0.12 * press }} />
      <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 150 }}>
        <div style={{ opacity: s, transform: `translateY(${(1 - s) * 24}px)`, fontFamily: SANS, fontSize: 68, fontWeight: 500, letterSpacing: '-0.03em', color: '#fff' }}>
          Strg+Z <span style={{ color: 'rgba(255,255,255,0.55)', fontWeight: 400 }}>für die Welt</span>
        </div>
      </AbsoluteFill>
      <Sfx at={P - 0.07} name="el-key" volume={0.9} />
      <Sfx at={P - 0.02} name="sub-hit" volume={0.55} />
    </Shot>
  )
}

// ---------------- 2. one prompt ----------------

const PROMPT: { s: string; c?: string }[] = [
  { s: 'Prep Monday’s launch for Acme GmbH: put ‘Acme Launch Kickoff’ ' },
  { s: 'in my calendar', c: '#1a73e8' },
  { s: ' for next Monday at 9:00 and invite anna@example.com, ' },
  { s: 'post in #team', c: '#7a2a7c' },
  { s: ' that Acme GmbH goes live Monday at 9:00, ' },
  { s: 'charge Muster GmbH a 250 euro deposit', c: '#635bff' },
  { s: ' for the Acme launch, add a card ‘Acme Launch’ ' },
  { s: 'on the project board', c: '#0c66e4' },
  { s: ', and ' },
  { s: 'email anna@example.com', c: '#d93025' },
  { s: ' that the contract is live.' },
]
const PROMPT_LEN = PROMPT.reduce((n, p) => n + p.s.length, 0)

export const Prompt: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const cps = 150
  const start = 0.2
  const n = Math.max(0, Math.floor((t - start) * cps))
  const done = start + PROMPT_LEN / cps
  const enter = sp(t, 0, fps, { damping: 20, stiffness: 160 })
  const pillAt = vat('02-prompt', 'one', 2.75)
  const collapse = iv(t, pillAt - 0.15, pillAt + 0.15, 0, 1, easeIn)
  const pillIn = sp(t, pillAt, fps, { damping: 13, stiffness: 220 })
  const fly = iv(t, dur - 0.42, dur, 0, 1, easeIn)
  let used = 0
  return (
    <Shot dur={dur} enter="flash">
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 1400,
            borderRadius: 34,
            border: `1.5px solid ${C.line}`,
            background: '#fff',
            boxShadow: '0 30px 80px rgba(0,0,0,0.10)',
            padding: '40px 52px 48px',
            transform: `translateY(${(1 - enter) * 40}px) scale(${1 - 0.45 * collapse})`,
            opacity: enter * (1 - collapse),
            filter: collapse > 0 ? `blur(${collapse * 12}px)` : undefined,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 26 }}>
            <div style={{ width: 54, height: 54, borderRadius: 54, background: C.ink, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Icon name="mic" size={26} color="#fff" />
            </div>
            <div style={{ fontFamily: SANS, fontSize: 30, fontWeight: 500 }}>Grok</div>
            <div style={{ marginLeft: 'auto' }}>
              <Pill tone="soft" size={20}>
                via Mazed voice agent
              </Pill>
            </div>
          </div>
          <div style={{ fontFamily: SANS, fontSize: 41, lineHeight: 1.42, letterSpacing: '-0.015em', color: C.ink, minHeight: 6 * 58 }}>
            {PROMPT.map((p, i) => {
              const from = used
              used += p.s.length
              const vis = p.s.slice(0, Math.max(0, Math.min(p.s.length, n - from)))
              if (!vis) return null
              const full = n >= from + p.s.length
              const hl = p.c && full ? iv(t, start + (from + p.s.length) / cps, start + (from + p.s.length) / cps + 0.2) : 0
              return (
                <span
                  key={i}
                  style={
                    p.c
                      ? {
                          color: hl > 0.5 ? p.c : C.ink,
                          boxShadow: `inset 0 -${0.32 * hl}em 0 ${p.c}22`,
                          fontWeight: 500,
                        }
                      : undefined
                  }
                >
                  {vis}
                </span>
              )
            })}
            {t < done + 0.3 && <span style={{ display: 'inline-block', width: 3, height: 44, background: C.ink, verticalAlign: -8, marginLeft: 2, opacity: Math.floor(t * 4) % 2 ? 1 : 0.2 }} />}
          </div>
        </div>
      </AbsoluteFill>
      {t >= pillAt && (
        <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
          <div style={{ transform: `translateX(${fly * 1500}px) scale(${0.5 + 0.5 * pillIn})`, opacity: Math.min(1, pillIn * 1.5), filter: fly > 0 ? `blur(${fly * 30}px)` : undefined }}>
            <Pill tone="ink" size={46}>
              1 prompt <Icon name="arrowRight" size={40} color="#fff" /> 5 apps
            </Pill>
          </div>
        </AbsoluteFill>
      )}
      <Sfx at={0.2} name="el-typing" volume={0.3} />
      <Sfx at={pillAt} name="el-pop" volume={0.7} />
      <Sfx at={dur - 0.45} name="el-whoosh" volume={0.55} />
    </Shot>
  )
}

// ---------------- 3. five apps ----------------

const F3 = '03-five-apps'
const LAND: Record<App, number> = {
  slack: vat(F3, 'slack', 0.7),
  stripe: vat(F3, 'card', 1.65),
  gmail: vat(F3, 'email', 2.6),
  calendar: vat(F3, 'kickoff', 3.55),
  board: vat(F3, 'board', 4.5),
}
const HOLD_START_IN_3 = LAND.gmail // the email hold starts its 2:00 here

export const FiveApps: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const inP = (a: App) => sp(t, LAND[a], fps, { damping: 14, stiffness: 170 })
  const lit = (a: App) => iv(t, LAND[a] - 0.12, LAND[a] + 0.12)
  const punch = (a: App) => iv(t, LAND[a], LAND[a] + 0.1) * iv(t, LAND[a] + 0.1, LAND[a] + 0.45, 1, 0)
  const glow = (a: App) => iv(t, LAND[a], LAND[a] + 0.15) * iv(t, LAND[a] + 0.8, LAND[a] + 1.6, 1, 0)
  const holdLeft = 120 - Math.max(0, t - HOLD_START_IN_3)
  const count = (Object.keys(LAND) as App[]).filter((a) => t >= LAND[a]).length
  const rowIn = (a: App) => sp(t, LAND[a] + 0.05, fps, { damping: 18, stiffness: 160 })
  const rows: HRow[] = [
    { ...ACME_ROWS.board, inP: rowIn('board'), status: { text: 'Undo inferred', tone: 'soft' } },
    { ...ACME_ROWS.calendar, inP: rowIn('calendar'), status: { text: 'Guest invited', tone: 'soft' } },
    { ...ACME_ROWS.gmail, inP: rowIn('gmail'), status: { text: `Sends in ${fmtHold(holdLeft)}`, tone: 'amber' } },
    { ...ACME_ROWS.stripe, inP: rowIn('stripe'), status: { text: 'Held · uncaptured', tone: 'amber' } },
    { ...ACME_ROWS.slack, inP: rowIn('slack'), status: { text: 'Fully undoable', tone: 'white', dot: true } },
  ]
  const bump = (Object.keys(LAND) as App[]).reduce((m, a) => Math.max(m, iv(t, LAND[a], LAND[a] + 0.06) * iv(t, LAND[a] + 0.06, LAND[a] + 0.3, 1, 0)), 0)
  const keys: Cam[] = [
    { t: 0, fx: 960, fy: 540, s: 1 },
    { t: dur - 0.55, fx: 960, fy: 540, s: 1.035 },
    { t: dur, fx: 710, fy: 795, s: 2.7 },
  ]
  const cam = camAt(t, keys)
  const zoomBlur = iv(t, dur - 0.3, dur, 0, 14, easeIn)
  return (
    <Shot dur={dur} enter="whipFromLeft">
      <div style={{ ...camStyle(cam, 1920, 1080), filter: zoomBlur > 0.5 ? `blur(${zoomBlur}px)` : undefined }}>
        <div style={{ position: 'absolute', left: 0, top: 0, width: 1400, height: 1080 }}>
          <Tile app="slack" lit={lit('slack')} punch={punch('slack')}>
            <SlackMock inP={inP('slack')} glow={glow('slack')} />
          </Tile>
          <Tile app="calendar" lit={lit('calendar')} punch={punch('calendar')}>
            <CalendarMock inP={inP('calendar')} />
          </Tile>
          <Tile app="stripe" lit={lit('stripe')} punch={punch('stripe')}>
            <StripeMock inP={inP('stripe')} highlight={glow('stripe')} />
          </Tile>
          <Tile app="gmail" lit={lit('gmail')} punch={punch('gmail')}>
            <GmailMock inP={inP('gmail')} hold={{ label: `Sends in ${fmtHold(holdLeft)}`, frac: holdLeft / 120 }} />
          </Tile>
          <Tile app="board" lit={lit('board')} punch={punch('board')}>
            <BoardMock inP={inP('board')} />
          </Tile>
        </div>
        <HistoryPanel
          rows={rows}
          big={<span style={{ display: 'inline-block', transform: `scale(${1 + 0.12 * bump})`, transformOrigin: '0 80%' }}>{count}</span>}
          label={count === 1 ? 'change in effect' : 'changes in effect'}
          sub={count < 5 ? 'Grok is working…' : 'Grok made 5 changes in 5 apps'}
        />
      </div>
      <Note />
      {(Object.keys(LAND) as App[]).map((a) => (
        <React.Fragment key={a}>
          <Sfx at={LAND[a]} name="el-pop" volume={0.65} />
        </React.Fragment>
      ))}
      <Sfx at={LAND.board + 0.35} name="sub-hit" volume={0.35} />
    </Shot>
  )
}

// ---------------- 4. held ----------------

export const Held: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const elapsed = DUR['03-five-apps'] - HOLD_START_IN_3 + t // since the hold started
  const left = 120 - elapsed
  const rIn = sp(t, 0.12, fps, { damping: 17, stiffness: 150 })
  const line = iv(t, 0.05, 0.4, 0, 1, easeInOut)
  const out = iv(t, dur - 0.32, dur, 0, 1, easeIn)
  const badgePulse = 0.5 + 0.5 * Math.sin(t * 7)
  const W = 760
  const H = (W / 650) * 705
  return (
    <Shot dur={dur} enter="zoom">
      <div style={{ position: 'absolute', left: 100, top: 92, transform: `translateY(${-out * 1100}px)` }}>
        <div style={{ width: W, height: H, borderRadius: 22, overflow: 'hidden', border: `1.5px solid ${C.line}`, boxShadow: '0 24px 60px rgba(0,0,0,0.10)' }}>
          <Fit w={W} h={H} nw={650} nh={705}>
            <GmailMock hold={{ label: `Sends in ${fmtHold(left)}`, frac: left / 120 }} />
          </Fit>
        </div>
        <div style={{ position: 'absolute', left: 0, right: 0, top: H + 28, display: 'flex', justifyContent: 'center' }}>
          <PopPill at={vat('04-held', 'email', 0.45)} tone="ink" size={34}>
            <Icon name="clock" size={30} color="#fff" /> Held, not sent yet
          </PopPill>
        </div>
      </div>
      <div style={{ position: 'absolute', left: 959, top: 0, width: 2, height: 1080 * line, background: C.ink }} />
      <div style={{ position: 'absolute', left: 1060, top: 92, transform: `translateX(${(1 - rIn) * 900}px) translateY(${out * 1100}px)` }}>
        <div style={{ width: W, height: H, borderRadius: 22, overflow: 'hidden', border: `1.5px solid ${C.line}`, boxShadow: '0 24px 60px rgba(0,0,0,0.10)', position: 'relative' }}>
          <Fit w={W} h={H} nw={650} nh={705}>
            <StripeMock highlight={0.6 + 0.4 * badgePulse} />
          </Fit>
        </div>
        <div style={{ position: 'absolute', left: 0, right: 0, top: H + 28, display: 'flex', justifyContent: 'center' }}>
          <PopPill at={vat('04-held', 'charge', 0.8)} tone="ink" size={34}>
            <Icon name="card" size={30} color="#fff" /> Authorized, not charged
          </PopPill>
        </div>
      </div>
      <Note />
      <Sfx at={0} name="el-whoosh" volume={0.35} />
      <Sfx at={vat('04-held', 'email', 0.45)} name="el-pop" volume={0.6} />
      <Sfx at={vat('04-held', 'charge', 0.8)} name="el-pop" volume={0.6} />
      <Sfx at={dur - 0.3} name="el-whoosh" volume={0.35} />
    </Shot>
  )
}

// ---------------- 5. the person ----------------

const EDIT = ' (moved to 11:00, bring slides)'
const CAL_S = 1.5
const CAL_X = (1920 - 990 * CAL_S) / 2
const CAL_Y = (1080 - 705 * CAL_S) / 2

export const Person: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const ev = calEventBox()
  const evX = CAL_X + (ev.x + ev.w / 2) * CAL_S
  const evY = CAL_Y + (ev.y + ev.h / 2) * CAL_S
  const pop = sp(t, 1.0, fps, { damping: 18, stiffness: 220 })
  const popOut = iv(t, 2.95, 3.12, 0, 1, easeIn)
  const typeStart = 1.3
  const suffix = typed(EDIT, t, typeStart, 27)
  const saved = t >= 3.0
  const title = 'Acme Launch Kickoff' + (saved ? EDIT : '')
  const amber = iv(t, 3.15, 3.4)
  const P0 = { x: 720, y: 290 } // popover top-left
  const cur = cursorAt(
    t,
    [
      [0, 1640, 980],
      [0.85, evX - 10, evY - 8],
      [1.15, evX - 10, evY - 8],
      [1.32, P0.x + 520, P0.y + 104],
      [2.55, P0.x + 520, P0.y + 104],
      [2.88, P0.x + 560, P0.y + 336],
      [3.6, P0.x + 560, P0.y + 336],
      [dur, 1500, 900],
    ],
    [0.92, 2.95],
  )
  const push = 1 + 0.06 * iv(t, 0, dur, 0, 1, easeInOut)
  return (
    <Shot dur={dur}>
      <AbsoluteFill style={{ transform: `scale(${push})`, transformOrigin: `${evX}px ${evY}px` }}>
        <div style={{ position: 'absolute', left: CAL_X, top: CAL_Y, width: 990 * CAL_S, height: 705 * CAL_S }}>
          <Fit w={990 * CAL_S} h={705 * CAL_S} nw={990} nh={705}>
            <CalendarMock title={title} amber={amber} />
          </Fit>
        </div>
        {t >= 1.0 && popOut < 1 && (
          <div
            style={{
              position: 'absolute',
              left: P0.x,
              top: P0.y,
              width: 700,
              borderRadius: 18,
              background: '#fff',
              boxShadow: '0 24px 70px rgba(0,0,0,0.22)',
              padding: '30px 34px',
              fontFamily: SANS,
              color: '#3c4043',
              transform: `scale(${(0.9 + 0.1 * pop) * (1 - 0.06 * popOut)})`,
              transformOrigin: '0 30%',
              opacity: Math.min(1, pop * 1.5) * (1 - popOut),
            }}
          >
            <div style={{ fontSize: 15, color: '#70757a', marginBottom: 8 }}>Title</div>
            <div style={{ fontSize: 31, color: '#1f1f1f', borderBottom: '2.5px solid #1a73e8', paddingBottom: 10, lineHeight: 1.3 }}>
              Acme Launch Kickoff{suffix}
              {t > 1.15 && <span style={{ display: 'inline-block', width: 2.5, height: 34, background: '#1a73e8', verticalAlign: -6, marginLeft: 2 }} />}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 14, fontSize: 21, marginTop: 24 }}>
              <Icon name="clock" size={22} color="#5f6368" /> Monday, 21 December · 9:00 – 10:00
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 14, fontSize: 21, marginTop: 14 }}>
              <Icon name="user" size={22} color="#5f6368" /> anna@example.com
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 26 }}>
              <div style={{ background: '#1a73e8', color: '#fff', borderRadius: 9999, padding: '11px 30px', fontSize: 20, fontWeight: 500 }}>Save</div>
            </div>
          </div>
        )}
        {amber > 0 && (
          <div style={{ position: 'absolute', left: CAL_X + (ev.x + ev.w + 18) * CAL_S, top: CAL_Y + ev.y * CAL_S + 6 }}>
            <PopPill at={3.2} tone="amber" size={28}>
              <Icon name="user" size={26} /> Changed after Grok
            </PopPill>
          </div>
        )}
        <Cursor x={cur.x} y={cur.y} press={cur.press} tag="Teammate" color="#7c3aed" size={44} />
      </AbsoluteFill>
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 48, display: 'flex', justifyContent: 'center' }}>
        <PopPill at={0.25} tone="ink" size={32}>
          A teammate edits the invite by hand
        </PopPill>
      </div>
      <Note />
      <Sfx at={0.92} name="click" volume={0.7} />
      <Sfx at={2.95} name="click" volume={0.7} />
    </Shot>
  )
}

// ---------------- 6. wrong client ----------------

export const Wrong: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const S = vat('06-wrong-client', 'wrong', 0)
  const w1 = sp(t, S, fps, { damping: 14, stiffness: 260 })
  const w2 = sp(t, S + 0.13, fps, { damping: 14, stiffness: 260 })
  const l2 = sp(t, S + 0.75, fps, { damping: 20, stiffness: 170 })
  const strike = iv(t, S + 1.05, S + 1.35, 0, 1, easeInOut)
  const word = (s: number, txt: string) => (
    <span style={{ display: 'inline-block', transform: `scale(${1.4 - 0.4 * s})`, opacity: Math.min(1, s * 2) }}>{txt}</span>
  )
  return (
    <Shot dur={dur} bg={C.ink}>
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 40, fontFamily: SANS }}>
        <div style={{ fontSize: 190, fontWeight: 500, letterSpacing: '-0.05em', color: '#fff', display: 'flex', gap: 44 }}>
          {word(w1, 'Wrong')}
          {word(w2, 'client.')}
        </div>
        <div style={{ fontSize: 50, color: 'rgba(255,255,255,0.62)', opacity: l2, transform: `translateY(${(1 - l2) * 20}px)`, letterSpacing: '-0.01em' }}>
          It’s Apex GmbH, not{' '}
          <span style={{ position: 'relative', color: 'rgba(255,255,255,0.85)' }}>
            Acme GmbH
            <span style={{ position: 'absolute', left: 0, top: '54%', height: 4, width: `${strike * 100}%`, background: C.red }} />
          </span>
          . Take it back.
        </div>
      </AbsoluteFill>
      <Sfx at={S - 0.02} name="el-impact" volume={0.8} />
      <Sfx at={S} name="sub-hit" volume={0.6} />
      <Sfx at={S + 1.05} name="rewind-tick" volume={0.5} />
    </Shot>
  )
}

// ---------------- 7. rewind ----------------

const ORDER: App[] = ['board', 'calendar', 'gmail', 'stripe', 'slack']
const BEAT0 = 0.75
const BEAT = Math.max(1.72, (DUR['07-rewind'] - BEAT0 - 2.4) / 5)
const beatAt = (i: number) => BEAT0 + i * BEAT
const ZOOM = 1.7
// Hold time already used when the rewind starts: scenes 3 (rest), 4, 5, 6.
export const HOLD_USED_AT_REWIND = DUR['03-five-apps'] - HOLD_START_IN_3 + DUR['04-held'] + DUR['05-person'] + DUR['06-wrong-client']

export const Rewind: React.FC<P> = ({ dur }) => {
  const { t } = useTime()
  const stage = { w: 1400, h: 1080 }
  const all = { fx: stage.w / 2, fy: stage.h / 2, s: 1 }
  const keys: Cam[] = [{ t: 0, ...all }, { t: BEAT0, ...all }]
  ORDER.forEach((a, i) => {
    const tb = beatAt(i)
    const c = centerOf(a)
    if (i > 0) keys.push({ t: tb, ...centerOf(ORDER[i - 1]), s: ZOOM })
    keys.push({ t: tb + 0.42, ...c, s: ZOOM })
  })
  const tEnd = beatAt(ORDER.length)
  keys.push({ t: tEnd - 0.05, ...centerOf('slack'), s: ZOOM })
  keys.push({ t: tEnd + 0.55, ...all })
  keys.push({ t: dur - 0.5, ...all })
  keys.push({ t: dur, ...centerOf('calendar'), s: 2.6 })
  const cam = camAt(t, keys)

  const rs = (i: number) => beatAt(i) + 0.42
  const re = (i: number) => beatAt(i) + 0.95
  const stampAt = (i: number) => beatAt(i) + 1.25
  const idx = (a: App) => ORDER.indexOf(a)
  const outP = (a: App) => iv(t, rs(idx(a)), re(idx(a)), 0, 1, easeInOut)
  const scan = (a: App) => (t >= re(idx(a)) && t <= stampAt(idx(a)) ? (t - re(idx(a))) / (stampAt(idx(a)) - re(idx(a))) : null)
  const done = (a: App) => t >= stampAt(idx(a))
  const ci = idx('calendar')
  const calTry = iv(t, rs(ci), rs(ci) + 0.18, 0, 0.22) * iv(t, rs(ci) + 0.22, rs(ci) + 0.4, 1, 0)
  const calStop = rs(ci) + 0.2
  const amberPulse = t >= calStop ? 0.65 + 0.35 * Math.cos((t - calStop) * 6) : 0
  const ring = (a: App) =>
    a === 'calendar' ? { color: C.amber, a: amberPulse } : { color: C.green, a: iv(t, stampAt(idx(a)), stampAt(idx(a)) + 0.2) }

  const undone = ORDER.filter((a) => a !== 'calendar' && done(a)).length
  const holdLeft = 120 - HOLD_USED_AT_REWIND - t
  const status = (a: App, before: HRow['status']): HRow['status'] => {
    const i = idx(a)
    if (a === 'calendar') return t >= calStop ? { text: 'Someone edited it · needs you', tone: 'amber' } : t >= rs(i) ? { text: 'Undoing…', tone: 'soft' } : before
    if (done(a)) return { text: 'Undone', tone: 'green' }
    if (t >= rs(i)) return { text: 'Undoing…', tone: 'soft' }
    return before
  }
  const struck = (a: App) => (a === 'calendar' ? 0 : iv(t, stampAt(idx(a)), stampAt(idx(a)) + 0.3))
  const rows: HRow[] = [
    { ...ACME_ROWS.board, inP: 1, struck: struck('board'), status: status('board', { text: 'Undo inferred', tone: 'soft' }) },
    { ...ACME_ROWS.calendar, title: 'Added “Acme Launch Kickoff” to your calendar, Mon 21 Dec, 09:00', inP: 1, status: status('calendar', { text: 'Guest invited', tone: 'soft' }) },
    { ...ACME_ROWS.gmail, inP: 1, struck: struck('gmail'), status: status('gmail', { text: `Sends in ${fmtHold(holdLeft)}`, tone: 'amber' }) },
    { ...ACME_ROWS.stripe, inP: 1, struck: struck('stripe'), status: status('stripe', { text: 'Held · uncaptured', tone: 'amber' }) },
    { ...ACME_ROWS.slack, inP: 1, struck: struck('slack'), status: status('slack', { text: 'Fully undoable', tone: 'white', dot: true }) },
  ]
  // Drag handle: from above the list down past each row as its beat starts.
  let handleY = -90
  ORDER.forEach((_, i) => {
    const tb = beatAt(i)
    handleY = lerp(handleY, i * ROW_H - 3, iv(t, tb, tb + 0.4, 0, 1, easeInOut))
  })
  handleY = lerp(handleY, ORDER.length * ROW_H - 30, iv(t, tEnd - 0.1, tEnd + 0.3, 0, 1, easeInOut))
  const finished = t >= tEnd + 0.1
  const zoomBlur = iv(t, dur - 0.28, dur, 0, 14, easeIn)

  return (
    <Shot dur={dur} enter="iris">
      <div style={{ position: 'absolute', left: 0, top: 0, width: stage.w, height: stage.h, overflow: 'hidden', filter: zoomBlur > 0.5 ? `blur(${zoomBlur}px)` : undefined }}>
        <div style={camStyle(cam, stage.w, stage.h)}>
          <Tile app="slack" ring={ring('slack')} scan={scan('slack')} overlay={<Stamp at={stampAt(idx('slack'))} />}>
            <SlackMock outP={outP('slack')} />
          </Tile>
          <Tile app="calendar" ring={ring('calendar')} overlay={<Stamp at={calStop} tone="amber" />}>
            <CalendarMock outP={calTry} title={'Acme Launch Kickoff' + EDIT} amber={amberPulse} />
          </Tile>
          <Tile app="stripe" ring={ring('stripe')} scan={scan('stripe')} overlay={<Stamp at={stampAt(idx('stripe'))} />}>
            <StripeMock canceled={outP('stripe')} />
          </Tile>
          <Tile app="gmail" ring={ring('gmail')} scan={scan('gmail')} overlay={<Stamp at={stampAt(idx('gmail'))} />}>
            <GmailMock outP={outP('gmail')} hold={{ label: `Sends in ${fmtHold(holdLeft)}`, frac: holdLeft / 120 }} />
          </Tile>
          <Tile app="board" ring={ring('board')} scan={scan('board')} overlay={<Stamp at={stampAt(idx('board'))} />}>
            <BoardMock outP={outP('board')} />
          </Tile>
        </div>
      </div>
      <HistoryPanel
        rows={rows}
        big={5 - undone}
        label={finished ? 'change in effect' : 'Undoing…'}
        sub={finished ? '4 undone, each re-read · 1 needs you' : `${undone} of 5 · each one checked in the real app`}
        handleY={handleY}
      />
      <div style={{ position: 'absolute', left: 40, top: 22 }}>
        <PopPill at={0.3} tone="ink" size={26}>
          <Icon name="undo" size={24} color="#fff" stroke={2.6} /> Grok takes it back, newest first
        </PopPill>
      </div>
      <Note />
      {ORDER.map((a, i) => (
        <React.Fragment key={a}>
          <Sfx at={rs(i) - 0.05} name="el-rewind" volume={0.45} />
          <Sfx at={rs(i) + 0.13} name="rewind-tick" volume={0.45} />
          {a !== 'calendar' && <Sfx at={rs(i) + 0.26} name="rewind-tick" volume={0.4} />}
          {a === 'calendar' ? <Sfx at={calStop} name="el-alert" volume={0.7} /> : <Sfx at={stampAt(i)} name="el-confirm" volume={0.6} />}
        </React.Fragment>
      ))}
    </Shot>
  )
}

// ---------------- 8. conflict ----------------

export const Conflict: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const dialogAt = vat('08-conflict', 'invite', 0.12, 0, 'end') + 0.1
  const dIn = sp(t, dialogAt, fps, { damping: 17, stiffness: 200 })
  const click = vat('08-conflict', 'their', 2.17, 1) - 0.12
  const dOut = iv(t, click + 0.15, click + 0.4, 0, 1, easeIn)
  const cur = cursorAt(
    t,
    [
      [0, 1560, 1010],
      [click - 1.4, 1560, 1010],
      [click - 0.3, 1236, 786],
      [dur, 1236, 786],
    ],
    [click],
  )
  const btnPress = iv(t, click - 0.06, click, 0, 1) * iv(t, click, click + 0.15, 1, 0)
  const S = 1920 / 990
  const bgAmber = t < click ? 0.6 + 0.4 * Math.cos(t * 6) : iv(t, click, click + 0.5, 1, 0)
  const D = { x: 470, y: 190, w: 980, h: 680 }
  return (
    <Shot dur={dur} enter="zoom" exit="whipToTop">
      <div style={{ position: 'absolute', left: 0, top: (1080 - 705 * S) / 2 + 120, width: 1920, height: 705 * S }}>
        <Fit w={1920} h={705 * S} nw={990} nh={705}>
          <CalendarMock title={'Acme Launch Kickoff' + EDIT} amber={bgAmber} />
        </Fit>
      </div>
      <AbsoluteFill style={{ background: 'rgba(255,255,255,0.62)', opacity: 1 - 0.6 * dOut }} />
      {dOut < 1 && (
        <div
          style={{
            position: 'absolute',
            left: D.x,
            top: D.y,
            width: D.w,
            height: D.h,
            background: '#fff',
            borderRadius: 30,
            boxShadow: '0 40px 120px rgba(0,0,0,0.22)',
            border: `1.5px solid ${C.line}`,
            padding: '42px 48px',
            fontFamily: SANS,
            color: C.ink,
            transform: `scale(${(0.9 + 0.1 * dIn) * (1 - 0.15 * dOut)})`,
            opacity: Math.min(1, dIn * 1.6) * (1 - dOut),
          }}
        >
          <Pill tone="red" size={20}>
            Changed by someone else
          </Pill>
          <div style={{ fontSize: 46, fontWeight: 500, letterSpacing: '-0.02em', lineHeight: 1.15, marginTop: 22 }}>
            Someone changed this after Grok.
            <br />
            Keep their change?
          </div>
          <div style={{ fontSize: 22, color: C.muted, marginTop: 16 }}>Acme Launch Kickoff · Mon 21 Dec, 09:00 · anna@example.com</div>
          <div style={{ display: 'flex', gap: 18, alignItems: 'center', marginTop: 28 }}>
            <div style={{ flex: 1, background: C.soft, borderRadius: 18, padding: '20px 22px', minHeight: 150 }}>
              <div style={{ fontSize: 18, color: C.muted, marginBottom: 10 }}>Grok left it as</div>
              <div style={{ fontFamily: MONO, fontSize: 21, lineHeight: 1.4 }}>title: Acme Launch Kickoff</div>
            </div>
            <Icon name="arrowRight" size={28} color={C.muted} />
            <div style={{ flex: 1, background: C.redBg, borderRadius: 18, padding: '20px 22px', minHeight: 150 }}>
              <div style={{ fontSize: 18, color: C.muted, marginBottom: 10 }}>It is now</div>
              <div style={{ fontFamily: MONO, fontSize: 21, lineHeight: 1.4 }}>title: Acme Launch Kickoff (moved to 11:00, bring slides)</div>
            </div>
          </div>
          <div style={{ position: 'absolute', right: 48, bottom: 40, display: 'flex', gap: 16 }}>
            <div style={{ width: 200, height: 64, borderRadius: 64, border: `1.5px solid ${C.line}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 23, fontWeight: 500 }}>Overwrite</div>
            <div
              style={{
                width: 300,
                height: 64,
                borderRadius: 64,
                background: C.ink,
                color: '#fff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 23,
                fontWeight: 500,
                transform: `scale(${1 - 0.05 * btnPress})`,
                boxShadow: t > click - 0.55 ? `0 0 0 ${4 * iv(t, click - 0.55, click - 0.3)}px rgba(10,10,10,0.18)` : undefined,
              }}
            >
              Keep their change
            </div>
          </div>
          <div style={{ position: 'absolute', left: 48, bottom: 58, fontSize: 18, color: C.muted, display: 'flex', gap: 10, alignItems: 'center' }}>
            <span style={{ border: `1.5px solid ${C.line}`, borderRadius: 6, padding: '1px 7px', fontFamily: MONO, fontSize: 15 }}>Esc</span> later
          </div>
        </div>
      )}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', flexDirection: 'column', gap: 26 }}>
        <PopPill at={click + 0.3} tone="green" size={50} from="scale">
          <Icon name="check" size={46} stroke={3} /> Their edit stays
        </PopPill>
        <PopPill at={vat('08-conflict', 'rest', click + 1.05)} tone="white" size={32}>
          The rest is redone for Apex GmbH
        </PopPill>
      </AbsoluteFill>
      {dOut < 1 && <Cursor x={cur.x} y={cur.y} press={cur.press} size={46} />}
      <Note />
      <Sfx at={dialogAt} name="conflict-stop" volume={0.55} />
      <Sfx at={click} name="click" volume={0.8} />
      <Sfx at={click + 0.3} name="el-confirm" volume={0.6} />
      <Sfx at={dur - 0.35} name="el-whoosh" volume={0.5} />
    </Shot>
  )
}

// ---------------- 9. inferred undo ----------------

const F9 = '09-inferred'
const LOG: { at: number; verb: string; text: string; tone?: 'muted' | 'green' }[] = [
  { at: vat(F9, 'no', 0.45), verb: 'undo', text: 'none written for this tool', tone: 'muted' },
  { at: vat(F9, 'reads', 0.95), verb: 'read', text: 'board → “Acme Launch” is there' },
  { at: vat(F9, 'works', 1.45), verb: 'infer', text: 'reverse of “add card”: remove it' },
  { at: vat(F9, 'reverse', 1.9, 0, 'end') + 0.1, verb: 'run', text: 'remove “Acme Launch”' },
  { at: vat(F9, 're-read', 2.6), verb: 're-read', text: 'board → diff 0', tone: 'green' },
]
const PROVES = vat(F9, 'proves', 3.05)

export const Inferred: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const W = 700
  const H = (W / 650) * 705
  const title = sp(t, 0.1, fps, { damping: 20, stiffness: 170 })
  return (
    <Shot dur={dur} enter="whipFromBottom">
      <div style={{ position: 'absolute', left: 110, top: 70, fontFamily: SANS, fontSize: 64, fontWeight: 500, letterSpacing: '-0.03em', opacity: title, transform: `translateY(${(1 - title) * 20}px)` }}>
        No undo for this tool? <span style={{ color: C.muted, fontWeight: 400 }}>Grok works one out.</span>
      </div>
      <div style={{ position: 'absolute', left: 110, top: 196, width: W, height: H, borderRadius: 22, overflow: 'hidden', border: `1.5px solid ${C.line}`, boxShadow: '0 24px 60px rgba(0,0,0,0.10)' }}>
        <Fit w={W} h={H} nw={650} nh={705}>
          <BoardMock outP={iv(t, LOG[3].at + 0.05, LOG[3].at + 0.5, 0, 1, easeInOut)} dashed={iv(t, LOG[0].at, LOG[0].at + 0.25) * iv(t, LOG[3].at, LOG[3].at + 0.2, 1, 0)} />
        </Fit>
      </div>
      <div style={{ position: 'absolute', left: 900, top: 232, width: 910, borderRadius: 28, background: C.soft, padding: '40px 44px', fontFamily: MONO, fontSize: 30, lineHeight: 1.0 }}>
        {LOG.map((l, i) => {
          if (t < l.at) return <div key={i} style={{ height: 76 }} />
          const txt = typed(l.text, t, l.at + 0.05, 70)
          const col = l.tone === 'green' ? C.green : l.tone === 'muted' ? C.muted : C.ink
          return (
            <div key={i} style={{ height: 76, display: 'flex', alignItems: 'center', gap: 24, opacity: iv(t, l.at, l.at + 0.1) }}>
              <span style={{ width: 150, color: C.muted }}>{l.verb}</span>
              <span style={{ color: col, fontWeight: l.tone === 'green' ? 500 : 400 }}>{txt}</span>
              {l.tone === 'green' && t > l.at + 0.3 && <Icon name="check" size={30} color={C.green} stroke={3} />}
            </div>
          )
        })}
      </div>
      <div style={{ position: 'absolute', left: 900, top: 712, width: 910, display: 'flex', justifyContent: 'center' }}>
        <Stamp at={PROVES} text="inferred undo, proven by a re-read" size={30} />
      </div>
      <Note />
      {LOG.map((l, i) => (
        <Sfx key={i} at={l.at} name="click" volume={0.35} />
      ))}
      <Sfx at={LOG[3].at} name="el-rewind" volume={0.45} />
      <Sfx at={PROVES} name="el-confirm" volume={0.6} />
    </Shot>
  )
}

// ---------------- 10. honest red ----------------

export const HonestRed: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const head = sp(t, 0.05, fps, { damping: 20, stiffness: 170 })
  const F10 = '10-honest-red'
  const sentAt = vat(F10, 'left', 0.95)
  const redAt = vat(F10, 'red', 1.6)
  const tryAt = Math.min(sentAt + 0.3, redAt - 0.35)
  const row2At = vat(F10, 'sends', 2.25) - 0.1
  const okAt = vat(F10, 'correction', 2.55)
  const left = Math.max(0, 3 - (t / sentAt) * 3)
  const red = iv(t, redAt, redAt + 0.15)
  const row2 = sp(t, row2At, fps, { damping: 17, stiffness: 180 })
  const shake = t > redAt && t < redAt + 0.3 ? Math.sin((t - redAt) * 70) * 10 * (1 - (t - redAt) / 0.3) : 0
  const hy = lerp(-110, 36, iv(t, tryAt, redAt, 0, 1, easeInOut))
  const row = (icon: IconName, title: string, time: string, pill: React.ReactNode, bg = '#fff', border = C.line) => (
    <div style={{ width: 1400, height: 150, borderRadius: 30, background: bg, border: `2px solid ${border}`, display: 'flex', alignItems: 'center', gap: 30, padding: '0 40px', fontFamily: SANS, boxShadow: '0 18px 50px rgba(0,0,0,0.07)' }}>
      <div style={{ width: 76, height: 76, borderRadius: 76, border: `1.5px solid ${C.line}`, background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <Icon name={icon} size={34} />
      </div>
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 33, color: C.ink, letterSpacing: '-0.01em', whiteSpace: 'nowrap' }}>{title}</div>
        <div style={{ fontFamily: MONO, fontSize: 20, color: C.muted, marginTop: 6 }}>{time}</div>
      </div>
      {pill}
    </div>
  )
  const pill1 =
    t < sentAt ? (
      <HoldRing label={`Sends in 0:0${Math.ceil(left)}`} frac={left / 3} size={26} />
    ) : t < redAt ? (
      <Pill tone="soft" size={26}>
        Sent
      </Pill>
    ) : (
      <Pill tone="red" size={26}>
        Can’t unsend: already sent
      </Pill>
    )
  return (
    <Shot dur={dur} enter="whipFromRight">
      <div style={{ position: 'absolute', left: 0, right: 0, top: 150, textAlign: 'center', fontFamily: SANS, fontSize: 76, fontWeight: 500, letterSpacing: '-0.035em', opacity: head, transform: `translateY(${(1 - head) * 24}px)` }}>
        Too late to take back?
      </div>
      <div style={{ position: 'absolute', left: 260, top: 380, transform: `translateX(${shake}px)` }}>
        {row('mail', 'Emailed client@example.com: Revised quote', '16:41', pill1, red > 0 ? C.redBg : '#fff', red > 0 ? C.red : C.line)}
        {t >= tryAt && t < redAt + 0.4 && (
          <div style={{ position: 'absolute', left: 40 + 38 - 27, top: hy, width: 54, height: 54, borderRadius: 54, background: C.ink, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: iv(t, redAt + 0.1, redAt + 0.4, 1, 0) }}>
            <Icon name="grip" size={26} color="#fff" stroke={2.6} />
          </div>
        )}
      </div>
      {t >= row2At && (
        <div style={{ position: 'absolute', left: 260, top: 570, opacity: row2, transform: `translateY(${(1 - row2) * -40}px)` }}>
          {row(
            'send',
            'Sent a correction to client@example.com',
            '16:42',
            t > okAt ? (
              <Pill tone="green" size={26}>
                <Icon name="check" size={24} stroke={3} /> Correction sent
              </Pill>
            ) : (
              <Pill tone="soft" size={26}>
                Sending…
              </Pill>
            ),
          )}
        </div>
      )}
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 120, display: 'flex', justifyContent: 'center' }}>
        <PopPill at={redAt + 0.35} tone="ink" size={34}>
          Honest red, never a fake green
        </PopPill>
      </div>
      <Note text="example" />
      <Sfx at={0} name="el-whoosh" volume={0.45} />
      <Sfx at={sentAt} name="el-pop" volume={0.5} />
      <Sfx at={redAt} name="conflict-stop" volume={0.65} />
      <Sfx at={okAt} name="el-confirm" volume={0.55} />
    </Shot>
  )
}

// ---------------- 11. how ----------------

const APPS: { name: string; icon: IconName }[] = [
  { name: 'Slack', icon: 'hash' },
  { name: 'Calendar', icon: 'calendar' },
  { name: 'Gmail', icon: 'mail' },
  { name: 'Stripe', icon: 'card' },
  { name: 'Board', icon: 'board' },
]

const bez = (p0: number[], p1: number[], p2: number[], p3: number[], u: number) => {
  const a = (1 - u) ** 3
  const b = 3 * (1 - u) ** 2 * u
  const c = 3 * (1 - u) * u ** 2
  const d = u ** 3
  return [a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]]
}

export const How: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const A = [340, 600]
  const B = [850, 600]
  const appX = 1340
  const ys = APPS.map((_, i) => 360 + i * 120)
  const F11 = '11-how'
  const mcpAt = vat(F11, 'mcp', 0.3)
  const chipAt = [vat(F11, 'logs', 1.0), vat(F11, 'holds', 1.22), vat(F11, 'undoes', 1.44), vat(F11, 're-reads', 1.66)]
  const draw = iv(t, mcpAt + 0.1, mcpAt + 0.7, 0, 1, easeInOut)
  const title = sp(t, 0.05, fps, { damping: 20, stiffness: 170 })
  const curves = ys.map((y) => [[B[0] + 150, B[1]], [B[0] + 330, B[1]], [appX - 200, y], [appX - 10, y]])
  const chips = ['log', 'hold', 'undo', 're-read']
  return (
    <Shot dur={dur} enter="zoom" exit="whipToLeft">
      <div style={{ position: 'absolute', left: 120, top: 110, fontFamily: SANS, fontSize: 64, fontWeight: 500, letterSpacing: '-0.03em', opacity: title, transform: `translateY(${(1 - title) * 20}px)` }}>
        Between Grok and your apps. <span style={{ color: C.muted, fontWeight: 400 }}>One MCP endpoint.</span>
      </div>
      <svg width={1920} height={1080} style={{ position: 'absolute', inset: 0 }}>
        <line x1={A[0] + 110} y1={A[1]} x2={lerp(A[0] + 110, B[0] - 160, draw)} y2={B[1]} stroke={C.ink} strokeWidth={3} />
        {curves.map((c, i) => {
          const d = `M${c[0][0]},${c[0][1]} C${c[1][0]},${c[1][1]} ${c[2][0]},${c[2][1]} ${c[3][0]},${c[3][1]}`
          return <path key={i} d={d} stroke={C.faint} strokeWidth={2.5} fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />
        })}
        {t > mcpAt + 0.7 &&
          [0, 1, 2].map((k) => {
            const u = ((t - mcpAt - 0.7) * 1.6 + k / 3) % 1
            return <circle key={k} cx={lerp(A[0] + 110, B[0] - 160, u)} cy={A[1]} r={9} fill={C.ink} />
          })}
        {t > mcpAt + 0.9 &&
          curves.map((c, i) => {
            const u = ((t - mcpAt - 0.9) * 1.3 + i * 0.17) % 1
            const fwd = bez(c[0], c[1], c[2], c[3], u)
            const back = bez(c[0], c[1], c[2], c[3], 1 - ((u + 0.5) % 1))
            return (
              <React.Fragment key={i}>
                <circle cx={fwd[0]} cy={fwd[1]} r={8} fill={C.ink} />
                {t > chipAt[3] && <circle cx={back[0]} cy={back[1]} r={8} fill={C.green} />}
              </React.Fragment>
            )
          })}
      </svg>
      <div style={{ position: 'absolute', left: A[0] - 110, top: A[1] - 42 }}>
        <PopPill at={0.15} tone="white" size={34} from="scale">
          <Icon name="bolt" size={32} /> Grok
        </PopPill>
      </div>
      <div style={{ position: 'absolute', left: B[0] - 160, top: B[1] - 50 }}>
        <PopPill at={mcpAt} tone="ink" size={40} from="scale">
          <Logo size={44} /> Strg+Z <span style={{ fontFamily: MONO, fontSize: 32, opacity: 0.7 }}>/mcp</span>
        </PopPill>
      </div>
      <div style={{ position: 'absolute', left: B[0] - 175, top: B[1] + 80, display: 'flex', gap: 12 }}>
        {chips.map((c, i) => (
          <PopPill key={c} at={chipAt[i]} tone={c === 're-read' ? 'green' : 'soft'} size={24} mono>
            {c}
          </PopPill>
        ))}
      </div>
      {APPS.map((a, i) => (
        <div key={a.name} style={{ position: 'absolute', left: appX, top: ys[i] - 32 }}>
          <PopPill at={mcpAt + 0.4 + i * 0.07} tone="white" size={30} from="scale">
            <Icon name={a.icon} size={28} /> {a.name}
          </PopPill>
        </div>
      ))}
      <Sfx at={mcpAt} name="el-pop" volume={0.55} />
      {chips.map((c, i) => (
        <Sfx key={c} at={chipAt[i]} name="el-pop" volume={0.4} />
      ))}
      <Sfx at={chipAt[3]} name="el-confirm" volume={0.45} />
      <Sfx at={dur - 0.35} name="el-whoosh" volume={0.5} />
    </Shot>
  )
}

// ---------------- 12. built with Grok Build ----------------

const LANES = ['World grid brief', 'Agent loop tools', 'Frontend restyle', 'Demo hardening', 'Readme for judges', 'Live test fixes']
const PRS: number[][] = [
  [1, 7, 13],
  [2, 8, 14],
  [3, 9, 15],
  [4, 10, 16],
  [5, 11],
  [6, 12],
]

export const Build: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const x0 = 560
  const x1 = 1780
  const title = sp(t, 0.05, fps, { damping: 20, stiffness: 170 })
  const speeds = [1.0, 0.86, 0.94, 0.8, 0.9, 0.84]
  const t0 = 0.35
  const span = Math.max(2.7, dur - 1.5)
  let maxPr = 0
  const ticks: number[] = []
  const lanes = LANES.map((name, i) => {
    const p = Math.min(1, Math.max(0, ((t - t0 - i * 0.05) / span) * speeds[i]))
    const head = lerp(x0, x1, easeInOut(p))
    const prs = PRS[i].map((n, k) => {
      const px = lerp(x0, x1, (k + 1) / (PRS[i].length + 0.4))
      const at = t0 + i * 0.05 + (span / speeds[i]) * easeInvApprox((px - x0) / (x1 - x0))
      ticks.push(at)
      if (head >= px) maxPr = Math.max(maxPr, n)
      return { n, px, at, on: head >= px }
    })
    return { name, head, prs, y: 330 + i * 108 }
  })
  return (
    <Shot dur={dur} enter="whipFromRight">
      <div style={{ position: 'absolute', left: 120, top: 100, fontFamily: SANS, opacity: title, transform: `translateY(${(1 - title) * 20}px)` }}>
        <div style={{ fontSize: 74, fontWeight: 500, letterSpacing: '-0.035em' }}>Built with Grok Build</div>
        <div style={{ fontSize: 32, color: C.muted, marginTop: 8 }}>agents working in parallel on one repo</div>
      </div>
      <div style={{ position: 'absolute', right: 140, top: 96, fontFamily: MONO, fontSize: 120, fontWeight: 500, letterSpacing: '-0.04em', color: C.ink, fontVariantNumeric: 'tabular-nums' }}>
        <span style={{ fontSize: 40, color: C.muted, marginRight: 16, letterSpacing: 0 }}>PR</span>#{Math.max(1, maxPr)}
      </div>
      {lanes.map((l) => (
        <React.Fragment key={l.name}>
          <div style={{ position: 'absolute', left: 120, top: l.y - 16, fontFamily: MONO, fontSize: 26, color: C.ink }}>{l.name}</div>
          <div style={{ position: 'absolute', left: x0, top: l.y - 1, width: x1 - x0, height: 2, background: C.line }} />
          <div style={{ position: 'absolute', left: x0, top: l.y - 2, width: l.head - x0, height: 4, background: C.ink, borderRadius: 4 }} />
          {l.prs.map((p) =>
            p.on ? (
              <div key={p.n} style={{ position: 'absolute', left: p.px - 46, top: l.y - 26, transform: `scale(${0.6 + 0.4 * sp(t, p.at, fps, { damping: 12, stiffness: 260 })})` }}>
                <Pill tone="ink" size={22} mono>
                  #{p.n}
                </Pill>
              </div>
            ) : null,
          )}
          <div style={{ position: 'absolute', left: l.head - 12, top: l.y - 12, width: 24, height: 24, borderRadius: 24, background: '#fff', border: `4px solid ${C.ink}` }} />
        </React.Fragment>
      ))}
      {ticks.map((a, i) => (
        <Sfx key={i} at={a} name="rewind-tick" volume={0.3} />
      ))}
    </Shot>
  )
}
// Inverse of easeInOut, by bisection (only used to time the PR pills to the lane heads).
function easeInvApprox(y: number) {
  let lo = 0
  let hi = 1
  for (let k = 0; k < 24; k++) {
    const m = (lo + hi) / 2
    if (easeInOut(m) < y) lo = m
    else hi = m
  }
  return (lo + hi) / 2
}

// ---------------- 13. why now ----------------

export const WhyNow: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const n99 = vat('13-why-now', 'ninety-nine', 1.0)
  const n6 = vat('13-why-now', 'six', 1.2)
  const a = Math.round(iv(t, n99 - 0.6, n99 + 0.35, 0, 99, easeInOut))
  const b = Math.round(iv(t, n6 - 0.3, n6 + 0.3, 0, 6, easeInOut))
  const l1 = sp(t, n99 + 0.5, fps, { damping: 20, stiffness: 170 })
  const l2 = sp(t, n6 + 0.5, fps, { damping: 20, stiffness: 170 })
  const col2 = iv(t, n6 - 0.3, n6 - 0.1)
  const big: React.CSSProperties = { fontFamily: SANS, fontSize: 260, fontWeight: 500, letterSpacing: '-0.06em', lineHeight: 1, color: C.ink, fontVariantNumeric: 'tabular-nums' }
  const lab: React.CSSProperties = { fontFamily: SANS, fontSize: 40, lineHeight: 1.22, color: C.muted, marginTop: 26, maxWidth: 620 }
  return (
    <Shot dur={dur} exit="fade">
      <div style={{ position: 'absolute', left: 200, top: 260 }}>
        <div style={big}>{a}%</div>
        <div style={{ ...lab, opacity: l1 }}>had an agent incident or near miss in the past year</div>
      </div>
      <div style={{ position: 'absolute', left: 959, top: 250, width: 2, height: 520, background: C.line }} />
      <div style={{ position: 'absolute', left: 1080, top: 260, opacity: col2 }}>
        <div style={big}>{b}%</div>
        <div style={{ ...lab, opacity: l2, color: C.ink }}>can reliably catch and undo agent mistakes</div>
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 90, textAlign: 'center', fontFamily: MONO, fontSize: 22, color: C.muted }}>
        EY survey of 1,754 senior leaders · reported by Fortune and Axios, Dec 2026
      </div>
      <Sfx at={n99 + 0.35} name="el-pop" volume={0.55} />
      <Sfx at={n6 + 0.3} name="el-pop" volume={0.55} />
      <Sfx at={dur - 2.0} name="el-riser" volume={0.5} />
    </Shot>
  )
}

// ---------------- 14. end ----------------

export const End: React.FC<P> = ({ dur }) => {
  const { t, fps } = useTime()
  const logo = sp(t, 0.1, fps, { damping: 14, stiffness: 200 })
  const l1 = sp(t, vat('14-end', 'grok', 0.35), fps, { damping: 20, stiffness: 160 })
  const l2at = vat('14-end', 'control', 0.95)
  const l2 = sp(t, l2at, fps, { damping: 18, stiffness: 160 })
  const pillAt = lineEnd('14-end', 1.6) + 0.05
  const foot = iv(t, pillAt + 0.4, pillAt + 0.8)
  const out = iv(t, dur - 0.6, dur, 0, 1)
  return (
    <Shot dur={dur} enter="fade">
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', flexDirection: 'column', fontFamily: SANS, opacity: 1 - out }}>
        <div style={{ transform: `scale(${logo})`, marginBottom: 46 }}>
          <Logo size={96} />
        </div>
        <div style={{ fontSize: 64, color: C.muted, letterSpacing: '-0.025em', opacity: l1, transform: `translateY(${(1 - l1) * 20}px)` }}>Grok Build rewinds your code.</div>
        <div style={{ fontSize: 112, fontWeight: 500, color: C.ink, letterSpacing: '-0.045em', marginTop: 10, opacity: l2, transform: `translateY(${(1 - l2) * 24}px)` }}>
          Strg+Z rewinds the world.
        </div>
        <div style={{ marginTop: 54, height: 90 }}>
          <PopPill at={pillAt} tone="ink" size={42} from="scale">
            Undo you can prove.
          </PopPill>
        </div>
      </AbsoluteFill>
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 80, textAlign: 'center', fontFamily: MONO, fontSize: 28, color: C.ink, opacity: foot * (1 - out) }}>
        github.com/ParcivalLTD/strg-z
      </div>
      <Sfx at={0} name="el-impact" volume={0.55} />
      <Sfx at={l2at} name="sub-hit" volume={0.45} />
      <Sfx at={pillAt} name="el-pop" volume={0.65} />
    </Shot>
  )
}
