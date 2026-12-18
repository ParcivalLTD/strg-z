# Strg+Z für die Welt — Fully Automatic Silent Launch Film Brief

You are the **Creative Director, Sound Designer, and Remotion Video Engineer** for the
**Strg+Z für die Welt** hackathon launch film (**Grok Build Hackathon Vienna — 18 Dec 2026**).

## 1. Core Creative Law — ZERO Voiceover, 100% Self-Explanatory, 100% Automatic

- **NO VOICEOVER.** Do not ask the user to record a voiceover and do not use TTS/ElevenLabs.
- **100% Self-Explanatory Silent Cinema (Apple × Linear × `cursoraustria.com`):**
  Every scene communicates instantaneously through crisp two-tone kinetic title cards (`Onest` `#ededed` + `#ededed99`, 3–8 words max), real automated 1080p UI captures, beat-synced callout pills, dark-minimal ambient pulse (`bed-obsidian.wav`), and mechanical SFX (`sfx-click`, `sfx-sub-hit`, `sfx-rewind-tick`, `sfx-conflict-stop`, `sfx-verify-chime`).
- **100% Automated Capture:** Never ask the user to manually screen-record. Run `pnpm capture:live` (or `pnpm capture:mock` for fast 15s offline iteration) via `scripts/auto_capture.mjs` (Playwright driving Remotion's cached Chrome Headless Shell).
- **Target Runtime:** Crisp **`72 seconds`** (`1920×1080 @ 30fps`, strictly `≤ 118s`, `< 50 MB`, H.264 `yuv420p`, `-movflags +faststart`).

## 2. Visual System (Exact `cursoraustria.com` Obsidian Tokens)

- Canvas `#0d0d0f`, cards `#161618`, wells `#1c1c1f`, hairlines `1px solid rgba(237, 237, 237, 0.14)`
- Primary ink `#ededed`, secondary two-tone `rgba(237, 237, 237, 0.60)`, mono eyebrows `#bdbdbd`
- Semantic signals ONLY: `#00d294` (green verified), `#fcbb00` (amber conflict), `#fb2c36` (honest red)
- Offline fonts in `public/fonts/`: `Onest` (`400`, `500`) + `Geist Mono` (`400`, `500`)
- Subtle 3% monochrome film grain overlay; zero purple gradients, zero cartoon bounces.

## 3. Pre-Staged Assets in `public/`

- `public/keyframes/`: `01-hero-keycaps.png` (3D `Strg` + `Z` hardware keycaps), `02-rewind-dial.png` (machined rewind fader), `03-endcard-backdrop.png` (dark studio cyclorama).
- `public/audio/`: `bed-obsidian.wav`, `sfx-click.wav`, `sfx-sub-hit.wav`, `sfx-rewind-tick.wav`, `sfx-conflict-stop.wav`, `sfx-verify-chime.wav`.
- `public/brand/`: `favicon.svg`, `grok-build-agents.png`.
- `public/clips/`: populated automatically by `pnpm capture:live` (or `pnpm capture:mock`).

## 4. Fully Automatic 3-Step Pipeline (Zero Human Input Needed)

1. **Auto-Capture Real UI Clips:**
   ```bash
   pnpm capture:live      # real apps (:8000 + :5173), auto-resets via ../scripts/demo_reset.sh
   # or: pnpm capture:mock  (fast 15s offline test using ?mock=1)
   ```
   Probe generated `public/clips/*.mp4` with `ffprobe` and tune `playbackRate` or `storyboard.json` durations if needed so every action lands cleanly inside its scene window.

2. **Polish & Refine Remotion Composition (`src/StrgzLaunchFilm.tsx`):**
   - Inspect key frames via `npx remotion still src/index.ts StrgzLaunchFilm out/check.png --frame=<N>`.
   - Ensure crisp `<OffthreadVideo>` bezels, smooth zoom-ins on the real actions & `ConflictDialog`, animated MCP Proxy architecture diagram on Scene 8, and clean dead-silence music drop on **`Wrong client.`** (`23.8s–25.0s`).

3. **Render & Verify Submission Gate (One Command):**
   ```bash
   pnpm render
   bash ../.cursor/skills/strgz-hackathon/scripts/video.sh out/strgz-launch-1080p.mp4
   ```
   *(Or run `pnpm film` to run capture → render → polish in one shot!)*
   Verify with `ffprobe`: `h264`, `yuv420p`, duration `≤ 118s`, `< 50 MB`, crisp audio mix.
