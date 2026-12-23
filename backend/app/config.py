import os


class Settings:
    """Environment-driven settings. No secrets are hard-coded for production;
    the defaults below are for local development only."""

    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./guildops.db")
    secret_key: str = os.getenv("SECRET_KEY", "dev-only-change-me-in-production")
    token_ttl_hours: int = int(os.getenv("TOKEN_TTL_HOURS", "12"))
    demo_organiser_email: str = os.getenv("DEMO_ORGANISER_EMAIL", "organiser@guildops.local")
    demo_organiser_password: str = os.getenv("DEMO_ORGANISER_PASSWORD", "demo1234")
    demo_volunteer_email: str = os.getenv("DEMO_VOLUNTEER_EMAIL", "volunteer@guildops.local")
    demo_volunteer_password: str = os.getenv("DEMO_VOLUNTEER_PASSWORD", "demo1234")
    # SMTP is optional. When unset, notifications are recorded in the
    # notifications table and logged to the console (see services/notifications.py).
    smtp_host: str | None = os.getenv("SMTP_HOST") or None
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_username: str | None = os.getenv("SMTP_USERNAME") or None
    smtp_password: str | None = os.getenv("SMTP_PASSWORD") or None
    smtp_from: str = os.getenv("SMTP_FROM", "guildops@localhost")


settings = Settings()
