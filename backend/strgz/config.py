from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    strgz_db: str = "./data/journal.sqlite"
    strgz_public_url: str = ""
    strgz_hold_seconds: int = 120
    strgz_connector_token: str = ""
    strgz_demo: bool = True  # mount the in-memory demo service (turn off for the real demo)
    strgz_board: bool = True  # in-memory third-party board nobody wrote an undo for (Grok infers it)
    strgz_confirm_timeout: int = 45  # seconds a red action waits for a human yes/no

    xai_api_key: str = ""
    xai_base_url: str = "https://api.x.ai/v1"
    xai_model: str = "grok-4.7"
    strgz_use_grok_cli: bool = False  # use local `grok` Build CLI when XAI_API_KEY is unset

    google_client_secrets: str = "./secrets/google_client.json"
    google_token: str = "./secrets/google_token.json"
    google_calendar_id: str = "primary"
    demo_recipient_email: str = ""

    slack_bot_token: str = ""
    slack_channel: str = "#team"

    github_token: str = ""
    github_admin_token: str = ""
    github_repo: str = ""
    github_branch: str = "main"

    stripe_secret_key: str = ""
    stripe_customer_id: str = ""
    stripe_payment_method: str = "pm_card_visa"

    mailpit_smtp_host: str = "127.0.0.1"
    mailpit_smtp_port: int = 1025
    mailpit_api_url: str = ""  # e.g. http://127.0.0.1:8025 — empty disables Mailpit fallback

    mazed_api_key: str = ""
    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""

    def path(self, value: str) -> Path:
        p = Path(value)
        return p if p.is_absolute() else ROOT / p


settings = Settings()
