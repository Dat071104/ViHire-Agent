from dataclasses import dataclass
from functools import lru_cache
import os


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("VIHIRE_APP_NAME", "ViHire-Agent API")
    app_version: str = os.getenv("VIHIRE_APP_VERSION", "0.3.0-phase3")
    environment: str = os.getenv("VIHIRE_ENV", "development")
    debug: bool = os.getenv("VIHIRE_DEBUG", "false").lower() == "true"
    host: str = os.getenv("VIHIRE_HOST", "0.0.0.0")
    port: int = int(os.getenv("VIHIRE_PORT", "8000"))
    database_url: str = normalize_database_url(
        os.getenv(
            "VIHIRE_DATABASE_URL",
            "postgresql://vihire:vihire@postgres:5432/vihire",
        )
    )
    database_echo: bool = os.getenv("VIHIRE_DATABASE_ECHO", "false").lower() == "true"


@lru_cache
def get_settings() -> Settings:
    return Settings()
