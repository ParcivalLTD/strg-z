import React from 'react'
import { C, Icon, IconName, Logo, MONO, SANS, Pill, Tone, lerp } from './kit'

// Each mock renders at a fixed native size; <Fit> scales it into a box.
// Content is exactly what happened in the live run (card 4 / card 7). Layouts and colours only evoke each app.

export const NATIVE = { big: { w: 990, h: 705 }, small: { w: 650, h: 705 } }

export const Fit: React.FC<{ w: number; h: number; nw: number; nh: number; children: React.ReactNode }> = ({ w, h, nw, nh, children }) => {
  const s = Math.min(w / nw, h / nh)
  return (
    <div style={{ width: w, height: h, overflow: 'hidden', position: 'relative' }}>
      <div style={{ width: nw, height: nh, transform: `scale(${s})`, transformOrigin: '0 0', position: 'absolute', left: (w - nw * s) / 2, top: (h - nh * s) / 2 }}>
        {children}
      </div>
    </div>
  )
}

const Bar: React.FC<{ w: number | string; h?: number; c?: string; r?: number; style?: React.CSSProperties }> = ({ w, h = 12, c = '#e6e6e8', r = 6, style }) => (
  <div style={{ width: w, height: h, borderRadius: r, background: c, ...style }} />
)

/** Visible share of an item that enters (inP 0→1) and is taken back (outP 0→1). */
const shown = (inP: number, outP: number) => Math.max(0, Math.min(1, inP) * (1 - Math.min(1, outP)))

// ---------------- Slack ----------------

export const SlackMock: React.FC<{ inP?: number; outP?: number; glow?: number; text?: string }> = ({
  inP = 1,
  outP = 0,
  glow = 0,
  text = 'Acme GmbH goes live Monday at 9:00',
}) => {
  const v = shown(inP, outP)
  const side = ['Threads', 'Activity', 'Later']
  return (
    <div style={{ width: 990, height: 705, display: 'flex', background: '#fff', fontFamily: SANS }}>
      <div style={{ width: 250, background: '#3f0e40', color: 'rgba(255,255,255,0.72)', paddingTop: 22, fontSize: 19 }}>
        <div style={{ padding: '0 22px 18px', color: '#fff', fontSize: 25, fontWeight: 500, display: 'flex', alignItems: 'center', gap: 6 }}>
          grok <Icon name="chevD" size={18} color="#fff" />
        </div>
        <div style={{ height: 1, background: 'rgba(255,255,255,0.15)', marginBottom: 14 }} />
        {side.map((s) => (
          <div key={s} style={{ padding: '7px 22px', display: 'flex', alignItems: 'center', gap: 12 }}>
            <Bar w={18} h={18} r={4} c="rgba(255,255,255,0.35)" />
            {s}
          </div>
        ))}
        <div style={{ padding: '20px 22px 8px', fontSize: 17 }}>Channels</div>
        {['all-grok', 'random', 'social'].map((ch, i) => (
          <div
            key={ch}
            style={{
              margin: '2px 10px',
              padding: '7px 12px',
              borderRadius: 7,
              background: i === 0 ? '#1164a3' : 'transparent',
              color: i === 0 ? '#fff' : undefined,
              fontWeight: i === 0 ? 500 : 400,
              display: 'flex',
              gap: 8,
            }}
          >
            <span style={{ opacity: 0.8 }}>#</span>
            {ch}
          </div>
        ))}
        <div style={{ padding: '20px 22px 8px', fontSize: 17 }}>Apps</div>
        <div style={{ padding: '7px 22px', display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 22, height: 22, borderRadius: 5, background: '#fff', color: '#3f0e40', fontSize: 14, fontWeight: 500, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>S</div>
          StrgAgent
        </div>
      </div>
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <div style={{ height: 70, borderBottom: '1px solid #e8e8e8', display: 'flex', alignItems: 'center', padding: '0 26px', justifyContent: 'space-between' }}>
          <div style={{ fontSize: 25, fontWeight: 500, color: '#1d1c1d' }}># all-grok</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#616061', fontSize: 18, border: '1px solid #ddd', borderRadius: 8, padding: '4px 10px' }}>
            <Icon name="user" size={18} /> 12
          </div>
        </div>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', padding: '0 26px 18px', gap: 22 }}>
          {[0, 1].map((k) => (
            <div key={k} style={{ display: 'flex', gap: 14 }}>
              <div style={{ width: 46, height: 46, borderRadius: 9, background: k ? '#d8d2c8' : '#c9d6df' }} />
              <div style={{ display: 'flex', flexDirection: 'column', gap: 9, paddingTop: 4 }}>
                <Bar w={k ? 120 : 150} h={14} c="#d9d9dc" />
                <Bar w={k ? 360 : 430} h={13} />
                {!k && <Bar w={280} h={13} />}
              </div>
            </div>
          ))}
          <div style={{ height: 96 * v, overflow: 'visible', position: 'relative' }}>
            <div
              style={{
                display: 'flex',
                gap: 14,
                opacity: v,
                transform: `translateY(${(1 - v) * 24}px)`,
                background: `rgba(255, 196, 0, ${0.22 * glow})`,
                margin: '-8px -26px',
                padding: '8px 26px',
              }}
            >
              <div style={{ width: 46, height: 46, borderRadius: 9, background: '#1d1c1d', color: '#fff', fontWeight: 500, fontSize: 22, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>S</div>
              <div>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 9 }}>
                  <span style={{ fontWeight: 500, fontSize: 20, color: '#1d1c1d' }}>StrgAgent</span>
                  <span style={{ fontSize: 12, fontWeight: 500, color: '#616061', background: '#e8e8e8', padding: '1px 5px', borderRadius: 3 }}>APP</span>
                  <span style={{ fontSize: 15, color: '#616061' }}>16:28</span>
                </div>
                <div style={{ fontSize: 23, color: '#1d1c1d', marginTop: 4 }}>{text}</div>
              </div>
            </div>
          </div>
        </div>
        <div style={{ margin: '0 26px 24px', height: 92, border: '1.5px solid #bbb', borderRadius: 11, padding: '16px 18px', fontSize: 20, color: '#8b8a8b' }}>
          Message #all-grok
        </div>
      </div>
    </div>
  )
}

// ---------------- Calendar ----------------

export const CAL = { gutter: 76, head: 72, dayHead: 92, rowH: 108, days: 4 }
export const calEventBox = () => {
  const colW = (990 - CAL.gutter) / CAL.days
  return { x: CAL.gutter + 5, y: CAL.head + CAL.dayHead + CAL.rowH + 3, w: colW - 14, h: CAL.rowH - 6 }
}

export const CalendarMock: React.FC<{ inP?: number; outP?: number; title?: string; amber?: number; caret?: boolean }> = ({
  inP = 1,
  outP = 0,
  title = 'Acme Launch Kickoff',
  amber = 0,
  caret,
}) => {
  const v = shown(inP, outP)
  const colW = (990 - CAL.gutter) / CAL.days
  const days = [
    ['MON', '21'],
    ['TUE', '22'],
    ['WED', '23'],
    ['THU', '24'],
  ]
  const hours = ['8 AM', '9 AM', '10 AM', '11 AM', '12 PM']
  const ev = calEventBox()
  const placeholder = (day: number, row: number, len: number, c: string) => (
    <div
      style={{
        position: 'absolute',
        left: CAL.gutter + day * colW + 5,
        top: CAL.head + CAL.dayHead + row * CAL.rowH + 3,
        width: colW - 14,
        height: len * CAL.rowH - 6,
        borderRadius: 8,
        background: c,
      }}
    />
  )
  return (
    <div style={{ width: 990, height: 705, background: '#fff', fontFamily: SANS, position: 'relative', color: '#3c4043' }}>
      <div style={{ height: CAL.head, display: 'flex', alignItems: 'center', gap: 18, padding: '0 22px', borderBottom: '1px solid #dadce0' }}>
        <Icon name="menu" size={26} color="#5f6368" />
        <div style={{ width: 38, height: 38, borderRadius: 7, border: '2.5px solid #1a73e8', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#1a73e8', fontWeight: 500, fontSize: 16 }}>21</div>
        <div style={{ fontSize: 24 }}>Calendar</div>
        <div style={{ marginLeft: 26, border: '1px solid #dadce0', borderRadius: 9999, padding: '7px 20px', fontSize: 18, fontWeight: 500 }}>Today</div>
        <Icon name="chevL" size={22} color="#5f6368" />
        <Icon name="chevR" size={22} color="#5f6368" />
        <div style={{ fontSize: 25 }}>December 2026</div>
        <div style={{ marginLeft: 'auto', border: '1px solid #dadce0', borderRadius: 9999, padding: '7px 18px', fontSize: 18, fontWeight: 500, display: 'flex', alignItems: 'center', gap: 6 }}>
          4 days <Icon name="chevD" size={18} />
        </div>
      </div>
      <div style={{ position: 'absolute', top: CAL.head, left: CAL.gutter, right: 0, height: CAL.dayHead, display: 'flex' }}>
        {days.map(([d, n]) => (
          <div key={d} style={{ width: colW, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 2 }}>
            <div style={{ fontSize: 14, color: '#70757a', letterSpacing: '0.06em' }}>{d}</div>
            <div style={{ fontSize: 32 }}>{n}</div>
          </div>
        ))}
      </div>
      {hours.map((h, i) => (
        <React.Fragment key={h}>
          <div style={{ position: 'absolute', top: CAL.head + CAL.dayHead + i * CAL.rowH - 9, left: 0, width: CAL.gutter - 12, textAlign: 'right', fontSize: 13, color: '#70757a' }}>{i ? h : ''}</div>
          <div style={{ position: 'absolute', top: CAL.head + CAL.dayHead + i * CAL.rowH, left: CAL.gutter, right: 0, height: 1, background: '#dadce0' }} />
        </React.Fragment>
      ))}
      {days.map((_, i) => (
        <div key={i} style={{ position: 'absolute', top: CAL.head + CAL.dayHead, bottom: 0, left: CAL.gutter + i * colW, width: 1, background: '#dadce0' }} />
      ))}
      {placeholder(1, 2, 1, '#d4e6d7')}
      {placeholder(2, 0, 1.5, '#e3dcf2')}
      {placeholder(3, 3, 1, '#d4e6d7')}
      {placeholder(0, 3.5, 1, '#e8eaed')}
      <div
        style={{
          position: 'absolute',
          left: ev.x,
          top: ev.y,
          width: ev.w,
          height: ev.h,
          borderRadius: 9,
          background: '#039be5',
          color: '#fff',
          padding: '9px 12px',
          opacity: v,
          transform: `scale(${0.7 + 0.3 * v})`,
          transformOrigin: '20% 30%',
          boxShadow: amber > 0 ? `0 0 0 ${5 * amber}px rgba(217,119,6,${0.9 * amber}), 0 8px 24px rgba(0,0,0,0.15)` : '0 4px 12px rgba(0,0,0,0.12)',
          overflow: 'hidden',
        }}
      >
        <div style={{ fontSize: 19, fontWeight: 500, lineHeight: 1.22 }}>
          {title}
          {caret && <span style={{ display: 'inline-block', width: 2, height: 20, background: '#fff', marginLeft: 1, verticalAlign: -3 }} />}
        </div>
        <div style={{ fontSize: 16, marginTop: 3, opacity: 0.9 }}>9 – 10am</div>
      </div>
    </div>
  )
}

// ---------------- Gmail ----------------

/** Strg+Z's hold ring, drawn on top of the app it holds. */
export const HoldRing: React.FC<{ label: string; frac: number; size?: number; tone?: 'ink' | 'red' }> = ({ label, frac, size = 22, tone = 'ink' }) => {
  const r = size * 0.62
  const L = 2 * Math.PI * r
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: size * 0.5,
        padding: `${size * 0.42}px ${size * 0.95}px ${size * 0.42}px ${size * 0.55}px`,
        borderRadius: 9999,
        background: tone === 'red' ? C.red : C.ink,
        color: '#fff',
        fontFamily: SANS,
        fontSize: size,
        fontWeight: 500,
        whiteSpace: 'nowrap',
        boxShadow: '0 10px 30px rgba(0,0,0,0.25)',
      }}
    >
      <svg width={r * 2 + 6} height={r * 2 + 6} viewBox={`0 0 ${r * 2 + 6} ${r * 2 + 6}`}>
        <circle cx={r + 3} cy={r + 3} r={r} stroke="rgba(255,255,255,0.25)" strokeWidth={3.5} fill="none" />
        <circle
          cx={r + 3}
          cy={r + 3}
          r={r}
          stroke="#fff"
          strokeWidth={3.5}
          fill="none"
          strokeDasharray={L}
          strokeDashoffset={L * (1 - frac)}
          strokeLinecap="round"
          transform={`rotate(-90 ${r + 3} ${r + 3})`}
        />
      </svg>
      {label}
    </div>
  )
}

export const GmailMock: React.FC<{ inP?: number; outP?: number; hold?: { label: string; frac: number } | null }> = ({ inP = 1, outP = 0, hold }) => {
  const v = shown(inP, outP)
  const rail: IconName[] = ['inbox', 'star', 'send', 'file']
  return (
    <div style={{ width: 650, height: 705, background: '#f6f8fc', fontFamily: SANS, position: 'relative', color: '#1f1f1f' }}>
      <div style={{ height: 70, display: 'flex', alignItems: 'center', gap: 14, padding: '0 18px' }}>
        <Icon name="menu" size={24} color="#5f6368" />
        <Icon name="mail" size={30} color="#ea4335" stroke={2.4} />
        <div style={{ fontSize: 22, color: '#5f6368' }}>Mail</div>
        <div style={{ flex: 1, marginLeft: 12, height: 46, borderRadius: 9999, background: '#e9eef6', display: 'flex', alignItems: 'center', gap: 10, padding: '0 16px', color: '#5f6368', fontSize: 17 }}>
          <Icon name="search" size={20} /> Search mail
        </div>
      </div>
      <div style={{ display: 'flex', height: 635 }}>
        <div style={{ width: 82, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 18, paddingTop: 6 }}>
          <div style={{ width: 56, height: 56, borderRadius: 16, background: '#c2e7ff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Icon name="pencil" size={24} color="#001d35" />
          </div>
          {rail.map((r) => (
            <div key={r} style={{ width: 56, height: 32, borderRadius: 16, background: r === 'file' ? '#d3e3fd' : 'transparent', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Icon name={r} size={21} color="#444746" />
            </div>
          ))}
        </div>
        <div style={{ flex: 1, background: '#fff', borderRadius: 16, margin: '0 16px 16px 0', padding: '18px 22px', position: 'relative' }}>
          <div style={{ fontSize: 22, fontWeight: 500, marginBottom: 16 }}>Drafts</div>
          <div
            style={{
              border: '1px solid #dfe3e8',
              borderRadius: 12,
              overflow: 'hidden',
              boxShadow: '0 6px 18px rgba(0,0,0,0.08)',
              opacity: v,
              transform: `translateY(${(1 - Math.min(1, inP)) * 40}px) scale(${1 - 0.05 * Math.min(1, outP)})`,
            }}
          >
            <div style={{ background: '#f2f6fc', padding: '12px 16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 17, fontWeight: 500 }}>
              Acme GmbH contract is live <Icon name="x" size={18} color="#444746" />
            </div>
            <div style={{ padding: '11px 16px', borderBottom: '1px solid #eef0f2', fontSize: 17, display: 'flex', gap: 10, alignItems: 'center' }}>
              <span style={{ color: '#5f6368' }}>To</span>
              <span style={{ background: '#f1f3f4', borderRadius: 9999, padding: '3px 12px' }}>anna@example.com</span>
            </div>
            <div style={{ padding: '11px 16px', borderBottom: '1px solid #eef0f2', fontSize: 17 }}>Acme GmbH contract is live</div>
            <div style={{ padding: '16px 16px 10px', fontSize: 17, lineHeight: 1.5 }}>
              Hi Anna,
              <br />
              the Acme GmbH contract is live.
              <Bar w="80%" h={11} style={{ marginTop: 14 }} />
              <Bar w="55%" h={11} style={{ marginTop: 10 }} />
            </div>
            <div style={{ padding: '10px 16px 16px', display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ background: '#0b57d0', color: '#fff', borderRadius: 9999, padding: '9px 24px', fontSize: 17, fontWeight: 500 }}>Send</div>
              <Icon name="file" size={20} color="#5f6368" />
            </div>
          </div>
          {hold && v > 0.05 && (
            <div style={{ position: 'absolute', right: 26, top: 412, opacity: v }}>
              <HoldRing label={hold.label} frac={hold.frac} size={22} />
            </div>
          )}
          {outP > 0.55 && (
            <div style={{ position: 'absolute', left: 22, bottom: 22, background: '#303030', color: '#fff', borderRadius: 8, padding: '12px 18px', fontSize: 16, opacity: Math.min(1, (outP - 0.55) * 4) }}>
              Draft discarded
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// ---------------- Stripe ----------------

export const StripeMock: React.FC<{ inP?: number; canceled?: number; highlight?: number }> = ({ inP = 1, canceled = 0, highlight = 0 }) => {
  const v = Math.min(1, inP)
  const ink = '#1a1f36'
  const sub = '#697386'
  const cols = '160px 190px 1fr'
  return (
    <div style={{ width: 650, height: 705, background: '#fff', fontFamily: SANS, color: ink, position: 'relative' }}>
      <div style={{ height: 6, background: '#f7a35c' }} />
      <div style={{ height: 76, display: 'flex', alignItems: 'center', gap: 14, padding: '0 26px' }}>
        <div style={{ width: 38, height: 38, borderRadius: 9, background: '#635bff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <Icon name="card" size={22} color="#fff" />
        </div>
        <div style={{ fontSize: 27, fontWeight: 500 }}>Payments</div>
        <div style={{ marginLeft: 'auto', fontSize: 14, fontWeight: 500, color: '#b8580f', background: '#fdebd9', borderRadius: 6, padding: '4px 10px' }}>Test mode</div>
      </div>
      <div style={{ display: 'flex', gap: 26, padding: '0 26px', fontSize: 16, color: sub, borderBottom: '1px solid #e3e8ee' }}>
        {['All', 'Succeeded', 'Uncaptured', 'Refunded'].map((x, i) => (
          <div key={x} style={{ padding: '10px 0', color: i === 0 ? '#635bff' : sub, fontWeight: i === 0 ? 500 : 400, borderBottom: i === 0 ? '2.5px solid #635bff' : 'none' }}>
            {x}
          </div>
        ))}
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: cols, padding: '16px 26px 10px', fontSize: 12.5, color: sub, letterSpacing: '0.07em', fontWeight: 500 }}>
        <div>AMOUNT</div>
        <div>STATUS</div>
        <div>CUSTOMER</div>
      </div>
      <div style={{ height: 92 * v, overflow: 'hidden' }}>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: cols,
            alignItems: 'center',
            padding: '14px 26px',
            borderTop: '1px solid #e3e8ee',
            opacity: v,
            transform: `translateY(${(1 - v) * -20}px)`,
            background: `rgba(99, 91, 255, ${0.08 * highlight})`,
          }}
        >
          <div style={{ fontSize: 20, fontWeight: 500, position: 'relative', color: lerpColor(canceled) }}>
            €250.00 <span style={{ color: sub, fontWeight: 400, fontSize: 15 }}>EUR</span>
            <div style={{ position: 'absolute', left: 0, top: '52%', height: 2, width: `${74 * canceled}%`, background: sub }} />
          </div>
          <div style={{ position: 'relative', height: 30 }}>
            {[0, 1].map((k) => (
              <div
                key={k}
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                  fontSize: 15,
                  fontWeight: 500,
                  borderRadius: 6,
                  padding: '4px 9px',
                  background: '#ebeef1',
                  color: '#545969',
                  opacity: k === 0 ? 1 - canceled : canceled,
                }}
              >
                <Icon name={k === 0 ? 'clock' : 'ban'} size={15} />
                {k === 0 ? 'Uncaptured' : 'Canceled'}
              </div>
            ))}
          </div>
          <div>
            <div style={{ fontSize: 17 }}>Muster GmbH</div>
            <div style={{ fontSize: 14, color: sub, marginTop: 2 }}>Acme launch deposit</div>
          </div>
        </div>
      </div>
      {[0, 1, 2, 3].map((k) => (
        <div key={k} style={{ display: 'grid', gridTemplateColumns: cols, alignItems: 'center', padding: '20px 26px', borderTop: '1px solid #e3e8ee' }}>
          <Bar w={[90, 70, 100, 80][k]} h={14} c="#e3e8ee" />
          <Bar w={92} h={22} c="#eef1f4" />
          <Bar w={[150, 120, 170, 130][k]} h={14} c="#e3e8ee" />
        </div>
      ))}
    </div>
  )
}
const lerpColor = (p: number) => (p > 0.5 ? '#8792a2' : '#1a1f36')

// ---------------- Project board ----------------

export const BoardMock: React.FC<{ inP?: number; outP?: number; tag?: React.ReactNode; dashed?: number }> = ({ inP = 1, outP = 0, tag, dashed = 0 }) => {
  const v = shown(inP, outP)
  const card = (k: number, w1: number, w2: number) => (
    <div key={k} style={{ background: '#fff', borderRadius: 9, padding: '14px 14px', boxShadow: '0 1px 2px rgba(9,30,66,0.25)', display: 'flex', flexDirection: 'column', gap: 9 }}>
      <Bar w={w1} h={13} c="#dfe1e6" />
      <Bar w={w2} h={11} c="#ebecf0" />
    </div>
  )
  return (
    <div style={{ width: 650, height: 705, background: '#f7f8f9', fontFamily: SANS, color: '#172b4d', position: 'relative' }}>
      <div style={{ height: 76, display: 'flex', alignItems: 'center', gap: 14, padding: '0 24px', background: '#fff', borderBottom: '1px solid #e4e6ea' }}>
        <div style={{ width: 38, height: 38, borderRadius: 9, background: '#0c66e4', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <Icon name="board" size={22} color="#fff" />
        </div>
        <div style={{ fontSize: 25, fontWeight: 500 }}>Project board</div>
        <div style={{ marginLeft: 'auto', fontSize: 15, background: '#f1f2f4', borderRadius: 9999, padding: '6px 14px', color: '#44546f' }}>Launches</div>
      </div>
      <div style={{ display: 'flex', gap: 16, padding: 20 }}>
        {['To do', 'In progress'].map((col, ci) => (
          <div key={col} style={{ width: 297, background: '#ebecf0', borderRadius: 13, padding: 12, display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ fontSize: 17, fontWeight: 500, padding: '4px 4px 6px', display: 'flex', justifyContent: 'space-between' }}>
              {col} <span style={{ color: '#626f86', fontWeight: 400 }}>{ci === 0 ? 2 + (v > 0.5 ? 1 : 0) : 2}</span>
            </div>
            {ci === 0 && (
              <div style={{ height: 104 * v, position: 'relative' }}>
                <div
                  style={{
                    background: '#fff',
                    borderRadius: 9,
                    padding: '14px 14px',
                    boxShadow: `0 ${2 + 10 * (1 - v)}px ${4 + 18 * (1 - v)}px rgba(9,30,66,0.25)`,
                    opacity: v,
                    transform: `translateY(${(1 - v) * -70}px) rotate(${(1 - v) * 4}deg)`,
                    outline: dashed > 0 ? `2.5px dashed rgba(10,10,10,${0.5 * dashed})` : undefined,
                    outlineOffset: 4,
                  }}
                >
                  <div style={{ display: 'inline-block', fontSize: 13, fontWeight: 500, background: '#baf3db', color: '#216e4e', borderRadius: 4, padding: '2px 8px' }}>Launch</div>
                  <div style={{ fontSize: 20, fontWeight: 500, marginTop: 8 }}>Acme Launch</div>
                </div>
              </div>
            )}
            {ci === 0 ? [card(0, 180, 120), card(1, 150, 90)] : [card(2, 200, 140), card(3, 160, 110)]}
          </div>
        ))}
      </div>
      {tag}
    </div>
  )
}

// ---------------- Strg+Z History (the product) ----------------

export type HRow = {
  key: string
  icon: IconName
  title: string
  time: string
  status?: { text: string; tone: Tone; dot?: boolean; ring?: number }
  inP: number
  struck?: number
  spin?: boolean
}

export const ROW_H = 132

export const HistoryPanel: React.FC<{
  rows: HRow[] // newest first
  big: React.ReactNode
  label: string
  sub: string
  handleY?: number | null
  width?: number
}> = ({ rows, big, label, sub, handleY, width = 520 }) => {
  let y = 0
  const placed = rows.map((r) => {
    const top = y
    y += ROW_H * Math.min(1, Math.max(0, r.inP))
    return { r, top }
  })
  const listTop = 372
  const visible = placed.filter((p) => p.r.inP > 0.02)
  const spineLen = visible.length ? visible[visible.length - 1].top + 24 : 0
  return (
    <div style={{ position: 'absolute', right: 0, top: 0, width, height: 1080, background: '#fff', borderLeft: `1.5px solid ${C.line}`, fontFamily: SANS }}>
      <div style={{ position: 'absolute', left: 40, top: 40, display: 'flex', alignItems: 'center', gap: 14 }}>
        <Logo size={42} />
        <div style={{ fontSize: 26, fontWeight: 500, color: C.ink }}>Strg+Z</div>
      </div>
      <div style={{ position: 'absolute', left: 40, top: 128, display: 'flex', alignItems: 'baseline', gap: 16 }}>
        <div style={{ fontSize: 124, fontWeight: 500, color: C.ink, letterSpacing: '-0.04em', lineHeight: 1, fontVariantNumeric: 'tabular-nums' }}>{big}</div>
        <div style={{ fontSize: 30, fontWeight: 500, color: C.ink }}>{label}</div>
      </div>
      <div style={{ position: 'absolute', left: 40, top: 278, fontSize: 21, color: C.muted }}>{sub}</div>
      <div style={{ position: 'absolute', left: 40, right: 40, top: 334, height: 1.5, background: C.line }} />
      <div style={{ position: 'absolute', left: 0, top: listTop, width }}>
        {spineLen > 0 && <div style={{ position: 'absolute', left: 63, top: 24, width: 2, height: spineLen, background: C.line }} />}
        {placed.map(({ r, top }) => {
          const p = Math.min(1, Math.max(0, r.inP))
          if (p <= 0.01) return null
          const st = r.struck ?? 0
          return (
            <div key={r.key} style={{ position: 'absolute', left: 0, top, width, opacity: p, transform: `translateY(${(1 - p) * -18}px)` }}>
              <div
                style={{
                  position: 'absolute',
                  left: 40,
                  top: 0,
                  width: 48,
                  height: 48,
                  borderRadius: 48,
                  background: '#fff',
                  border: `1.5px solid ${C.line}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: C.ink,
                }}
              >
                <Icon name={r.icon} size={22} />
              </div>
              <div style={{ position: 'absolute', left: 108, top: 0, right: 34 }}>
                <div style={{ fontSize: 22, lineHeight: 1.28, color: st > 0.5 ? C.muted : C.ink, position: 'relative' }}>
                  <span
                    style={{
                      backgroundImage: `linear-gradient(${C.muted}, ${C.muted})`,
                      backgroundSize: `${st * 100}% 1.5px`,
                      backgroundPosition: '0 58%',
                      backgroundRepeat: 'no-repeat',
                    }}
                  >
                    {r.title}
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 10 }}>
                  <div style={{ fontFamily: MONO, fontSize: 16, color: C.muted }}>{r.time}</div>
                  {r.status && (
                    <Pill tone={r.status.tone} size={17}>
                      {r.status.tone === 'green' && r.status.text.startsWith('Undone') && <Icon name="check" size={16} stroke={3} />}
                      {r.status.text}
                      {r.status.dot && <span style={{ width: 9, height: 9, borderRadius: 9, background: C.green }} />}
                    </Pill>
                  )}
                </div>
              </div>
            </div>
          )
        })}
        {handleY != null && (
          <div
            style={{
              position: 'absolute',
              left: 64 - 27,
              top: handleY,
              width: 54,
              height: 54,
              borderRadius: 54,
              background: C.ink,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 8px 24px rgba(0,0,0,0.3)',
            }}
          >
            <Icon name="grip" size={26} color="#fff" stroke={2.6} />
          </div>
        )}
      </div>
    </div>
  )
}

export const ACME_ROWS = {
  slack: { key: 'slack', icon: 'hash' as IconName, title: 'Posted in Slack: Acme GmbH goes live Monday at 9:00.', time: '16:28' },
  stripe: { key: 'stripe', icon: 'card' as IconName, title: 'Charged €250.00 to Muster GmbH', time: '16:28' },
  gmail: { key: 'gmail', icon: 'mail' as IconName, title: 'Emailed anna@example.com: Acme GmbH contract is live', time: '16:28' },
  calendar: { key: 'calendar', icon: 'calendar' as IconName, title: 'Added “Acme Launch Kickoff” to your calendar, Mon 21 Dec, 09:00', time: '16:28' },
  board: { key: 'board', icon: 'board' as IconName, title: 'Added “Acme Launch” to the board', time: '16:29' },
}

export const fmtHold = (secLeft: number) => {
  const s = Math.max(0, Math.ceil(secLeft))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export { lerp }
