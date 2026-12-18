# Hosted demo

Three ways to let someone see Strg+Z, best first. Pick by who needs it and what it's allowed to touch.

## 1. The live laptop (the main demo)

Judging happens at the table and on stage, so the real stack on your laptop with real apps on a second
screen is what wins. Everything else is a backup.

## 2. A static mock on GitHub Pages (a link anyone can open)

`web/` has a mock mode (`?mock=1`) that runs the whole timeline and slider in the browser with a
simulated world, so there's no backend, no secrets and no cost. That makes it safe to link from the README
and the submission: judges can try the slider on their phones after your slot.

```bash
scripts/pages_demo.sh             # build only, into .scratch/pages (gitignored); check it locally
scripts/pages_demo.sh --publish   # push to the gh-pages branch and switch on GitHub Pages
```

- On a free GitHub plan, Pages needs a **public** repo, so publish after the repo goes public (17:30, see
  `delivery.md`). Publishing is public. Do it only when the user says so.
- The link is `https://<owner>.github.io/<repo>/?mock=1&dev=1`, and the script prints it.
- Label it honestly, for example in the README: "Hosted demo: simulated world in the browser. The real
  thing changes real apps and runs on the laptop." Calling a mock "live" would cost trust the moment a
  judge notices.

To preview the build locally before publishing:

```bash
cd .scratch/pages && python3 -m http.server 4173
```

Then open `http://localhost:4173/?mock=1&dev=1`. Assets resolve under `/<repo>/`, so a 404 on assets in
this local preview is expected; the published copy is the real check.

## 3. A tunnel to the full stack (only for agents)

`scripts/tunnel.sh` gives a public `https://….trycloudflare.com` URL for port 8000. Use it only for an agent
that must reach `/mcp` from outside the laptop, such as the Grok Bot connector.

**The tunnel exposes the whole port, and only `/mcp` checks `STRGZ_CONNECTOR_TOKEN`.** `/api/*` (rewind,
agent runs, demo actions, reset) has no auth, so anyone who has the URL can act on your real accounts and
spend Grok credits. Keep the tunnel up only while you need it, never post the URL, and never tunnel the UI
port (5173) as a "hosted demo".

Mazed's Percept-1 needs a public **LiveKit** URL, and a cloudflared tunnel doesn't carry WebRTC media. Use
LiveKit Cloud for that (see `backend.md`).
