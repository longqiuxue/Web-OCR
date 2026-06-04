from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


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

    @property
    def enabled_cleanup_providers(self) -> list[str]:
        return [item.strip() for item in self.cleanup_providers.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
