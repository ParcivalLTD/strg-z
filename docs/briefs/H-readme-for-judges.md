# Brief H — README for Judges, and an Honest "How It Was Built"

**Owner:** Grok Build Cloud Agent H (wave 2, parallel with F and G)
**Skill:** follow `.cursor/skills/strgz-hackathon`, especially `references/delivery.md` (README order,
the Mermaid diagram to start from, and the rules for "How it was built").

## Why This Matters
Judges give the README about 30 seconds before the demo. "Use of Grok Build" is 15% of the score and is
judged from the repo and the submission questions, so the README must show exactly how the parallel Grok
Build agents built this, with evidence a judge can click. Everything written must be true today.

## Files You Own
- `README.md` only (plus `docs/demo-preview.gif` later, which is not yours). F and G change code at the same
  time: describe features as they are in `main` now, and mark the world grid (F) as "second screen" only if
  it is already merged when you finish.

## Goals
1. **Restructure `README.md` in this order** (keep the existing Run, Layout, Adding a service and Tests
   content, tightened, below the judge-facing part):
   1. Title and one-line pitch: "Undo for AI agents acting in real apps."
   2. A links line: `**2-min video:** _fill in_` (the operator adds it at 17:15; keep exactly this one
      placeholder) · hosted demo (only if one exists in the repo) · Architecture.
   3. The problem in two or three sentences.
   4. What it does, as short bullets: slider rewind newest-first, verified undo (re-read after every undo),
      the conflict check, holds and ask-first, undo inferred for unknown tools, Mazed voice and camera.
   5. Architecture: the Mermaid diagram from `references/delivery.md`, corrected against the code (check
      `backend/strgz/server.py`, `engine.py`, `services/`, `voice/`, `infer.py`). It must render on GitHub.
   6. Real vs simulated, stated plainly: which services hit real accounts (Google Calendar and Gmail on demo
      accounts, Slack, GitHub on the sandbox repo, Stripe in **test mode**), which are simulated (the demo
      world, the project board standing in for a third-party tool).
   7. Scoring table: one row per criterion (agent capability 30%, usefulness 25%, use of Grok Build 15%,
      creativity 15%, demo & pitch 15%) with concrete proof for each, linking files or PRs.
2. **Rewrite "How it was built" from the history, not from memory.** Replace every `_fill in_` in that
   section. Use `git log --merges --format='%h %s'` and the merge messages ("Merge PR #N … (Grok Build Cloud
   Agent X)"), plus `docs/briefs/`:
   - A table: workstream → brief → PR number → what the agent built → how it was verified (the brief's gate).
   - How the work was split: contract first (`docs/api.md`), then parallel briefs with their own files, a
     shared project skill (`.cursor/skills/strgz-hackathon`) every agent loaded, PRs merged after tests.
   - What humans did versus agents. Do not claim anything you cannot point to in the history; where you are
     unsure who did something, leave it out.
   - One hard problem and how it was solved, taken from a commit (for example the zero-`XAI_API_KEY` Grok
     CLI fallback, or Mazed needing a public LiveKit URL).
3. **Quickstart that works:** `cp .env.example .env`, `scripts/dev.sh`, the URL modes (`?dev=1`,
   `?stage=1`, `?mock=1`), and the single test command. Check each command exists before writing it.

## Verification Gate (must pass before opening the PR)
1. `grep -c '_fill in_' README.md` prints `1` (only the video link is left).
2. Every relative link in README.md points to a file that exists:
   `grep -oE '\]\(([^)#]+)' README.md | cut -c3- | grep -v '^http' | xargs -I{} test -e {}` exits 0.
3. The Mermaid block is fenced as ```` ```mermaid ```` and every node it names exists in the code.
4. Every PR number in the table appears in `git log --merges`.
5. PR title starts with `Workstream H:`; the description pastes the gate output.
