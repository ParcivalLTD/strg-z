#!/usr/bin/env bash
# Public HTTPS URL for /mcp (Grok rejects localhost). Serves Streamable HTTP, which quick tunnels support.
# Put the printed URL + /mcp into Grok Bot's custom connector, and into STRGZ_PUBLIC_URL.
set -euo pipefail
if command -v cloudflared >/dev/null; then
  exec cloudflared tunnel --no-autoupdate --url http://localhost:8000
elif command -v ngrok >/dev/null; then
  # With a reserved static domain: ngrok http --domain=<your-domain> 8000
  exec ngrok http 8000
else
  echo "No tunnel tool. Install one:  sudo pacman -S cloudflared" >&2
  exit 1
fi
