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

## README: "How it was built" (15% of the score)

Write it from the git history, not from memory:

```bash
git log --format='%h %an | %s' | cat
ls docs/briefs/
```

The table must say truthfully which tool built which part:

- Grok Build: the plan, the contract, the core engine with tests, the timeline UI, the scripts.
- Grok Build: the wrappers, the agent loop and task cards, unknown-tool inference, and whatever else
  landed with the "Grok Build Agent"/"Cursor Agent" commits.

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
plain-language pass (`humanizer` in Grok Build) if it reads like marketing.
