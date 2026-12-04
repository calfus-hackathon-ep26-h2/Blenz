"""Settings, read from environment variables (and backend/.env when run locally)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Nango API, reached from the backend (internal URL in compose, localhost when run directly)
    nango_host: str = "http://localhost:3003"
    nango_secret_key: str = ""
    nango_timeout_seconds: float = 15.0

    # Shared secret the LegisGenie agents send as X-LegisGenie-API-Key. Empty = every request refused.
    legisgenie_api_key: str = ""

    @property
    def nango_base_url(self) -> str:
        return self.nango_host.rstrip("/")


def get_settings() -> Settings:
    return Settings()
