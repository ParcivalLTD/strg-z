# Brief J — Frontend Conceptual Rethink (`cursoraustria.com` Brutalist-Minimalist Instrument)

**Branch:** `feat/ui-cursoraustria`
**Owner:** Grok Build Cloud Agent J (Wave 3 / Post-Wave-2 UI polish — run after PRs F & G merge to `main`, or rebase cleanly on top of them)
**Skill:** follow `.cursor/skills/strgz-hackathon` (`SKILL.md` and `references/frontend.md`).

> **Strict File Boundary (Web-Only — Zero Backend Changes):**
> You own ONLY files inside `web/` (`web/index.html`, `web/package.json` if adding `@fontsource/onest`, `web/src/style.css`, `web/src/App.vue`, `web/src/components/*`).
> Do **NOT** touch `backend/`, `scripts/`, `README.md`, or `docs/`.
> Do **NOT** break or remove any existing API/SSE/timeline contract in `web/src/api.ts` or `web/src/timeline.ts`, nor any Wave-2 features (`WorldGrid.vue` / `?world=1`, `ConnectionBanner.vue`, `?dev=1`, `?stage=1`, `VoiceCallPanel.vue`, `TaskCards.vue`, `ServicePanel.vue`, `Scrubber.vue`, `ConflictDialog.vue`, `Ctrl+Z`).

---

## Conceptual Direction (Inspired by `https://www.cursoraustria.com/`)

Rethink the Strg+Z UI from a standard dark developer table into a **brutalist-minimalist architectural rewind instrument** sharing the exact visual DNA of `cursoraustria.com`:

- **Tone:** Quiet, ultra-high-craft European developer editorial. Terse copy, zero marketing fluff, zero purple gradients, zero drop shadows (`box-shadow: none` everywhere except subtle focus rings).
- **Elevation via Luminance & Hairlines Only:** Depth comes strictly from stepped obsidian fills + razor-sharp 1px inset hairlines (`.v-border`) + subtle tactile film grain (`.v-noise`).
- **Signature Visual Motif:** Crisp **character-matrix ASCII art** (mirroring the iconic `"300"` tile on `cursoraustria.com`), **sweeping horizontal ASCII dividers** (`- . . - + . .`), **two-tone split editorial headlines** (crisp `#ededed` claim + muted `#ededed99` second clause), and **cursor-tracked spotlight card borders**.

---

## Exact Design Tokens (Extract into `web/src/style.css`)

Replace the existing `:root` palette with these exact `cursoraustria.com` tokens (preserve `:root.stage` rem-scaling at `21.6px` so projector readability stays ≥ 20px!):

```css
:root {
  --bg: #0d0d0f;
  --surface: #161618;       /* default bento card */
  --surface-2: #1c1c1f;     /* hover surface & square icon wells */
  --surface-3: #232326;     /* active row / secondary pill fill */
  --surface-3-hover: #2a2a2e;

  --text: #ededed;
  --text-2: rgba(237, 237, 237, 0.60);
  --text-3: rgba(237, 237, 237, 0.40);
  --eyebrow: #bdbdbd;
  --ink: #0d0d0f;

  --line: rgba(237, 237, 237, 0.10);
  --line-strong: rgba(237, 237, 237, 0.20);

  /* Semantic truth signals ONLY — match cursoraustria theme tokens */
  --green: #00d294;
  --amber: #fcbb00;
  --red: #fb2c36;
  --green-soft: rgba(0, 210, 148, 0.14);
  --amber-soft: rgba(252, 187, 0, 0.14);
  --red-soft: rgba(251, 44, 54, 0.14);

  --font-sans: 'Onest', 'Geist Sans', ui-sans-serif, system-ui, sans-serif;
  --font-mono: 'Geist Mono', ui-monospace, monospace;

  --radius-card: 10px;
  --radius-inner: 8px;
  --radius-pill: 9999px;
  --page: 1300px;
}
```

- **Font Loading:** Install `@fontsource/onest` (weights `400`, `500`) in `web/` (or load via Google Fonts fallback in `web/index.html` with local `@fontsource/geist-mono` kept offline-safe — prefer `@fontsource/onest` so the app stays 100% offline-safe at the venue!).
- **Subtle Grain Overlay (`.v-noise`):** Add a lightweight CSS SVG-noise data-URI overlay (`opacity: 0.035; pointer-events: none; position: fixed; inset: 0; z-index: 0;`) over `--bg` — zero network requests.
- **Crisp Inset Border Utility (`.v-border`):** `position: relative` with `::after { content: ''; position: absolute; inset: 0; border: 1px solid var(--line); border-radius: inherit; pointer-events: none; }`.
- **Zero Glows / Zero Drop Shadows:** Remove heavy `box-shadow` blobs from cards, dialogs, and buttons; use crisp `--line-strong` and stepped `--surface` / `--surface-2` / `--surface-3` fills instead.

---

## Goals & Component-by-Component Architecture

### 1. Sticky Minimal Header (`AppHeader.vue`, `height: 52px`)
- Match `cursoraustria.com`'s tight `52px` fixed/sticky top bar (`bg: var(--bg)`, `border-bottom: 1px solid var(--line)`).
- **Left:** Clean geometric monochrome `Strg+Z` emblem + `STRG+Z` mono wordmark (`font-weight: 500`, tight tracking) + subtle `LIVE` / `RECONNECTING` indicator dot.
- **Center (compact nav links, `14px`, `#ededed` hover `60%`):** Quick view switches (`Console`, `World` linking to `?world=1`, `Stage` toggling `?stage=1`) — keep clean and hidden/minimal in `?stage=1` if cluttering.
- **Right:** Solid `#ededed` full-pill (`rounded-full`, `#0d0d0f` ink, hover `#d4d4d4`) **VoiceCallPanel** CTA (**`Talk to Strg+Z`** when idle; crisp `#00d294` dot + `Listening` + pill `Mute` when live).

### 2. Editorial Two-Tone Strip + Sweeping ASCII Divider (`App.vue` + new `AsciiDivider.vue`)
- Above the workspace (compact — must keep the whole app comfortably above the fold at `1280×720`!):
  - **Left:** Eyebrow `REALITY REWIND PROXY · MCP` (`font-mono text-xs uppercase tracking-[0.06em] text-[--eyebrow]`) + single-line two-tone headline:
    **`Agents that take it back.`** `Every real-world action logged, held, and verified on rewind.` (first sentence `#ededed`, second sentence `--text-2`).
  - **Right:** Tabular mono telemetry (`04 IN EFFECT · 01 HELD · 00 CONFLICT`) using crisp `#00d294` / `#fcbb00` / `#fb2c36` dots.
- **`AsciiDivider.vue`:** Thin horizontal character rule (`- . . - + . . - . . - + . .`) with a slow `9s` linear highlight sheen sweep (pure CSS gradient mask / background-clip, `prefers-reduced-motion` safe). Place between the top editorial bar and the bento workspace, and above the bottom scrubber dock.

### 3. Asymmetric Bento Workspace (`App.vue`: `grid-template-columns: minmax(0, 1fr) 380px`, `gap: 12px`)
Mirror `cursoraustria.com`'s exact `1fr / 380px` asymmetric bento proportion (collapses gracefully below `1024px`):

- **Left Column (`1fr`):**
  - **Task Cards Deck (`TaskCards.vue`):** `rounded-[10px]` `#161618` bento card with `.v-border`. Each of the 6 clickable cards sits in a crisp `rounded-[8px]` `#1c1c1f` tile with a **cursor-tracked spotlight border** (`--mx`, `--my` radial gradient `rgba(237,237,237,0.22)` on pointermove — zero heavy JS, pure CSS vars). Active running card shows a crisp `#00d294` border hairline + mono live step tool name (`step: calendar_create_event`).
  - **Action Tape (`App.vue` + `ActionRow.vue`):** `rounded-[10px]` `#161618` bento card with `.v-border`, hairline `1px` row dividers.
    - Each row puts its `ServiceGlyph` inside a `30×30px` `rounded-[8px]` `#1c1c1f` square icon well (just like `cursoraustria.com`'s Schedule/Tickets icon boxes!).
    - **Monospace Scramble-on-Rewind:** When a row enters `undoing` or transitions to `undone` / `compensated`, run a crisp 240ms monospace character-scramble effect on the status pill (`undoing` → `undone ✓`) so the rewind feels tactile and mechanical.
    - Keep `re-read ✓ matches` and honest `red` / `amber` / `green` signals unmistakably clear.
    - **Intentional Empty State:** When `actions.length === 0`, show a centered subtle ASCII `STRG+Z` lockup + two-tone prompt: **`Clean slate.`** *Pick a task card above or speak to Mazed.*

- **Right Column (`380px` Spotlight Bento Card — `ServicePanel.vue` + new `AsciiCounter.vue`):**
  - **Top Hero Tile (`rounded-[10px]` `#161618`, `.v-border`) — The `"300"` ASCII Spotlight Equivalent:**
    - Renders a crisp, large **character-matrix ASCII numeral** of actions currently in effect (`00`, `01`, `02`, `03`, …) styled in the exact multi-density ASCII shading (`@ # + : .`) of `cursoraustria.com`'s `"300"` card!
    - When scrubbing the slider, it live-previews the target count (`06 → 00`) in real time!
    - When Mazed voice is connected and speaking, subtly animates a compact **ASCII equalizer bar** (`▁▃▆█▆▃▁`) beneath the numeral.
    - Footer line inside the tile: two-tone status (**`04 actions live.`** *Scrub back to zero.*) + quick `Reset` pill when `?dev=1`.
  - **Bottom Inspector Tile (`rounded-[10px]` `#161618`, `.v-border`):**
    - Houses the existing `ServicePanel.vue` tabs (`Board` default, plus `Calendar`, `Gmail`, `Slack`, `GitHub`, `Stripe`) restyled in stepped `#161618` / `#1c1c1f` / `#232326` with crisp `#ededed` active tab underline and pill badges (`UNKNOWN TOOL · GROK INFERRED`).

### 4. Floating Bottom "Rewind Tape" Bento Dock (`Scrubber.vue`)
- Restyle as a full-width `rounded-[10px]` `#161618` card (`.v-border`) inside the `max-w-[1300px]` frame at the bottom of the viewport (no blurred black bar).
- **Header line:** Two-tone editorial status:
  - Idle: **`4 actions in effect.`** *Drag left or press Ctrl+Z to rewind.*
  - Previewing: **`Release to undo 3 actions.`** *Newest first, verified by re-read.*
  - Rewinding: **`Rewinding 2 of 4…`** *Re-reading each service.*
- **Track & Handle:** Crisp hairline rail, high-contrast `#00d294` / `#fcbb00` / `#fb2c36` vertical tick marks, solid `#ededed` full-pill handle (`rounded-full`, `#0d0d0f` grip lines) with `↶ N` floating pill badge on drag.
- Preserve ALL existing pointer capture, arrow keys, Home/End, Enter/Space, and Escape handling.

### 5. Conflict Dialog (`ConflictDialog.vue`) & World Grid (`WorldGrid.vue`, if present)
- Restyle `ConflictDialog.vue` in `#161618` with `.v-border` (`#fcbb00` crisp hairline top accent, zero heavy drop shadow), stepped `#0d0d0f` diff wells (`agent left it as` vs `it is now`), solid `#ededed` full-pill **`Keep their change`** CTA, and `#232326` secondary pill **`Overwrite`**.
- If `WorldGrid.vue` (`?world=1`) is present on `main`, apply the same `#0d0d0f` / `#161618` / `#1c1c1f` `.v-border` + Onest/mono tokens and full-pill **`Edit title (as human)`** button so Window 1 and Window 2 look like one unified product!

---

## Constraints & Projector Guardrails
- **Above-the-Fold at `1280×720`:** Header + editorial strip + task cards + action tape + ASCII tile + bottom scrubber MUST fit cleanly on `1280×720` with **zero horizontal scroll** and the timeline scrolling cleanly inside its bento card.
- **`?stage=1` Projector Mode:** Must preserve `rem` scaling (`font-size: 21.6px` base), hide noisy dev/keyboard hint clutter, maintain ≥ 4.5:1 text contrast, and keep the giant ASCII counter + scrubber + row statuses readable from 3 meters away.
- **Zero External Network Dependencies at Runtime:** Bundle `@fontsource/onest` via `pnpm` so fonts load offline. Do not use external CDN images or fonts.
- **Reduced Motion:** Respect `@media (prefers-reduced-motion: reduce)` for ASCII divider sweep and scramble effects.

---

## Verification Gate (Must Pass Before Opening the PR)
1. `cd web && pnpm build` compiles cleanly with **0 TypeScript errors** (`vue-tsc -b && vite build`).
2. `cd backend && uv run pytest -q` remains 100% green (sanity check that no API contract assumptions changed).
3. Verify visually in headless/real browser at both `1280×720` (normal + `?stage=1`) and `1440×900` (plus `?dev=1` and `?world=1` if merged):
   - Zero console errors, zero horizontal overflow.
   - Dragging the scrubber live-updates the ASCII counter (`04 → 00`) and triggers rewind cleanly.
   - `ConflictDialog` and `VoiceCallPanel` buttons stay legible and clickable.
4. PR title starts with `Workstream J:` and includes before/after screenshots (or verified build + viewport notes) in the PR description.
