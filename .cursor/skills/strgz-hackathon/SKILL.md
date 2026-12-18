---
name: strgz-hackathon
description: "Playbook for Strg+Z für die Welt, the undo proxy for AI agents built at the Grok Build Hackathon Vienna (18 Dec 2026, submissions close 18:00). Use it for any work in this repo, such as adding or fixing a service wrapper, changing the undo engine, rewind or conflict check, the Grok agent loop and task cards, unknown-tool inference, the Mazed voice agent, or the Vue timeline UI. Also use it for anything about the demo day itself, such as resetting between judges, rehearsing, the pitch and judge questions, recording the 2-minute video, a hosted demo link, the README, making the repo public and submitting at cursoraustria.com. Use it whenever someone asks what to do next, how much time is left, or whether the project is ready, even if they don't name this skill."
---

# Strg+Z für die Welt: hackathon playbook

One proxy gives any agent undo for real-world actions. The moment that wins is a judge dragging the
slider back and watching invites, posts, commits and payments disappear from real apps on a second
screen. Every decision today serves that moment.

## First, check the clock

Run `date +%H:%M` whenever a new task starts, and work in the mode the clock says. Times are CET, Friday 18
December. The form closes at 18:00, and a late submission scores nothing.

| Now | Mode | Do | Don't |
|---|---|---|---|
| before 15:00 | Build | Priority items top-down, wrappers, agent loop, Mazed voice, tests | Polish, refactor working code, new dependencies nobody has tried |
| 15:00–16:15 | Integrate | Real apps end to end behind the slider, `?stage=1`, second screen, hosted demo build | New architecture; anything not on the priority list |
| 16:15 | Cut decision | Drop whatever on the priority list isn't green yet | Keep "almost working" items |
| 16:30–17:15 | Freeze | Demo-path bug fixes only, reset procedure, rehearse 5× | Any new feature |
| 17:15–17:30 | Capture | Record and finish the video (`scripts/video.sh`), pitch and answers | Code changes unless the demo breaks |
| 17:30–17:45 | Ship | `scripts/preflight.sh`, README, repo public, **submit at 17:45** | Force-pushing untested commits, CSS nits |
| 18:00 / 20:00 | Judge | Table demos, reset between judges / finalist pitch | Live coding |

After 16:30, steer new feature requests towards rehearsal, the video and the submission, and say why: a
smooth demo of what exists scores more than a half-built feature that breaks on stage.

## Go to the right reference

Read only the file for the task in hand. Script paths are relative to this skill's folder.

| Task | Read | Run |
|---|---|---|
| Backend: wrappers, engine, agent loop, inference, Mazed voice | `references/backend.md` | |
| UI: timeline, slider, second screen | `references/frontend.md` | |
| Demo, reset between judges, rehearsal, pitch, judge Q&A | `references/demo-pitch.md` | |
| The 2-minute video | `references/video.md` | `scripts/video.sh` |
| A hosted demo link | `references/hosted-demo.md` | `scripts/pages_demo.sh` |
| README, going public, submitting | `references/delivery.md` | `scripts/preflight.sh`, `scripts/secrets_scan.sh` |

`PLAN.md` at the repo root has the timeline and the cut order. `docs/api.md` is the UI ↔ backend contract,
and `docs/briefs/` has one brief per Grok Build workstream (E: Mazed voice and F: world grid are still open).

## Rules that protect the demo

Each rule exists because breaking it either loses the judges' trust or breaks the demo live.

- **Never mock the core undo.** Accounts, test data and task inputs can be prepared. The undo itself must
  call the real API and be proven by re-reading the object. The pitch claims exactly this, and an engineer
  on the jury will check.
- **Unverified means `failed`, never `undone`.** The engine enforces this in `undo_row`. Don't add a path
  that sets a status without the re-read.
- **Colours are fixed per tool in code, not decided by a model**, so every run behaves the same. Grok only
  proposes undos for tools nobody wrote one for (`infer.py`), and the re-read checks its proposal.
- **The conflict check stays on.** If someone changed the object after the agent, stop and ask; never
  overwrite a person.
- **Hold, don't send. Authorise, don't charge.** Email waits as a draft; Stripe uses manual capture.
- **Real side effects only in the sandboxes:** Stripe test mode, the GitHub sandbox repo (rewind
  force-moves branches), the demo Slack workspace and the two demo Google accounts.
- **Secrets stay out of git, chat and logs** (`.env`, `secrets/`). Run `scripts/secrets_scan.sh` before
  anything becomes public.
- **Two strikes, then step back.** If two fix attempts fail, stop patching and question the assumption
  underneath: the wrong API version, a missing scope, an unsupported transport, a library prerequisite. A
  dependency that eats more than 25 minutes without a clean path goes to its fallback or down the cut list.
  Six hours leave no room for a third blind attempt.
- **Say honestly who built what.** "Use of Grok Build" is 15% of the score, and the README and submission
  answers must match the git history (commit authors and messages show which work came from Grok Build
  agents and which from Grok Build). Credit Grok Build fully for its work, and don't claim the rest.

## Done means a check passed

From the repo root:

```bash
(cd backend && uv run pytest -q && uv run ruff check strgz tests) && (cd web && pnpm build)
```

For anything on the demo path, also run the stack (`scripts/dev.sh`) and click through the flow in a
browser. `scripts/preflight.sh` runs all of this together with the clock, git, `.env`, secrets, README and
video checks, and prints one PASS/WARN/FAIL line each. Run it before saying the project is ready.

## How it is scored

Five criteria, each scored 1–10. Use them to settle trade-offs:

| Criterion | Weight | What earns it here |
|---|---|---|
| Agent capability | 30% | Grok runs multi-step task cards across real apps; infers undo for tools it has never seen; the voice agent rewinds and asks before red actions |
| Usefulness & impact | 25% | "Nobody gives an agent their real inbox, because it can't take anything back. Mine can." |
| Use of Grok Build | 15% | Parallel Grok Build agents per workstream, clean commits, written up honestly in the README |
| Creativity | 15% | Holds make "irreversible" actions reversible; undo for unknown tools; the conflict check |
| Demo & pitch | 15% | The judge does the damage and drags the slider; real apps change on the second screen |

Challenge on top: **Mazed** (see and talk). Only one challenge per team, as the organisers' site reads.

## Priority (cut from the bottom)

1. Never cut: the slider with real Calendar, Slack and Stripe, verified undo, the conflict check
2. Grok agent loop running the task cards, including the multi-step card 4
3. Mazed voice: voice rewind and asking aloud before red actions (the challenge entry)
4. Unknown-tool undo inference (card 6, the project board)
5. GitHub, then the Gmail or Mailpit hold
6. Cut first: the Grok Bot connector and the world grid (brief F)

## Other skills worth calling

The tool you run in decides which ones you have; use them when they fit:

- **Grok Build:** `review` or `code-review` before merging an agent's branch, `design` for UI polish,
  `execute-plan` to run a brief from `docs/briefs/`.
- **Cursor:** `review-security` before the repo goes public, `split-to-prs` if a branch got too big.
- **Grok Build:** `code-review` and `security-review` for the same jobs, `humanizer` for README and pitch
  wording, and the built-in browser for checking the UI.
