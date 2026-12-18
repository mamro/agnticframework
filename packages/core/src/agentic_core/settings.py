"""Course-wide settings, read from environment variables and the repo's .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Provider = Literal["anthropic", "openai", "gemini"]

# packages/core/src/agentic_core/settings.py -> repo root is five levels up
REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None

    default_provider: Provider = "anthropic"

    anthropic_model: str = "claude-haiku-5-5"
    openai_model: str = "gpt-6-luna"
    gemini_model: str = "gemini-3.1-flash-lite"

    def api_key(self, provider: Provider) -> str | None:
        secret = getattr(self, f"{provider}_api_key")
        value = secret.get_secret_value() if secret else ""
        return value or None

    def model(self, provider: Provider) -> str:
        return getattr(self, f"{provider}_model")

    def configured_providers(self) -> list[Provider]:
        return [p for p in ("anthropic", "openai", "gemini") if self.api_key(p)]


@lru_cache
def get_settings() -> Settings:
    return Settings()
