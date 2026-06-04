from pathlib import Path

from app.config import Settings


def test_default_settings_keep_upload_size_unlimited(tmp_path: Path):
    settings = Settings(storage_root=tmp_path / "storage", database_url="sqlite:///./data/test.db")

    assert settings.max_upload_bytes is None
    assert ".pdf" in settings.supported_extensions
    assert ".png" in settings.supported_extensions
    assert settings.storage_root == tmp_path / "storage"


def test_settings_expose_configured_cleanup_providers(tmp_path: Path):
    settings = Settings(
        storage_root=tmp_path / "storage",
        cleanup_providers="gemini,kimi,glm,qwen",
    )

    assert settings.enabled_cleanup_providers == ["gemini", "kimi", "glm", "qwen"]
