from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQLITE_URL_PREFIX = "sqlite:///"


def _project_path(value: Path) -> Path:
    if value.is_absolute():
        return value
    return PROJECT_ROOT / value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = f"sqlite:///{PROJECT_ROOT / 'data' / 'web_ocr.db'}"
    storage_root: Path = PROJECT_ROOT / "storage"
    ocr_provider: str = "paddleocr"
    paddleocr_lang: str = "ch"
    cleanup_providers: str = "gemini,kimi,glm,qwen"

    gemini_api_key: str = ""
    gemini_model: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    kimi_api_key: str = ""
    kimi_model: str = ""
    kimi_base_url: str = ""
    glm_api_key: str = ""
    glm_model: str = ""
    glm_base_url: str = ""
    qwen_api_key: str = ""
    qwen_model: str = ""
    qwen_base_url: str = ""

    max_upload_bytes: Optional[int] = Field(default=None)
    supported_extensions: set[str] = Field(
        default_factory=lambda: {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
    )

    @field_validator("database_url", mode="after")
    @classmethod
    def resolve_relative_sqlite_url(cls, value: str) -> str:
        if not value.startswith(SQLITE_URL_PREFIX):
            return value
        raw_path = value.removeprefix(SQLITE_URL_PREFIX)
        if raw_path in {"", ":memory:"}:
            return value
        db_path = Path(raw_path)
        if db_path.is_absolute():
            return value
        return f"{SQLITE_URL_PREFIX}{PROJECT_ROOT / db_path}"

    @field_validator("storage_root", mode="after")
    @classmethod
    def resolve_relative_storage_root(cls, value: Path) -> Path:
        return _project_path(value)

    @property
    def enabled_cleanup_providers(self) -> list[str]:
        return [item.strip() for item in self.cleanup_providers.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
