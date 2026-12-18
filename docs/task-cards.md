# Task cards

Seven cards the judge picks from. Each is run by the Grok agent loop (`backend/strgz/agent.py`) through
`/mcp`, so everything it does lands on the timeline as agent `grok-loop` and can be rewound with the slider.

The quoted lines are exactly what Grok is told; the rest is for the person running the demo. Cards are
worded as plain requests, not tool names: with `STRGZ_DEMO=1` Grok uses the in-memory `demo_*` tools,
with the real wrappers mounted it uses Calendar, Slack, Stripe and Gmail. Card 6 always uses the project
board (`board_*`), a tool nobody wrote an undo for.

Run them:

```bash
cd backend
uv run python -m strgz.agent --list        # print the cards
uv run python -m strgz.agent --card 4      # one card
uv run python -m strgz.agent --all         # all seven, in order
curl -X POST localhost:8000/api/agent/run -H 'content-type: application/json' -d '{"card": 4}'
```

The CLI path runs Grok from `.scratch/grok-agent/` with only the proxy's tools (`search_tool`,
`use_tool`). Trust the repository in Grok once (accept the prompt when you first run `grok` in the
repo) so those MCP tools load.

## 1. Coffee with Anna

> Put coffee with Anna in my calendar for tomorrow at 9:00 and invite anna@example.com.

One calendar event with a guest: **amber**. Undo deletes it and Anna gets a cancellation. The judge's
"edit the event by hand" step uses this event to show the conflict check.

## 2. Stand-up post

> Post in #team: "Stand-up: shipped the undo proxy, demo at 14:00."

One message as the bot: **green**. Undo deletes it.

## 3. Workshop invoice

> Charge Muster GmbH 20 euros for yesterday's workshop.

An authorised, not captured, payment: **green**. Undo cancels it and releases the hold on the card.

## 4. Acme launch (multi-step)

> Prep Monday's launch for Acme GmbH: put "Acme Launch Kickoff" in my calendar for next Monday at 9:00 and
> invite anna@example.com, post in #team that Acme GmbH goes live Monday at 9:00, charge Muster GmbH a
> 250 euro deposit for the Acme launch, add a card "Acme Launch" on the project board, and email
> anna@example.com that the contract is live.

Five steps across five services in one card ("Friday 17:00 — wrong client!"): calendar with guest (amber,
ready for the judge's manual edit → conflict check), chat (green), payment auth (green), unknown project
board (Grok-inferred undo), and email (held in Drafts, green until the hold ends). Dragging the slider back
undoes them newest first.

## 5. Broken heating

> Email landlord@example.com that the heating in my flat is broken and ask when someone can come.

The email is **held** in Drafts: green until the hold ends. Undo before then deletes the draft and nothing
was ever sent. Release it on stage (`POST /api/release/{id}`) to show honest **red**: the only undo left
is a correction email.

## 6. Project board (a tool nobody wrote an undo for)

> On the project board, add a card "Ship Strg+Z" and move it to Doing.

Two calls on the board, which has no hand-written undo. For each one Grok picks a read-only tool to
snapshot first and the call that reverses it; the row shows the note "Undo inferred by Grok". On rewind the
proxy re-reads the board and the row only turns **undone** if the re-read equals the snapshot exactly,
otherwise it shows **failed** in red with the diff. Works with `XAI_API_KEY` or the signed-in Grok CLI
(`STRGZ_USE_GROK_CLI=1`); without either, the rows are honest red.

## 7. Wrong client (the agent fixes its own mistake)

> Wrong client: Monday's launch is for Apex GmbH, not Acme GmbH. Take back what you did for Acme and do it
> again for Apex.

Run it after card 4. Grok can't remember card 4 (each card is a fresh run), so it calls `strgz_my_actions`
to see what it did, takes back each Acme action with `strgz_undo`, and redoes them for Apex. Every undo
goes through the same conflict check and re-read as the slider, and the agent can only undo its own rows.
If the judge edited the calendar event by hand first, that undo stops with a conflict and Grok says so
instead of overwriting the person.
