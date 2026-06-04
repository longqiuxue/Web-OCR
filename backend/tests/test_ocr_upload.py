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
        return f"recognized {image_path.name}"


def test_upload_image_runs_ocr_and_returns_combined_markdown(
    tmp_path: Path,
    sqlite_session_override,
):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override

    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)

    client = TestClient(app)
    try:
        with image_path.open("rb") as handle:
            response = client.post(
                "/api/ocr/upload",
                files={"file": ("sample.png", handle, "image/png")},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["original_filename"] == "sample.png"
    assert body["file_type"] == "image"
    assert body["page_count"] == 1
    assert body["ocr_provider"] == "paddleocr"
    assert body["pages"][0]["raw_ocr_text"] == "recognized page-001.png"
    assert body["combined_markdown"].startswith("# sample.png")


def test_upload_rejects_unsupported_extension(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override

    client = TestClient(app)
    try:
        response = client.post(
            "/api/ocr/upload",
            files={"file": ("notes.txt", b"text", "text/plain")},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file format."
