from pathlib import Path

from app.config import PROJECT_ROOT, Settings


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


def test_default_paths_are_anchored_to_project_root():
    settings = Settings(_env_file=None)

    assert settings.storage_root == PROJECT_ROOT / "storage"
    assert settings.database_url == f"sqlite:///{PROJECT_ROOT / 'data' / 'web_ocr.db'}"


def test_env_example_relative_paths_are_anchored_to_project_root():
    settings = Settings(_env_file=PROJECT_ROOT / ".env.example")

    assert settings.storage_root == PROJECT_ROOT / "storage"
    assert settings.database_url == f"sqlite:///{PROJECT_ROOT / 'data' / 'web_ocr.db'}"
