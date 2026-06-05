from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app.database import get_session
from app.dependencies import get_ocr_provider, get_storage
from app.main import app
from app.services.ocr import OCRProvider
from app.services.storage import LocalStorage


class FakeOCRProvider(OCRProvider):
    def recognize_page(self, image_path: Path) -> str:
        return "raw text"


def _install_overrides(storage: LocalStorage, sqlite_session_override) -> None:
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override


def _upload_sample(client: TestClient, tmp_path: Path) -> str:
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)
    with image_path.open("rb") as handle:
        response = client.post(
            "/api/ocr/upload",
            files={"file": ("sample.png", handle, "image/png")},
        )
    assert response.status_code == 200
    return response.json()["temp_id"]


def test_save_record_history_detail_and_export(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    _install_overrides(storage, sqlite_session_override)

    client = TestClient(app)
    try:
        temp_id = _upload_sample(client, tmp_path)

        save_response = client.post(
            "/api/records",
            json={
                "temp_id": temp_id,
                "markdown_text": "# sample.png\n\nedited text",
                "cleanup_provider": "qwen",
                "cleanup_model": "qwen-demo",
            },
        )
        assert save_response.status_code == 200
        record_id = save_response.json()["id"]

        list_response = client.get("/api/records")
        assert list_response.status_code == 200
        assert list_response.json()[0]["original_filename"] == "sample.png"
        assert list_response.json()[0]["cleanup_provider"] == "qwen"

        detail_response = client.get(f"/api/records/{record_id}")
        assert detail_response.status_code == 200
        detail = detail_response.json()
        assert detail["markdown_text"] == "# sample.png\n\nedited text"
        assert detail["pages"][0]["raw_ocr_text"] == "raw text"
        assert detail["pages"][0]["image_url"].endswith(f"/pages/{record_id}/page-001.png")

        export_response = client.get(f"/api/records/{record_id}/export.txt")
        assert export_response.status_code == 200
        assert "edited text" in export_response.text
        assert (tmp_path / "storage" / "exports" / str(record_id) / "final.md").exists()
    finally:
        app.dependency_overrides.clear()


def test_save_record_rejects_missing_upload_session(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    _install_overrides(storage, sqlite_session_override)

    client = TestClient(app)
    try:
        response = client.post(
            "/api/records",
            json={"temp_id": "missing", "markdown_text": "# missing"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["detail"] == "Upload session not found."


def test_file_router_blocks_path_escape(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    _install_overrides(storage, sqlite_session_override)

    client = TestClient(app)
    try:
        response = client.get("/api/files/../outside.txt")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
