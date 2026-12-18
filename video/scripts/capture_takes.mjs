#!/usr/bin/env node
/**
 * Records the live Strg+Z History UI (headless, 960x1080) while Grok runs real task cards.
 * Real apps are recorded separately (scripts/rec_region.sh); both log wall-clock times so the
 * film can line them up.
 *
 *   node scripts/capture_takes.mjs rewind   # reset -> card 4 -> drag the handle all the way back
 *   node scripts/capture_takes.mjs launch   # reset -> card 4 -> wait for out/raw/go -> card 7
 *   node scripts/capture_takes.mjs voice    # just records the page (for the Mazed beat), until out/raw/stop
 *
 * Output: out/raw/<take>.webm + out/raw/<take>.events.json ({ t0, events: [{ t, e }] }, ms epoch)
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const VIDEO_DIR = path.resolve(__dirname, '..')
const RAW = path.join(VIDEO_DIR, 'out', 'raw')
const API = process.env.STRGZ_API_URL || 'http://127.0.0.1:8000'
const UI = process.env.STRGZ_UI_URL || 'http://localhost:5173'
const TAKE = process.argv[2] || 'rewind'
const W = 960
const H = 1080

fs.mkdirSync(RAW, { recursive: true })
const goFile = path.join(RAW, 'go')
const stopFile = path.join(RAW, 'stop')
for (const f of [goFile, stopFile, path.join(RAW, 'go2')]) fs.rmSync(f, { force: true })

function browserPath() {
  const stack = [path.join(VIDEO_DIR, 'node_modules', '.remotion')]
  while (stack.length) {
    const dir = stack.pop()
    if (!fs.existsSync(dir)) continue
    for (const d of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, d.name)
      if (d.isDirectory()) stack.push(full)
      else if (d.name === 'chrome-headless-shell' || d.name === 'chrome') return full
    }
  }
  return undefined
}

async function api(method, endpoint, body) {
  const res = await fetch(`${API}${endpoint}`, {
    method,
    headers: body ? { 'content-type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  const text = await res.text()
  if (!res.ok) throw new Error(`${method} ${endpoint} -> ${res.status} ${text.slice(0, 300)}`)
  return text ? JSON.parse(text) : {}
}

const log = { take: TAKE, t0: 0, events: [] }
const mark = (e, extra = {}) => {
  log.events.push({ t: Date.now(), e, ...extra })
  console.log(`[${((Date.now() - log.t0) / 1000).toFixed(1)}s] ${e}`)
  fs.writeFileSync(path.join(RAW, `${TAKE}.events.json`), JSON.stringify(log, null, 2))
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const waitFor = async (file, maxMs) => {
  const end = Date.now() + maxMs
  while (!fs.existsSync(file) && Date.now() < end) await sleep(300)
}

async function runCard(n) {
  mark(`card${n}-start`)
  const r = await api('POST', '/api/agent/run', { card: n, wait: true })
  mark(`card${n}-done`, { state: r.state, steps: (r.steps || []).length, reply: (r.reply || '').slice(0, 400) })
  return r
}

async function dragAllBack(page) {
  const handle = page.getByRole('slider', { name: /drag back to undo/i }).first()
  await handle.waitFor({ state: 'visible', timeout: 10000 })
  const hb = await handle.boundingBox()
  const rows = page.locator('ol.list > li')
  const n = await rows.count()
  const last = await rows.nth(n - 1).boundingBox()
  const x = hb.x + hb.width / 2
  const y0 = hb.y + hb.height / 2
  const y1 = last.y + last.height - 4
  await page.mouse.move(x - 120, y0 - 60)
  await page.mouse.move(x, y0, { steps: 20 })
  await sleep(350)
  await page.mouse.down()
  mark('drag-start', { rows: n })
  // slow, readable pull down the spine
  const steps = 60
  for (let i = 1; i <= steps; i++) {
    await page.mouse.move(x, y0 + ((y1 - y0) * i) / steps)
    await sleep(28)
  }
  await sleep(450)
  await page.mouse.up()
  mark('drag-release')
}

async function waitSettled(maxMs = 90000) {
  const end = Date.now() + maxMs
  while (Date.now() < end) {
    const { actions } = await api('GET', '/api/actions')
    if (!actions.some((a) => a.status === 'undoing')) return actions
    await sleep(500)
  }
  return (await api('GET', '/api/actions')).actions
}

const MIC = process.env.FAKE_MIC_WAV
const browser = await chromium.launch({
  executablePath: browserPath(),
  headless: true,
  args: MIC
    ? [
        '--use-fake-ui-for-media-stream',
        '--use-fake-device-for-media-stream',
        `--use-file-for-fake-audio-capture=${MIC}%noloop`,
        '--autoplay-policy=no-user-gesture-required',
      ]
    : [],
})
const ctx = await browser.newContext({
  viewport: { width: W, height: H },
  deviceScaleFactor: 1,
  recordVideo: { dir: RAW, size: { width: W, height: H } },
})
const page = await ctx.newPage()
log.t0 = Date.now()
mark('page-open')

try {
  if (TAKE !== 'voice' && TAKE !== 'idle') {
    await api('POST', '/api/reset')
    mark('reset')
  }
  await page.goto(`${UI}/`, { waitUntil: 'networkidle' })
  await sleep(1500)
  mark('ui-ready')

  if (TAKE === 'rewind') {
    await runCard(4)
    await sleep(2500)
    await dragAllBack(page)
    const after = await waitSettled()
    mark('settled', { statuses: after.map((a) => `${a.id}:${a.tool}:${a.status}`) })
    await sleep(3500)
  } else if (TAKE === 'launch') {
    await runCard(4)
    await sleep(2000)
    mark('waiting-for-go')
    await waitFor(goFile, 10 * 60 * 1000)
    mark('go')
    await sleep(1000)
    await runCard(7)
    const after = await waitSettled()
    mark('settled', { statuses: after.map((a) => `${a.id}:${a.tool}:${a.status}`) })
    await sleep(3000)
    mark('waiting-for-go2')
    await waitFor(path.join(RAW, 'go2'), 5 * 60 * 1000)
    mark('go2')
    await sleep(1000)
    await dragAllBack(page)
    const end = await waitSettled()
    mark('settled-2', { statuses: end.map((a) => `${a.id}:${a.tool}:${a.status}`) })
    await sleep(4000)
  } else if (TAKE === 'voice') {
    const before = (await api('GET', '/api/actions')).actions
    const target = [...before].reverse().find((a) => a.tool === 'slack_post_message' && a.status === 'done')
    mark('target', { id: target?.id })
    const talk = page.getByRole('button', { name: /talk/i }).first()
    await talk.click()
    mark('talk-clicked')
    const end = Date.now() + 60000
    while (Date.now() < end) {
      const { actions } = await api('GET', '/api/actions')
      const row = actions.find((a) => a.id === target?.id)
      if (row && row.status !== 'done' && row.status !== 'undoing') {
        mark('target-' + row.status)
        break
      }
      await sleep(500)
    }
    await sleep(5000)
  } else {
    mark('waiting-for-stop')
    await waitFor(stopFile, 10 * 60 * 1000)
    await sleep(1500)
  }
} catch (err) {
  mark('error', { message: String(err?.message || err) })
} finally {
  const video = page.video()
  await ctx.close()
  const src = video ? await video.path() : null
  if (src) {
    const dst = path.join(RAW, `${TAKE}.webm`)
    fs.renameSync(src, dst)
    mark('saved', { file: dst })
  }
  await browser.close()
}
