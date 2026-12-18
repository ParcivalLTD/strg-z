# Design guidelines: simple, plain, obvious

These replace every earlier style rule for `web/` (the dark "Grok/Cursor" look, the bento restyle and the
tape). If something below conflicts with older code, the code is what changes.

**The test for every screen:** someone who has never heard of MCP looks at it for five seconds and can say
what the AI did and how to take it back. If they need the pitch to understand the screen, the screen is
wrong.

## Principles

1. **Show what happened, in sentences.** Each agent action is one plain sentence about the real app:
   "Added Coffee with Anna to your calendar". Recognising a sentence is easier than decoding a timeline,
   clip or tool name. This is the version-history pattern people already know from Google Docs.
2. **Undo is the one verb.** The product's promise is NN/g's "clearly marked emergency exit" for an AI
   agent, so the exit is always visible and always called *Undo*: "Undo", "Undo back to here", "Undo
   everything". Never "rewind", "revert", "roll back" or "compensate" on screen.
3. **Undo, don't warn.** Never add an "Are you sure?" before an action that the app can undo; undo is the
   safety net (Raskin, *Never use a warning when you mean undo*). Ask first only where undo is impossible:
   a payment the backend marks as needing approval.
4. **Say the consequence, not the mechanism.** Microsoft's human-AI guidelines ask products to make clear
   what the system did and to make correction efficient. So a row says "Sends in 1:58" (the effect), not
   "held"; "Can only be corrected" (what undo can do), not "red".
5. **One screen, one primary action.** The only filled button on the page is "Undo everything". Everything
   else is a quiet button or a row action.
6. **Calm by default, loud only for the person.** Nothing moves, blinks or turns red unless it needs the
   person: a conflict, a payment waiting for approval, an undo that failed.

## Tokens

Black on white, the owner's call. Dark text on a light background reads best on screens and in lit rooms
(the positive-polarity advantage). If white glares on the projector, lower its brightness. Put the tokens
in `web/src/style.css` and use only tokens in components.

| Token | Value | Use | Contrast |
|---|---|---|---|
| `--bg` | `#FFFFFF` | Page | |
| `--surface` | `#FFFFFF` | Rows, dialogs, the task dock | |
| `--surface-2` | `#F4F4F3` | Hover, details panel, chips | |
| `--line` | `#ECECEA` | Dividers | decorative |
| `--line-strong` | `#D4D4D0` | The spine, quiet button borders (the label identifies the button) | |
| `--text` | `#111111` | Body text, node rings, the undo preview on the spine | 18.9:1 |
| `--text-2` | `#6B6B70` | Times, secondary text | 5.3:1 |
| `--green` / `--green-bg` | `#1F7A4D` / `#E7F4EC` | "Fully undoable", "Undone" | 5.3:1 |
| `--amber` / `--amber-bg` | `#8A5A00` / `#FDF1DC` | "Undo leaves a trace", "Sends in" | 5.9:1 |
| `--red` / `--red-bg` | `#B42318` / `#FDECEA` | "Can only be corrected", conflicts, failures | 6.6:1 |
| `--focus` | `#2563EB` | 2px focus ring, 2px offset | 5.0:1 |
| `--primary` / `--on-primary` | `#111111` / `#FFFFFF` | The one filled button, the logo, the toast | 18.9:1 |

Ratios are against `--surface` (computed with the WCAG formula). The coloured texts stay above 4.5:1 on their own `-bg` tint too (green 4.7, amber 5.3, red 5.75). An icon-only button needs a visible label or a 3:1 outline; `--line-strong` is too light for that.

- **Type:** one family, Geist Sans (already bundled). Weights 400 and 500 only. Numbers use
  `font-variant-numeric: tabular-nums` so countdowns don't jitter. No monospace in the main view: it reads
  as a developer tool. Mono is allowed only for a tool name inside the details panel.
- **Size scale (rem at a 16px root):** 0.8125 meta, 0.9375 body, 1.0625 row sentence, 1.375 heading,
  2.5 the count. Sentence case everywhere: no uppercase labels and no letter-spacing.
- **Spacing:** a 4px grid: 4, 8, 12, 16, 24, 32, 48. Rows are at least 56px tall.
- **Shape:** every button and chip is a pill (fully rounded); icon buttons and app nodes are circles; 14px
  for inner boxes, 20px for dialogs. 1px borders. No shadows, except the dialog, the toast and the
  floating task dock.
- **Less text, more shape:** let shapes carry the meaning and use words only where a shape can't. The
  count is a big number; each change is a node on a vertical spine; a plain "done" row shows only its
  undo-class dot (the word appears on hover/focus and is always in the accessibility tree); a hold is also
  a ring draining around its node.
- **Motion:** 150–200ms, ease-out, only to show change: a row striking through, a new row sliding in. Undo
  goes row by row, so the audience watches each change happen. Everything respects
  `prefers-reduced-motion`.
- **Icons:** one simple monochrome glyph per app (calendar, chat, mail, payments, board, code) from
  `ServiceGlyph`. No emoji and no icon font: nothing may load from the network (venue Wi-Fi).

## Components

### Summary header
A big number (the changes still in effect) with "changes in effect" beside it, and "Grok made 5 changes
since 14:50" below (plus "· 1 needs you" when a row waits on the person); "Undo everything" (primary, with
the undo glyph) on the right. While undoing, the number counts down live, reads "Undoing…", and "2 of 5"
shows below. With everything undone: a grey 0, "Everything undone", and the button hidden. A connection problem shows here in words ("Reconnecting…"), never only as a
dot.

### History row
One row per action, **newest at the top** like version history. Layout: app glyph · sentence · time ·
status word · row action.

| State (backend `status`) | Status shown | Row action | Look |
|---|---|---|---|
| `done` | none, or the undo class on hover/focus | Undo back to here | normal |
| `held` | "Sends in 1:58" (amber chip) | Undo back to here | normal |
| `pending` | "Needs your OK" (amber chip) | Allow · Block | amber left edge |
| `undoing` | "Undoing…" | none | dimmed, spinner |
| `undone` | "Undone" (green), "· checked" when `verify.ok` | none | struck through, `--text-2` |
| `compensated` | "Corrected" (red) and the note on a second line | none | struck through |
| `blocked` | "Blocked" | none | struck through |
| `conflict` | "Changed by someone else" (red) | Resolve | red left edge |
| `failed` | "Couldn't undo" (red) | Try again | red left edge |

Status is always a word, never colour alone (WCAG 1.4.1). Undone rows stay in the list; they are the proof.
Clicking a row opens its details inline below it: what the agent called, how undo works for it, and the
check result. Raw IDs and tool names appear only there.

### Undo back to here
Hovering or focusing a row shows its undo button: the undo glyph, plus the count when it is more than one
(accessible name "Undo back to here: 3 changes"). Pointing at that button turns the spine black from the
top down to that row and strikes through every change it would undo, so the result shows before the click. This replaces the slider as the main way to rewind: it
names the result before the click. For showing it off there is also a drag handle: a black knob at
the top of the spine ("Now"). Pull it down the spine and the line fills black behind it, the rows it passes
strike through, and a black pill at the right edge says "Undo 3 changes"; release to undo, or drag back up
to cancel. It is a `role="slider"`: arrow keys move it row by row, Enter undoes, Escape cancels. The row
action still works on its own, with the keyboard.

### Hold countdown
"Sends in 1:58" counts down in the chip; a thin bar under the row drains. At zero the chip becomes
"Sent" and the row's undo class updates. Announce the hold once to screen readers, not every second.

### Conflict dialog
Title as a question about people, not systems: "Anna changed this after Grok. Keep her change?" Show
"Grok left it as" and "It is now" side by side. Buttons: "Keep their change" (default, focused) and
"Overwrite". Esc closes it and leaves the row in the "Changed by someone else" state.

### Toast
After an undo: "3 changes undone" or "Couldn't undo 1 change: see the list". A black pill at the top centre
(the task dock owns the bottom), `role="status"`,
gone after 5s, never covering the focused element (WCAG 2.4.11).

### Task buttons and Talk
A floating pill dock at the bottom holds six quiet buttons, each a short phrase with its `1`–`6` key in a
small circle (it fills black on hover, and a spinner replaces it while that task runs). Agent status ("Grok
is working…", or why it stopped) shows as a small pill above the dock. "Talk" is a quiet pill with a mic
glyph in the header; while live it fills black and reads "Listening · Hang up".

### Empty and error states
- Empty: "Nothing to undo yet" and "Run a task, and every change Grok makes shows up here."
- Backend unreachable: "Can't reach the Strg+Z server. Retrying…" in the header; the list stays visible.
- Agent failed: "Grok stopped: <reason>. Nothing else changed."

## Copy

- **Rows start with a past-tense verb and name the real thing:** "Added Coffee with Anna to your
  calendar", "Posted in #team: Stand-up: shipped the undo proxy", "Charged €49.00 to Lukas Becker",
  "Emailed investors: Q4 update". Build them in one `describe(action)` helper from `service`, `tool` and
  `title`; strip channel IDs and other raw identifiers.
- **Undo classes in words:** green "Fully undoable", amber "Undo leaves a trace", red "Can only be
  corrected". The legend uses the same words.
- **Buttons are verbs that say the outcome:** "Undo everything", "Undo back to here", "Keep their change",
  "Allow charge". Never "OK", "Submit" or "Confirm".
- **Errors say what happened and what to do,** with no "Error:" prefix and no exception strings.
- Avoid "successfully", "please", "simply" and "just"; avoid jargon on screen: MCP, proxy, journal,
  compensate, hold, SSE, tool call.

## Accessibility (WCAG 2.2 AA)

- Contrast 4.5:1 for text, 3:1 for large text, focus rings and the shapes that carry meaning. Use the token
  table; don't invent colours.
- Targets at least 24×24px (2.5.8); main buttons 40px tall.
- Keyboard: Tab reaches every row and action in reading order; Enter opens details; `Ctrl/Cmd+Z` undoes
  the newest change; `1`–`6` run tasks when focus isn't in a text field. Visible focus everywhere (2.4.7).
- New actions are announced politely (`aria-live="polite"` on the list summary); conflicts and failures
  assertively. Countdown text is not live.
- The dialog is `role="alertdialog"`, traps focus, and returns focus to the row it came from.
- Reflows to one column at 320px and works at 200% zoom.
- Everything still reads in greyscale, because every state has a word.

## Projector and stage

- `?stage=1` scales the root to about 1.35×, hides times and details, and keeps the summary header, list
  and Undo everything. Minimum projected text is 18px.
- Test on the real projector at 19:30. If the room is dark and the light theme glares, lower the
  projector's brightness before reaching for a dark theme.
- Second screen: the real apps (Calendar, Mailpit at `:8025`, Slack, the GitHub sandbox, the Stripe test
  dashboard), or `?world=1` for the demo world; it follows these tokens too.

## Before calling a UI change done

- Ask: can a stranger say what happened and how to undo it in five seconds?
- No hex values or font sizes outside `style.css`; no uppercase labels; no mono in the main view.
- Every state in the row table renders, with its word. Check `?mock=1` and the live backend.
- Keyboard-only run: run a task, undo back to a row, resolve a conflict.
- Run the build and the no-network grep from `frontend.md`.

## Sources

- NN/g, [User control and freedom](https://www.nngroup.com/articles/user-control-and-freedom/) (heuristic 3)
- Aza Raskin, [Never use a warning when you mean undo](https://alistapart.com/article/neveruseawarning) (A List Apart)
- Microsoft Research, [Guidelines for human-AI interaction](https://www.microsoft.com/en-us/research/blog/guidelines-for-human-ai-interaction-design/) (G1, G9)
- Google, [Version history in Docs](https://support.google.com/docs/answer/190843)
- Gmail undo send as a delay, not a recall: [dev.to](https://dev.to/mohamedelgohary/undo-send-is-a-delay-not-an-undo-2og2)
- W3C, [What's new in WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/) and [Target size (minimum)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- Positive polarity and projectors: [cogsci.nl](https://cogsci.nl/blog/is-bright-text-on-a-dark-background-a-good-idea), [Practical Typography](https://practicaltypography.com/presentations.html)
- Material, [Snackbars](https://material.io/components/snackbars) (toast timing and actions)
