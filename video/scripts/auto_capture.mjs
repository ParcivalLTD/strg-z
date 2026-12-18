#!/usr/bin/env node
/**
 * Fully automatic Playwright screen-capture director for Strg+Z launch film.
 * Drives the running Strg+Z UI at 1920x1080 (using Remotion's already-cached Chrome Headless Shell)
 * and outputs crisp 30fps H.264 clips into video/public/clips/:
 *   - clip-1-chaos.mp4      (Card 4 "Acme launch" firing across real apps)
 *   - clip-2-human-edit.mp4 (Live state / second-screen view as human edits Calendar)
 *   - clip-3-rewind.mp4     (Click "Undo everything" / rewind -> halts on ConflictDialog)
 *   - clip-4-voice-red.mp4  (Resolve conflict cleanly -> verified clean state)
 *
 * Usage:
 *   node scripts/auto_capture.mjs --live   # Drives real backend (:8000) + real apps, then runs demo_reset.sh
 *   node scripts/auto_capture.mjs --mock   # Fast 15s offline capture using ?mock=1
 */

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const VIDEO_DIR = path.resolve(__dirname, '..')
const REPO_DIR = path.resolve(VIDEO_DIR, '..')
const CLIPS_DIR = path.join(VIDEO_DIR, 'public', 'clips')
const RAW_DIR = path.join(VIDEO_DIR, 'out', 'raw_captures')

const API_URL = process.env.STRGZ_API_URL || 'http://127.0.0.1:8000'
let UI_URL = process.env.STRGZ_UI_URL || 'http://localhost:5173'
const MODE = process.argv.includes('--mock') ? 'mock' : 'live'

fs.mkdirSync(CLIPS_DIR, { recursive: true })
fs.mkdirSync(RAW_DIR, { recursive: true })

function findBrowserExecutable() {
  const remotionRoot = path.join(VIDEO_DIR, 'node_modules', '.remotion')
  if (fs.existsSync(remotionRoot)) {
    const stack = [remotionRoot]
    while (stack.length) {
      const dir = stack.pop()
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name)
        if (entry.isDirectory()) stack.push(full)
        else if (entry.name === 'chrome-headless-shell' || entry.name === 'chrome') return full
      }
    }
  }
  return undefined
}

async function api(method, endpoint, body) {
  const res = await fetch(`${API_URL}${endpoint}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw new Error(`${method} ${endpoint} -> HTTP ${res.status}`)
  return res.json()
}

function transcodeWebmToMp4(webmPath, mp4Path, trimStartSec = 0.25) {
  execFileSync(
    'ffmpeg',
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-y',
      '-ss',
      String(trimStartSec),
      '-i',
      webmPath,
      '-vf',
      'fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0d0d0f',
      '-c:v',
      'libx264',
      '-preset',
      'fast',
      '-crf',
      '18',
      '-pix_fmt',
      'yuv420p',
      '-an',
      '-movflags',
      '+faststart',
      mp4Path,
    ],
    { stdio: 'inherit' },
  )
}

async function injectCursor(page) {
  await page.addStyleTag({
    content: `
      #strgz-cursor {
        position: fixed; z-index: 999999; pointer-events: none;
        width: 22px; height: 22px; border-radius: 50%;
        background: rgba(237, 237, 237, 0.92);
        border: 2px solid #0d0d0f;
        box-shadow: 0 2px 10px rgba(0,0,0,0.45);
        transform: translate(-50%, -50%) scale(1);
        transition: transform 110ms ease;
        left: -40px; top: -40px;
      }
      #strgz-cursor.down { transform: translate(-50%, -50%) scale(0.72); }
    `,
  })
  await page.evaluate(() => {
    const el = document.createElement('div')
    el.id = 'strgz-cursor'
    document.body.appendChild(el)
    window.addEventListener('mousemove', (e) => {
      el.style.left = `${e.clientX}px`
      el.style.top = `${e.clientY}px`
    })
    window.addEventListener('mousedown', () => el.classList.add('down'))
    window.addEventListener('mouseup', () => el.classList.remove('down'))
  })
}

async function glideClick(page, locator) {
  await locator.waitFor({ state: 'visible', timeout: 15000 })
  const box = await locator.boundingBox()
  if (!box) throw new Error('Target element has no bounding box')
  const x = box.x + box.width / 2
  const y = box.y + box.height / 2
  await page.mouse.move(x, y, { steps: 28 })
  await page.waitForTimeout(260)
  await page.mouse.down()
  await page.waitForTimeout(110)
  await page.mouse.up()
}

async function recordSegment(browser, name, fn) {
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    deviceScaleFactor: 1,
    colorScheme: 'dark',
    recordVideo: { dir: RAW_DIR, size: { width: 1920, height: 1080 } },
  })
  const page = await context.newPage()
  const video = page.video()
  try {
    await fn(page)
  } finally {
    await context.close()
  }
  const webmPath = await video.path()
  const mp4Path = path.join(CLIPS_DIR, `${name}.mp4`)
  transcodeWebmToMp4(webmPath, mp4Path)
  try {
    fs.unlinkSync(webmPath)
  } catch {
    // ignore cleanup error
  }
  console.log(`  ✓ saved public/clips/${name}.mp4`)
}

function patchRealCalendarEvent(eventId) {
  execFileSync(
    'uv',
    [
      'run',
      '--directory',
      path.join(REPO_DIR, 'backend'),
      'python',
      '-c',
      `from strgz.services import calendar as gcal; gcal._service().events().patch(calendarId=gcal.settings.google_calendar_id, eventId=${JSON.stringify(eventId)}, body={"summary": "Acme Launch Kickoff (moved to 11:00 — bring slides)"}, sendUpdates="none").execute()`,
    ],
    { stdio: 'inherit' },
  )
}

async function runMockCapture(browser) {
  console.log('==> Mode: --mock (deterministic offline UI capture via ?mock=1)')

  await recordSegment(browser, 'clip-1-chaos', async (page) => {
    await page.goto(`${UI_URL}/?mock=1&dev=1`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    await page.waitForTimeout(700)
    const buttons = ['event', 'post', 'payment', 'card', 'email']
    for (const label of buttons) {
      const btn = page.getByRole('button', { name: new RegExp(`^(\\+\\s*)?${label}$`, 'i') }).first()
      if (await btn.isVisible().catch(() => false)) {
        await glideClick(page, btn)
        await page.waitForTimeout(550)
      }
    }
    await page.waitForTimeout(1800)
  })

  await recordSegment(browser, 'clip-2-human-edit', async (page) => {
    await page.goto(`${UI_URL}/?mock=1&dev=1`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    for (const label of ['event', 'post', 'payment', 'email']) {
      const btn = page.getByRole('button', { name: new RegExp(`^(\\+\\s*)?${label}$`, 'i') }).first()
      if (await btn.isVisible().catch(() => false)) await btn.click()
      await page.waitForTimeout(200)
    }
    await page.waitForTimeout(2200)
  })

  await recordSegment(browser, 'clip-3-rewind', async (page) => {
    await page.goto(`${UI_URL}/?mock=1&dev=1`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    for (const label of ['event', 'post', 'payment', 'card', 'email']) {
      const btn = page.getByRole('button', { name: new RegExp(`^(\\+\\s*)?${label}$`, 'i') }).first()
      if (await btn.isVisible().catch(() => false)) await btn.click()
      await page.waitForTimeout(180)
    }
    await page.waitForTimeout(900)
    const undoBtn = page.getByRole('button', { name: /undo everything/i }).first()
    if (await undoBtn.isVisible().catch(() => false)) {
      await glideClick(page, undoBtn)
    } else {
      await page.keyboard.press('Control+z')
    }
    await page.waitForTimeout(3200)
  })

  await recordSegment(browser, 'clip-4-voice-red', async (page) => {
    await page.goto(`${UI_URL}/?mock=1`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    await page.waitForTimeout(2200)
  })
}

async function runLiveCapture(browser) {
  console.log('==> Mode: --live (real Strg+Z backend + real external apps)')
  const health = await api('GET', '/api/health')
  console.log('    Mounted services:', health.services.join(', '))
  await api('POST', '/api/reset')

  // Clip 1: Trigger Card 4 ("Acme launch") live and watch actions arrive
  await recordSegment(browser, 'clip-1-chaos', async (page) => {
    await page.goto(`${UI_URL}/`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    await page.waitForTimeout(800)

    const card4Btn = page.getByRole('button', { name: /acme launch|team offsite|4/i }).first()
    if (await card4Btn.isVisible().catch(() => false)) {
      await glideClick(page, card4Btn)
    } else {
      await page.keyboard.press('4')
    }

    // Wait up to 90s for at least 4 actions to land and agent run to finish
    const deadline = Date.now() + 90_000
    while (Date.now() < deadline) {
      const { actions } = await api('GET', '/api/actions')
      if (actions.length >= 4) {
        await page.waitForTimeout(3000)
        break
      }
      await page.waitForTimeout(1000)
    }
  })

  // Simulate human editing the real Google Calendar event outside the proxy
  const { actions: afterChaos } = await api('GET', '/api/actions')
  const calRow = afterChaos.find((a) => a.service === 'calendar' && ['done', 'held'].includes(a.status))
  const calEventId = calRow?.result?.event_id || calRow?.result?.id
  if (calEventId) {
    console.log(`==> Simulating human editing real Google Calendar event ${calEventId}...`)
    patchRealCalendarEvent(calEventId)
  }

  // Clip 2: Show live state right after human edit (highlighting the calendar item)
  await recordSegment(browser, 'clip-2-human-edit', async (page) => {
    await page.goto(`${UI_URL}/`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    await page.waitForTimeout(3200)
  })

  // Clip 3: Click "Undo everything" -> rewind newest-first -> halt dead on ConflictDialog!
  await recordSegment(browser, 'clip-3-rewind', async (page) => {
    await page.goto(`${UI_URL}/`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    await page.waitForTimeout(700)

    const undoBtn = page.getByRole('button', { name: /undo everything/i }).first()
    if (await undoBtn.isVisible().catch(() => false)) {
      await glideClick(page, undoBtn)
    } else {
      const slider = page.getByRole('slider').first()
      const box = await slider.boundingBox()
      if (box) {
        await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 18 })
        await page.mouse.down()
        await page.mouse.move(box.x - 600, box.y + box.height / 2, { steps: 35 })
        await page.mouse.up()
      }
    }

    // Wait for ConflictDialog or all undone
    await page.waitForSelector('[role="alertdialog"]', { timeout: 15000 }).catch(() => {})
    await page.waitForTimeout(3500)
  })

  // Clip 4: Click "Keep their change" inside ConflictDialog -> clean verified state
  await recordSegment(browser, 'clip-4-voice-red', async (page) => {
    await page.goto(`${UI_URL}/`, { waitUntil: 'networkidle' })
    await injectCursor(page)
    await page.waitForTimeout(700)
    const keepBtn = page.getByRole('button', { name: /keep their change/i }).first()
    if (await keepBtn.isVisible().catch(() => false)) {
      await glideClick(page, keepBtn)
      await page.waitForTimeout(2200)
    } else {
      await page.waitForTimeout(2200)
    }
  })

  // Clean up all real external accounts (including overwriting the kept test event so calendar is clean!)
  console.log('==> Cleaning up real accounts via scripts/demo_reset.sh...')
  if (calEventId) {
    try {
      execFileSync(
        'uv',
        [
          'run',
          '--directory',
          path.join(REPO_DIR, 'backend'),
          'python',
          '-c',
          `from strgz.services import calendar as gcal
try:
    gcal._service().events().delete(calendarId=gcal.settings.google_calendar_id, eventId=${JSON.stringify(calEventId)}, sendUpdates="none").execute()
except Exception:
    pass`,
        ],
        { stdio: 'ignore' },
      )
    } catch {
      // ignore if already deleted
    }
  }
  execFileSync('bash', [path.join(REPO_DIR, 'scripts', 'demo_reset.sh')], { stdio: 'inherit' })
}

async function resolveUiUrl() {
  for (const candidate of [UI_URL, 'http://localhost:5173', 'http://127.0.0.1:5173', API_URL]) {
    try {
      const r = await fetch(candidate, { signal: AbortSignal.timeout(2000) })
      if (r.ok) return candidate
    } catch {
      // try next
    }
  }
  return UI_URL
}

async function main() {
  UI_URL = await resolveUiUrl()
  const executablePath = findBrowserExecutable()
  console.log('==> UI URL:', UI_URL)
  console.log('==> Launching headless browser:', executablePath || 'playwright default')
  const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  })
  try {
    if (MODE === 'mock') await runMockCapture(browser)
    else await runLiveCapture(browser)
  } finally {
    await browser.close()
  }
  console.log('==> All 4 clips captured into video/public/clips/!')
}

main().catch((err) => {
  console.error(err)
  process.exit(1)
})
