"""Authorise the agent's Google account for Calendar + Gmail and save the token.

Run from backend/:  uv run python ../scripts/google_auth.py
Needs GOOGLE_CLIENT_SECRETS (a Desktop-app OAuth client JSON) in secrets/. Writes GOOGLE_TOKEN.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from google_auth_oauthlib.flow import InstalledAppFlow  # noqa: E402

from strgz.config import settings  # noqa: E402

SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/gmail.modify",  # drafts, send, trash
]

secrets = settings.path(settings.google_client_secrets)
token = settings.path(settings.google_token)
if not secrets.exists():
    sys.exit(f"Missing {secrets}: download the OAuth client JSON (Desktop app) from Google Cloud Console.")
flow = InstalledAppFlow.from_client_secrets_file(str(secrets), SCOPES)
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
token.parent.mkdir(parents=True, exist_ok=True)
token.write_text(creds.to_json())
token.chmod(0o600)
print(f"Saved {token}. Log in with the AGENT account, not the recipient.")
