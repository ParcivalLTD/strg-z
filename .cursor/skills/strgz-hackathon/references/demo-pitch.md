# Demo, reset, rehearsal, pitch

The judge does the damage and the judge drags the slider. You only talk. Open with the agent acting, not
with an explanation: judges decide in the first 90 seconds.

## Screens

- **Laptop:** the UI at `http://localhost:5173/` (add `?stage=1` on a projector).
- **Second screen:** real apps in a grid: Calendar of the agent account, the recipient inbox (or Mailpit at
  `:8025`), Slack `#team`, the GitHub sandbox repo, the Stripe test dashboard (Payments).
- Log in to everything before 18:00, close every other window, and silence notifications.

## Reset between judges

Rewind first, so the real apps empty out, and only then clear the timeline. A bare `scripts/reset.sh`
clears only the journal, which would leave old invites and posts in the real apps.

```bash
curl -s -XPOST localhost:8000/api/rewind -H 'content-type: application/json' -d '{"to_id":0}' >/dev/null
# resolve any conflict dialog in the UI ("Overwrite"), and check that the second screen is empty
scripts/reset.sh
```

Check the second screen by eye every time. A leftover event from the last judge ruins the "watch it
disappear" moment.

## Table demo (2 minutes)

| Time | You do | You say |
|---|---|---|
| 0:00 | | "Nobody gives an agent their real inbox, because it can't take anything back. Mine can." |
| 0:10 | Hand over the task cards (`docs/task-cards.md`); the judge picks a few, always include card 4 | "Pick what you want my agent to do." |
| 0:20 | Run them (UI agent panel, or `uv run python -m strgz.agent --card N`) | Point at the second screen as the apps fill |
| 0:50 | Ask the judge to rename the calendar event by hand | "Now you change something, like a person would." |
| 1:00 | Hand over the slider | "Drag it back to before you sat down." |
| 1:05 | Rows reverse newest first and each re-read ticks | "Every undo is proven by reading the app again." |
| 1:15 | The edited event stops: "Keep their change or overwrite?" | "It won't overwrite a person." |
| 1:30 | Point at the email | Green if still held; if it was sent: "Red, it tells you what it couldn't undo, and sends a correction." |
| 1:45 | | "It's a proxy, so any agent gets this. Built with parallel Grok Build agents." |

If a judge asks for something no card covers, run it as free text. If it hits a tool with no undo, the
honest red is itself the answer.

## Mazed challenge round

Lead with voice: say "Undo everything since I sat down" and let it narrate. Then trigger a red action and
let it ask aloud. Say "It sees and it talks, and it asks before anything it can't take back." If voice
fails, use the slider, and say so in one sentence. Don't debug in front of the judge.

## Finalist pitch (about 3 minutes, 20:00)

1. Problem in one sentence; the audience shouts tasks; the agent runs them on the big screen.
2. The unknown tool (card 6): "Nobody wrote an undo for this tool." Grok proposes one, and the re-read
   proves it.
3. "Now let's pretend none of this happened." Drag slowly, so the room watches each item disappear.
4. Finale: ask the volunteer for something the agent must not do without asking. The agent asks aloud, and
   you say no.
5. Close: "Undo is what lets you give an agent your real accounts."

## When something breaks live: the five-second protocol

Before every demo, open the finished video in a full-screen browser tab, paused at 0:00 and sitting right
behind the app. If something fails:

1. Stay calm and say one light line ("Venue Wi-Fi keeping us honest.").
2. Allow exactly **one** retry: a refresh, or re-running the card. Never open DevTools, never read logs, never
   type in a terminal in front of a judge.
3. If that retry fails too, switch to the video tab and **narrate over it live**, as if it were the plan.
4. If the video fails as well, walk through the architecture diagram in the README: the data flow and the
   guarantees (re-read, conflict check, holds). Depth and composure still score.

## Judge questions

Answer each one in about 15 seconds: the direct answer, one concrete proof, then a bridge back to the
strongest point. Never invent something that isn't built; technical judges reward exact scope.

- **"How much of this is real?"** Real: Google Calendar and Gmail on demo accounts, Slack, GitHub on a
  sandbox repo, Stripe in test mode, Grok. Simulated: the demo world and the project board (it stands in
  for a third-party tool), and the hosted mock demo. Say the test-mode parts out loud.
- **"Isn't this Rubrik Agent Rewind?"** Rubrik rewinds data and systems it already protects, for
  enterprises. This undoes actions in other people's apps (the invite, the post, the payment), works for
  tools nobody wrote an undo for, and is one proxy in front of any agent.
- **"What if the undo makes it worse?"** It re-reads before undoing: if a person changed the thing, it stops
  and asks. Every undo is verified by reading again, and anything unverified shows red.
- **"What about tools without a delete?"** They're red. They wait on a hold or need a human yes, and the
  screen says so.
- **"Does it scale?"** One undo step per tool, written once or inferred by Grok and verified.
- **"What did Grok Build do?"** Name the parallel agents and what each built, as in the README. Be exact.
- **"Who would pay for this?"** One sharp buyer: teams that let agents act in customer-facing tools
  (support refunds, sales outreach, ops). The pain is the one bad action nobody can take back.

## Rehearsal protocol (16:30–17:15)

- Run the table demo five times in a row, with a reset between runs. Time it, and fix only bugs on the demo
  path.
- Drill the failures out loud once each, so the fallback is a reflex:
  - **Wi-Fi drops:** switch to the phone hotspot.
  - **Grok is slow:** run a pre-tested card instead of free text.
  - **The backend crashes:** restart `scripts/dev.sh`; the journal survives in SQLite.
  - **Everything is broken:** play the video and narrate it live.
- Test the pitch once on someone non-technical. If they get lost, cut words.
