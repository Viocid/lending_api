from pathlib import Path

from pydantic import EmailStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_title: str = "Developer Landing API"
    app_description: str = (
        "Backend API for a developer landing contact form with email "
        "notifications, AI request analysis, rate limiting, metrics and logs."
    )
    debug: bool = False

    data_dir: Path = Path("data")
    log_dir: Path = Path("logs")
    database_url: str = "sqlite+aiosqlite:///./data/app.db"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    owner_email: EmailStr = "owner@example.com"
    from_email: EmailStr = "noreply@example.com"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    smtp_timeout: int = 10

    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_timeout: int = 12

    rate_limit_requests: int = 5
    rate_limit_window_seconds: int = 3600

    logging_format: str = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    logging_dt_format: str = "%Y-%m-%d %H:%M:%S"

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value):
        if isinstance(value, str) and value.lower() in {"release", "prod", "production"}:
            return False
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_username and self.smtp_password)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
