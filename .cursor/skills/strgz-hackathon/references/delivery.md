# Delivery: README, going public, submitting

The form at https://cursoraustria.com/submit closes at **18:00**. Aim for **17:45**: the form needs a GitHub
sign-in, a public repo and about ten answers, and the Wi-Fi is shared by 300 people.

## The submission form (as published)

1. Sign in with GitHub ("Continue with GitHub": public profile and email only).
2. Pick the team's **public** repo.
3. About seven questions about the project.
4. Three or four questions about **how it was built with Grok Build**.

One submission per team. Provide a pitch video (up to 2 minutes) or a live working demo; do both. Draft the
answers in a scratch file before 17:30, then paste them in. Typing them under time pressure is how
submissions go wrong.

## Order of operations (17:30–17:45)

```bash
.cursor/skills/strgz-hackathon/scripts/preflight.sh   # everything green except "repo is private"?
.cursor/skills/strgz-hackathon/scripts/secrets_scan.sh
```

1. **Secrets scan clean.** It checks tracked files and the whole git history, because going public exposes
   history too. If it finds a secret in history, **rotate that key**: rewriting history at 17:40 is riskier
   than a new key.
2. **README "How it was built" filled in** (see below). No `_fill in_` placeholders left.
3. **Commit and push** `main`.
4. **Make the repo public.** This is irreversible in practice: forks and caches keep copies. Do it only
   with the user's explicit yes:
   ```bash
   gh repo edit --visibility public --accept-visibility-change-consequences
   ```
5. Optional: publish the hosted mock demo (`hosted-demo.md`), and add its link and the video link to the
   README.
6. **Submit**, then reload the page to confirm it was received.

## README for judges

A judge gives the README about 30 seconds, so put the outcome first and the proof one click away. Order:

1. Title and the one-line pitch: "Undo for AI agents acting in real apps."
2. Links: **2-min video** · **hosted demo** (labelled as simulated) · Architecture.
3. A preview GIF of the slider rewinding (`scripts/video.sh gif <final.mp4> 00:00:48 8`, saved in `docs/`).
4. The problem in two or three sentences.
5. What it does: the rewind, verified undo, the conflict check, holds, undo for unknown tools, Mazed voice.
6. Architecture as a Mermaid diagram (GitHub renders it). Start from this one, and keep it true to the code:

   ````markdown
   ```mermaid
   flowchart LR
       A[Agents: Grok loop · Grok Bot · Mazed voice] -->|MCP| P[Strg+Z proxy /mcp]
       P --> E[Undo engine: plan · hold · ask first]
       E --> J[(Journal SQLite)]
       E --> S[Wrappers: Calendar · Gmail · Slack · GitHub · Stripe]
       E -. unknown tool .-> I[Grok infers read + reverse, re-read proves it]
       J -->|SSE| U[Timeline + slider UI]
       U -->|rewind| E
   ```
   ````

7. Scoring mapping: one row per criterion (capability, usefulness, Grok Build, creativity, demo) with
   concrete proof, the same as in SKILL.md.
8. Quickstart and the test command.
9. How it was built (below), then what's next: two concrete items, one technical and one about users.

## README: "How it was built" (15% of the score)

Write it from the git history, not from memory:

```bash
git log --format='%h %an | %s' | cat
ls docs/briefs/
```

The table should reflect the real workstreams from the git history:

- Core engine, API contract, History UI, and scripts (Cursor / Grok Build main session).
- Parallel Grok Build & Cursor Cloud Agents (`docs/briefs/A–K`): Calendar/Gmail/Mailpit, Slack/GitHub, Stripe, Grok agent loop + task cards + unknown-tool inference, Mazed voice, Judge UI task cards + World Grid, demo hardening, and trusted agent loop.

For the Grok Build part, give the judges what they score:

- **How the work was split:** the parallel workstreams A–F and the brief each agent got (`docs/briefs/`).
- **How they ran:** which ran in parallel, cloud agents versus local, the branches and PRs merged.
- **What you changed by hand** after the agents, and what you learned (where an agent needed steering).
- **A screenshot of the Grok Build agents window** with several agents running. Put it in `docs/` and
  link it from the README.

Honesty matters twice here. The judges may read the git log, and the project's whole pitch is an agent that
tells you what it couldn't do. Over-claiming would undercut both.

## Drafting the answers

Keep each answer two to four sentences, concrete and verifiable. Lead with the result, then the how. Reuse
the pitch line and the rubric wording (agent capability, usefulness, creativity) where it fits naturally.
For the Grok Build questions, name the workstreams and what each produced. Run the text through a
plain-language pass if it reads like marketing.
