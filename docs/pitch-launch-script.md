# Strg+Z für die Welt — Launch Pitch & Video Script (Cursor × Apple Craft)

> **Storyline:** Option A — *"Friday 17:00: Wrong Client Launch (Acme vs. Apex)"*
> **Format:** 1:50 live demo / launch film (~265 spoken words — strictly under the 2:00 cap).
> **Craft Notes (Apple × Cursor):**
> - **Zero hype adjectives.** Never say *"revolutionary AI-powered paradigm shift."* State plain, undeniable truths.
> - **Earn silence.** Pause 1.0–1.5 full seconds right after the 6 apps light up, and right after dragging the slider back. Let the visuals carry the gasp.
> - **Honesty is the flex.** Showing where the agent *stops and asks* (conflict) and where it *refuses to fake green* (honest red) makes technical judges trust every claim.
> - **One clear architectural primitive:** *"It's a single MCP proxy. Any agent gets undo."*

---

## The Killer Demo Prompt (Multi-Step Launch Story)

Use this single natural-language instruction via **Mazed Voice** or **Task Card #4** (or paste into `POST /api/agent/run` with `{"text": "..."}`):

> **"Prep Monday's launch for Acme GmbH: put 'Acme Launch Kickoff' on my calendar for Monday at 9:00 and invite anna@example.com, announce in #team that Acme goes live Monday, authorize a €250 deposit from Muster GmbH on Stripe, push the launch note to GitHub, add 'Acme Launch' on the project board and move it to Done, and email anna@example.com that the contract is live."**

*(Tip: Keep the amount modest like €250 / €150 in Stripe test mode, and use your real configured sandbox accounts: Google Calendar, Slack `#team`, Stripe test mode, GitHub sandbox repo, Unknown Project Board, and Gmail/Mailpit hold!)*

---

## Launch Film / Finalist Stage Script (1:52 Total)

### 0:00 – 0:15 | The Universal Tension (~32 words)
- **Visual:** Full-screen `Strg+Z` (`?stage=1`) on a clean obsidian screen—ASCII counter reading **`00`**. Calm, unhurried.
- **Say:**
  > "For forty years, every piece of software you've touched has had one safety net you don't even think about: **Ctrl+Z**.
  > Today, we're handing AI agents our Slack, our Stripe, our calendars, our repos—and there is no Ctrl+Z.
  > **Until now.**"

### 0:15 – 0:42 | The Friday 17:00 Disaster — Live (~52 words)
- **Visual:** Split-screen or Window 1 (`Strg+Z`) + Window 2 (real apps / `?world=1`). Click the launch card—or speak directly into **Talk to Strg+Z (Mazed)**. Watch real rows stream in live as the giant ASCII counter ticks **`00 → 01 → 02 → 03 → 04 → 05 → 06`**.
- **Say:**
  > "It's Friday at five. We tell our Grok agent: *prep Monday's launch for Acme.*
  > Watch real accounts light up: a calendar invite goes out, Slack announces the launch, Stripe authorizes the deposit, GitHub gets a commit, our internal project board moves the card to Done, and an email queues to send."
- **[PAUSE 1.2 SECONDS — let the full board of real actions sink in.]**
- **Say (deadpan):**
  > "One problem. **Wrong client.** Acme cancelled yesterday—we meant *Apex*."

### 0:42 – 0:54 | The Human Twist (~22 words)
- **Visual:** On the second screen (real Google Calendar or `?world=1`), YOU or the **JUDGE** manually edits the Calendar event title (*"Moved to 11:00 — bring slides"*).
- **Say:**
  > "And to make it realistic—before we catch it, a teammate already edited that calendar invite by hand. A blind undo would destroy their work."

### 0:54 – 1:25 | The Magic Moment — Rewinding Reality (~65 words)
- **Visual:** Grab the bottom tactile slider and drag it smoothly all the way left to `0` *(OR tell Mazed: **"Undo everything since I sat down."**)*. Camera/eye stays locked on BOTH the ASCII counter ticking **`06 → 05 → 04 → 03 → 02 → 01`** AND real apps visibly emptying in reverse!
- **Say:**
  > "Watch what happens when we drag time backward."
  - *(Hold email deletes from Drafts)* — *"The email? Strg+Z held it in Drafts for two minutes. Deleted before it ever left."*
  - *(Unknown Project Board card snaps back & disappears)* — *"This custom board? **Nobody wrote an undo for it.** Grok inferred the reverse tool on the fly, executed it, and re-read the board to prove zero diff."*
  - *(GitHub, Stripe, Slack clear one by one — `re-read ✓ matches`)* — *"Commit reverted. Stripe authorization canceled. Slack post gone. Every single undo is re-read and verified."*
  - *(Rewind HALTS cleanly — Conflict Dialog opens + Mazed speaks aloud!)* — *"And on the calendar invite—**it stops.** Someone changed this after the agent. Keep their edit, or overwrite?"*
- **Action:** Click **`Keep their change`** (or say **"Keep it"** to Mazed).

### 1:25 – 1:37 | Honest Red — Why Technical Judges Trust It (~28 words)
- **Visual:** Briefly show (or release) one sent email turning **red** (`compensated` + correction sent) — or point to the colour classes.
- **Say:**
  > "And if an action truly can't be taken back—like an email sent past its hold—Strg+Z never fakes green. It marks it **honest red**, asks aloud before firing, or sends a clean correction."

### 1:37 – 1:52 | The Architectural Primitive & Close (~42 words)
- **Visual:** Clean hero view back at **`00`** (or 1-second flash of the clean MCP proxy architecture diagram).
- **Say:**
  > "Built today in Vienna with parallel **Grok Build / Cursor** agents and **Mazed Percept-1** voice.
  > It's a single MCP proxy—drop it in front of *any* agent, and every tool it touches gets undo.
  > **Agents aren't scary when mistakes are free. Strg+Z für die Welt.**"

---

## Mazed Challenge Round Variation (Voice-First Opening)

When presenting specifically to the **Mazed** judges, start hands-off from second zero:
1. Click **Talk to Strg+Z (Mazed)** once before the timer starts.
2. Open: *"Watch—no mouse, no keyboard."*
3. Speak aloud to Mazed: **"Prep the Acme launch across Calendar, Slack, Stripe, and email."**
4. After the actions land and the judge edits the invite, speak aloud: **"Wrong client—undo everything since I sat down."**
5. Let Mazed proactively speak the conflict / red-action confirmation aloud to the room—then answer **"Keep their change"** by voice. That live back-and-forth with Percept-1 directly wins the Mazed rubric.

---

## Booth / Table Judging Playbook (3 Minutes Interactive)

1. **0:00–0:15:** Deliver the 2-sentence Ctrl+Z hook.
2. **0:15–0:30:** Hand the mouse (or mic!) to the judge: *"Go ahead—trigger the Acme launch."*
3. **0:30–1:00:** Point to the second screen as real apps populate; invite the judge to edit the Calendar event title themselves.
4. **1:00–1:45:** *"Now drag the slider back to before you sat down."* Let them feel the scrubber preview, watch real apps clear, and hit their own conflict dialog.
5. **1:45–2:30:** Show the Unknown Board row (*"Nobody wrote an undo for this—Grok inferred it and verified the re-read"*).
6. **After they leave:** Run `scripts/demo_reset.sh` immediately so the next judge walks up to **`00`**.

---

## Judge Q&A Defense Card (≤ 15 Seconds Each)

- **"Isn't this just Rubrik Agent Rewind?"**
  > "Rubrik snapshots enterprise data it already backs up. Strg+Z undoes live API side effects across *other people's* SaaS apps—and infers verified undos for tools nobody wrote an undo for—via one MCP proxy."
- **"What if the LLM hallucinates the wrong undo for an unknown tool?"**
  > "We never trust the model's word. Before calling an unknown tool, we snapshot via a read-only call; after running the inferred reverse call, we re-read the service. Only a zero diff turns green—anything else stays honest red."
- **"How do you undo truly irreversible actions like sending an email or charging a card?"**
  > "Two deterministic rules baked into the proxy—never left to an LLM: **hold, don't send** (emails sit in Drafts with a live countdown), and **authorize, don't charge** (Stripe `capture_method=manual`). Past the hold, it asks a human first or marks honest red."
- **"How much of this is real vs. mocked?"**
  > "The proxy, Google Calendar, Slack, GitHub, Stripe test mode, Gmail/Mailpit hold, and Mazed LiveKit voice are all real live integrations right now. The third-party project board is intentionally an in-memory app with zero hand-written undo so we can prove live unknown-tool inference cleanly."
- **"How did you use Grok Build / Cursor?"**
  > "Every wrapper, the Grok agent loop, unknown-tool inference, Mazed voice, World Grid, demo hardening, and the UI iterations were built by parallel Grok Build / Cursor Cloud Agents on isolated PRs (#1 through #14), orchestrated from written contract briefs and a shared `.cursor/skills/strgz-hackathon` playbook."
