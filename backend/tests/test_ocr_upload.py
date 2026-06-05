from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
from sqlmodel import select

from app.database import get_session
from app.dependencies import get_ocr_provider, get_storage
from app.main import app
from app.models import UploadSession
from app.services.ocr import OCRProvider
from app.services.storage import LocalStorage


class FakeOCRProvider(OCRProvider):
    def recognize_page(self, image_path: Path) -> str:
        return f"recognized {image_path.name}"


class FailingOCRProvider(OCRProvider):
    def recognize_page(self, image_path: Path) -> str:
        raise RuntimeError("ocr failed")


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
    manifest = storage.read_temp_manifest(body["temp_id"])
    assert manifest["page_count"] == 1
    assert manifest["pages"][0]["ocr_status"] == "completed"

    override = sqlite_session_override()
    session = next(override)
    try:
        upload = session.exec(select(UploadSession)).one()
        assert upload.temp_id == body["temp_id"]
        assert upload.original_filename == "sample.png"
    finally:
        session.close()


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


def test_upload_rejects_corrupt_supported_file_and_cleans_temp_workspace(
    tmp_path: Path,
    sqlite_session_override,
):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override

    client = TestClient(app)
    try:
        response = client.post(
            "/api/ocr/upload",
            files={"file": ("broken.png", b"not-an-image", "image/png")},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
    assert response.json()["detail"] == "File upload or processing failed."
    assert list((tmp_path / "storage" / "tmp").iterdir()) == []


def test_upload_preserves_page_when_ocr_fails(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FailingOCRProvider()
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
    page = response.json()["pages"][0]
    assert page["ocr_status"] == "failed"
    assert page["raw_ocr_text"] == "ocr failed"
