"""Settings, read from environment variables (and backend/.env when run locally)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres for the connectors table. Empty = database routes answer 503.
    database_url: str = ""

    # Nango API, reached from the backend (internal URL in compose, localhost when run directly)
    nango_host: str = "http://localhost:3003"
    nango_secret_key: str = ""
    nango_timeout_seconds: float = 15.0

    # Shared secret the LegisGenie agents send as X-LegisGenie-API-Key. Empty = agent requests refused.
    legisgenie_api_key: str = ""

    # Signs the bearer tokens the web app gets from /auth/login. Empty = login disabled.
    session_secret: str = ""
    session_ttl_minutes: int = 480

    # First admin, created at startup only when the users table is empty.
    initial_admin_email: str = ""
    initial_admin_password: str = ""

    # Browser origins allowed to call the API, comma-separated.
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def nango_base_url(self) -> str:
        return self.nango_host.rstrip("/")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def async_database_url(self) -> str:
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                return "postgresql+asyncpg://" + self.database_url[len(prefix):]
        return self.database_url


def get_settings() -> Settings:
    return Settings()
