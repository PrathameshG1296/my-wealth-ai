"""Application configuration loaded from environment variables."""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import List

from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL_KEYS_FILE = BASE_DIR / ".local_runtime_keys"


def _load_or_create_local_keys() -> tuple[str, str]:
    """Ensure local dev keys persist across restarts without committing secrets."""
    if LOCAL_KEYS_FILE.exists():
        lines = LOCAL_KEYS_FILE.read_text(encoding="utf-8").splitlines()
        if len(lines) >= 2 and lines[0].strip() and lines[1].strip():
            return lines[0].strip(), lines[1].strip()
    jwt_secret = secrets.token_urlsafe(48)
    fernet_key = Fernet.generate_key().decode("utf-8")
    LOCAL_KEYS_FILE.write_text(f"{jwt_secret}\n{fernet_key}\n", encoding="utf-8")
    return jwt_secret, fernet_key


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "MY WEALTH AI"
    APP_TAGLINE: str = "PERSONAL FINANCIAL INTELLIGENCE SYSTEM"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'my_wealth_ai.db').as_posix()}"

    JWT_SECRET_KEY: str = ""
    FIELD_ENCRYPTION_KEY: str = ""

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_MINUTES: int = 15
    DEFAULT_INACTIVITY_LOCK_MINUTES: int = 5

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    WEBAUTHN_RP_ID: str = "localhost"
    WEBAUTHN_RP_NAME: str = "MY WEALTH AI"
    WEBAUTHN_ORIGIN: str = "http://localhost:3000"

    OLLAMA_BASE_URL: str = ""
    OLLAMA_MODEL: str = "llama3.2"
    GEMINI_API_KEY: str = ""

    def resolved_keys(self) -> tuple[str, str]:
        if self.JWT_SECRET_KEY and self.FIELD_ENCRYPTION_KEY:
            return self.JWT_SECRET_KEY, self.FIELD_ENCRYPTION_KEY
        local_jwt, local_fernet = _load_or_create_local_keys()
        return (
            self.JWT_SECRET_KEY or local_jwt,
            self.FIELD_ENCRYPTION_KEY or local_fernet,
        )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
JWT_SECRET, FERNET_KEY = settings.resolved_keys()
