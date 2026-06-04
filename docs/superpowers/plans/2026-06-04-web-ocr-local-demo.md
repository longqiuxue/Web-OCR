# Web OCR Local Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Version 1 local Web OCR demo described in `docs/superpowers/specs/2026-06-04-web-ocr-prd-design.md`.

**Architecture:** Use a React/Vite frontend and a FastAPI backend. The backend owns upload handling, local storage, PDF page rendering, PaddleOCR recognition, optional LLM cleanup, SQLite persistence, history retrieval, and export serving.

**Tech Stack:** Python 3.11+, FastAPI, SQLModel, SQLite, PyMuPDF, Pillow, PaddleOCR, httpx, pytest, React, Vite, TypeScript, Vitest, Testing Library.

---

## File Structure

Create this structure from the empty repository:

```text
.
  .env.example
  .gitignore
  README.md
  backend/
    requirements.txt
    app/
      __init__.py
      main.py
      config.py
      database.py
      models.py
      schemas.py
      dependencies.py
      routers/
        __init__.py
        cleanup.py
        files.py
        ocr.py
        records.py
      services/
        __init__.py
        cleanup.py
        document.py
        markdown.py
        ocr.py
        storage.py
    tests/
      conftest.py
      test_cleanup.py
      test_config.py
      test_document.py
      test_ocr_upload.py
      test_records.py
      test_storage.py
  frontend/
    index.html
    package.json
    tsconfig.json
    vite.config.ts
    src/
      App.tsx
      api.ts
      main.tsx
      styles.css
      types.ts
      components/
        CleanupControls.tsx
        HistoryPage.tsx
        OcrWorkbench.tsx
        PagePreview.tsx
        TextPanel.tsx
      test/
        setup.ts
      __tests__/
        App.test.tsx
        api.test.ts
        OcrWorkbench.test.tsx
        HistoryPage.test.tsx
```

File responsibilities:

- `backend/app/config.py`: environment-backed settings, supported file extensions, storage/database paths.
- `backend/app/database.py`: SQLModel engine/session creation and database initialization.
- `backend/app/models.py`: SQLite tables for records, pages, cleanup runs, and upload sessions.
- `backend/app/schemas.py`: API request/response models.
- `backend/app/services/storage.py`: local file paths, safe writes, temp manifests, record export writes.
- `backend/app/services/document.py`: image/PDF normalization into page image files.
- `backend/app/services/ocr.py`: OCR provider interface, PaddleOCR adapter, fake test provider.
- `backend/app/services/cleanup.py`: cleanup provider interface, provider registry, Gemini/OpenAI-compatible clients.
- `backend/app/services/markdown.py`: combine page text into Markdown and generate text export.
- `backend/app/routers/*.py`: REST endpoints.
- `frontend/src/api.ts`: typed fetch client for backend API.
- `frontend/src/components/OcrWorkbench.tsx`: upload, page preview, editor, cleanup, save, copy, export.
- `frontend/src/components/HistoryPage.tsx`: history list and detail view.

---

## Task 1: Repository Skeleton And Backend Settings

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/tests/test_config.py`

- [ ] **Step 1: Write the failing settings test**

Create `backend/tests/test_config.py`:

```python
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
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd backend
pytest tests/test_config.py -v
```

Expected: FAIL because `app.config` does not exist.

- [ ] **Step 3: Create backend dependency list**

Create `backend/requirements.txt`:

```text
fastapi==0.115.6
uvicorn[standard]==0.32.1
python-multipart==0.0.19
sqlmodel==0.0.22
pydantic-settings==2.7.1
pymupdf==1.25.1
pillow==11.0.0
paddleocr==2.9.1
httpx==0.28.1
pytest==8.3.4
pytest-asyncio==0.25.0
```

- [ ] **Step 4: Create environment example**

Create `.env.example`:

```text
DATABASE_URL=sqlite:///./data/web_ocr.db
STORAGE_ROOT=./storage
OCR_PROVIDER=paddleocr
PADDLEOCR_LANG=ch
CLEANUP_PROVIDERS=gemini,kimi,glm,qwen
GEMINI_API_KEY=
GEMINI_MODEL=
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
KIMI_API_KEY=
KIMI_MODEL=
KIMI_BASE_URL=
GLM_API_KEY=
GLM_MODEL=
GLM_BASE_URL=
QWEN_API_KEY=
QWEN_MODEL=
QWEN_BASE_URL=
```

- [ ] **Step 5: Create ignore rules**

Create `.gitignore`:

```text
.DS_Store
.env
__pycache__/
*.pyc
.pytest_cache/
.venv/
node_modules/
frontend/dist/
data/
storage/
```

- [ ] **Step 6: Implement settings**

Create `backend/app/__init__.py` as an empty file.

Create `backend/app/config.py`:

```python
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./data/web_ocr.db"
    storage_root: Path = Path("./storage")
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

    max_upload_bytes: int | None = Field(default=None)
    supported_extensions: set[str] = Field(
        default_factory=lambda: {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
    )

    @property
    def enabled_cleanup_providers(self) -> list[str]:
        return [item.strip() for item in self.cleanup_providers.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 7: Run the test and verify it passes**

Run:

```bash
cd backend
pytest tests/test_config.py -v
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add .gitignore .env.example backend/requirements.txt backend/app/__init__.py backend/app/config.py backend/tests/test_config.py
git commit -m "chore: add backend settings skeleton"
```

---

## Task 2: Database Models And Session Management

**Files:**
- Create: `backend/app/database.py`
- Create: `backend/app/models.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_storage.py`

- [ ] **Step 1: Write the failing database model test**

Create `backend/tests/conftest.py`:

```python
from collections.abc import Callable, Generator
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def sqlite_session_override(tmp_path: Path) -> Callable[[], Generator[Session, None, None]]:
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    def override() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    return override
```

Create `backend/tests/test_storage.py`:

```python
from sqlmodel import select

from app.models import CleanupRun, OCRPage, OCRRecord, UploadSession


def test_database_models_can_persist_record_page_cleanup_and_upload(db_session):
    upload = UploadSession(
        temp_id="temp-1",
        original_filename="sample.pdf",
        file_type="pdf",
        manifest_path="/tmp/manifest.json",
    )
    db_session.add(upload)
    db_session.commit()

    record = OCRRecord(
        original_filename="sample.pdf",
        file_type="pdf",
        page_count=1,
        ocr_provider="paddleocr",
        status="saved",
        original_file_path="/storage/originals/1/sample.pdf",
        markdown_file_path="/storage/exports/1/final.md",
        txt_export_path="/storage/exports/1/final.txt",
        markdown_text="# sample.pdf\n\n## Page 1\n\ntext",
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    page = OCRPage(
        record_id=record.id,
        page_number=1,
        image_path="/storage/pages/1/page-001.png",
        raw_ocr_text="text",
        ocr_status="completed",
    )
    cleanup = CleanupRun(
        record_id=record.id,
        provider="qwen",
        model="qwen-demo",
        input_text="raw",
        output_text="clean",
        status="completed",
    )
    db_session.add(page)
    db_session.add(cleanup)
    db_session.commit()

    saved = db_session.exec(select(OCRRecord).where(OCRRecord.id == record.id)).one()
    assert saved.page_count == 1
    assert saved.markdown_text.startswith("# sample.pdf")
    assert db_session.exec(select(OCRPage)).one().raw_ocr_text == "text"
    assert db_session.exec(select(CleanupRun)).one().provider == "qwen"
    assert db_session.exec(select(UploadSession)).one().temp_id == "temp-1"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd backend
pytest tests/test_storage.py -v
```

Expected: FAIL because `app.models` does not exist.

- [ ] **Step 3: Implement database models**

Create `backend/app/models.py`:

```python
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UploadSession(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    temp_id: str = Field(index=True, unique=True)
    original_filename: str
    file_type: str
    manifest_path: str
    created_at: datetime = Field(default_factory=utc_now)


class OCRRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    original_filename: str
    file_type: str
    page_count: int
    ocr_provider: str = "paddleocr"
    cleanup_provider: str | None = None
    cleanup_model: str | None = None
    status: str = "saved"
    original_file_path: str
    markdown_file_path: str
    txt_export_path: str | None = None
    markdown_text: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class OCRPage(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    record_id: int = Field(foreign_key="ocrrecord.id", index=True)
    page_number: int
    image_path: str
    raw_ocr_text: str = ""
    ocr_status: str = "completed"
    created_at: datetime = Field(default_factory=utc_now)


class CleanupRun(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    record_id: int | None = Field(default=None, foreign_key="ocrrecord.id", index=True)
    provider: str
    model: str
    input_text: str
    output_text: str = ""
    status: str
    error_message: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
```

- [ ] **Step 4: Implement session management**

Create `backend/app/database.py`:

```python
from collections.abc import Generator
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings


settings = get_settings()

if settings.database_url.startswith("sqlite:///"):
    sqlite_path = settings.database_url.replace("sqlite:///", "", 1)
    if sqlite_path != ":memory:":
        Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

- [ ] **Step 5: Run the test and verify it passes**

Run:

```bash
cd backend
pytest tests/test_storage.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/database.py backend/app/models.py backend/tests/conftest.py backend/tests/test_storage.py
git commit -m "feat: add sqlite data models"
```

---

## Task 3: Storage, Markdown, And Document Page Rendering

**Files:**
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/storage.py`
- Create: `backend/app/services/markdown.py`
- Create: `backend/app/services/document.py`
- Create: `backend/tests/test_document.py`

- [ ] **Step 1: Write failing service tests**

Create `backend/tests/test_document.py`:

```python
from pathlib import Path

import fitz
from PIL import Image

from app.services.document import convert_upload_to_pages
from app.services.markdown import build_markdown, markdown_to_txt
from app.services.storage import LocalStorage


def test_storage_writes_manifest_and_exports(tmp_path: Path):
    storage = LocalStorage(tmp_path)
    temp_dir = storage.create_temp_workspace("abc")
    manifest_path = storage.write_temp_manifest(
        "abc",
        {
            "temp_id": "abc",
            "original_filename": "sample.png",
            "file_type": "image",
            "pages": [],
        },
    )
    markdown_path, txt_path = storage.write_exports(3, "# Title\n\nText")

    assert temp_dir.exists()
    assert manifest_path.exists()
    assert markdown_path.read_text(encoding="utf-8") == "# Title\n\nText"
    assert txt_path.read_text(encoding="utf-8") == "Title\n\nText"


def test_markdown_builder_groups_pdf_pages():
    markdown = build_markdown(
        "sample.pdf",
        [
            {"page_number": 1, "raw_ocr_text": "one"},
            {"page_number": 2, "raw_ocr_text": "two"},
        ],
    )

    assert markdown == "# sample.pdf\n\n## Page 1\n\none\n\n## Page 2\n\ntwo"
    assert markdown_to_txt(markdown) == "sample.pdf\n\nPage 1\n\none\n\nPage 2\n\ntwo"


def test_convert_image_upload_to_single_page(tmp_path: Path):
    image_path = tmp_path / "source.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)
    output_dir = tmp_path / "pages"

    pages = convert_upload_to_pages(image_path, "image", output_dir)

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert pages[0].image_path.exists()


def test_convert_pdf_upload_to_page_images(tmp_path: Path):
    pdf_path = tmp_path / "sample.pdf"
    doc = fitz.open()
    doc.new_page(width=100, height=100)
    doc.save(pdf_path)
    doc.close()

    pages = convert_upload_to_pages(pdf_path, "pdf", tmp_path / "pages")

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert pages[0].image_path.name == "page-001.png"
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
cd backend
pytest tests/test_document.py -v
```

Expected: FAIL because storage, markdown, and document services do not exist.

- [ ] **Step 3: Implement Markdown helpers**

Create `backend/app/services/__init__.py` as an empty file.

Create `backend/app/services/markdown.py`:

```python
import re


def build_markdown(original_filename: str, pages: list[dict]) -> str:
    sections = [f"# {original_filename}"]
    for page in pages:
        text = str(page.get("raw_ocr_text") or "").strip()
        sections.append(f"## Page {page['page_number']}\n\n{text}")
    return "\n\n".join(sections).strip()


def markdown_to_txt(markdown_text: str) -> str:
    lines: list[str] = []
    for line in markdown_text.splitlines():
        cleaned = re.sub(r"^#{1,6}\s*", "", line)
        cleaned = re.sub(r"[*_`]", "", cleaned)
        lines.append(cleaned)
    return "\n".join(lines).strip()
```

- [ ] **Step 4: Implement local storage service**

Create `backend/app/services/storage.py`:

```python
import json
import shutil
from pathlib import Path
from uuid import uuid4

from app.services.markdown import markdown_to_txt


class LocalStorage:
    def __init__(self, root: Path):
        self.root = root

    def ensure_root(self) -> None:
        for name in ("tmp", "originals", "pages", "exports"):
            (self.root / name).mkdir(parents=True, exist_ok=True)

    def new_temp_id(self) -> str:
        return uuid4().hex

    def create_temp_workspace(self, temp_id: str) -> Path:
        self.ensure_root()
        temp_dir = self.root / "tmp" / temp_id
        (temp_dir / "originals").mkdir(parents=True, exist_ok=True)
        (temp_dir / "pages").mkdir(parents=True, exist_ok=True)
        return temp_dir

    def save_original_bytes(self, temp_id: str, filename: str, content: bytes) -> Path:
        safe_name = Path(filename).name
        target = self.create_temp_workspace(temp_id) / "originals" / safe_name
        target.write_bytes(content)
        return target

    def temp_pages_dir(self, temp_id: str) -> Path:
        return self.create_temp_workspace(temp_id) / "pages"

    def write_temp_manifest(self, temp_id: str, manifest: dict) -> Path:
        path = self.create_temp_workspace(temp_id) / "manifest.json"
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def read_temp_manifest(self, temp_id: str) -> dict:
        path = self.root / "tmp" / temp_id / "manifest.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def promote_temp_files(self, temp_id: str, record_id: int) -> tuple[Path, Path]:
        self.ensure_root()
        temp_dir = self.root / "tmp" / temp_id
        original_target = self.root / "originals" / str(record_id)
        pages_target = self.root / "pages" / str(record_id)
        if original_target.exists():
            shutil.rmtree(original_target)
        if pages_target.exists():
            shutil.rmtree(pages_target)
        shutil.copytree(temp_dir / "originals", original_target)
        shutil.copytree(temp_dir / "pages", pages_target)
        return original_target, pages_target

    def write_exports(self, record_id: int, markdown_text: str) -> tuple[Path, Path]:
        export_dir = self.root / "exports" / str(record_id)
        export_dir.mkdir(parents=True, exist_ok=True)
        markdown_path = export_dir / "final.md"
        txt_path = export_dir / "final.txt"
        markdown_path.write_text(markdown_text, encoding="utf-8")
        txt_path.write_text(markdown_to_txt(markdown_text), encoding="utf-8")
        return markdown_path, txt_path
```

- [ ] **Step 5: Implement document conversion**

Create `backend/app/services/document.py`:

```python
from dataclasses import dataclass
from pathlib import Path
import shutil

import fitz


@dataclass(frozen=True)
class RenderedPage:
    page_number: int
    image_path: Path


def convert_upload_to_pages(source_path: Path, file_type: str, output_dir: Path) -> list[RenderedPage]:
    output_dir.mkdir(parents=True, exist_ok=True)
    if file_type == "image":
        target = output_dir / "page-001.png"
        shutil.copyfile(source_path, target)
        return [RenderedPage(page_number=1, image_path=target)]
    if file_type == "pdf":
        return _render_pdf(source_path, output_dir)
    raise ValueError(f"Unsupported file type: {file_type}")


def _render_pdf(source_path: Path, output_dir: Path) -> list[RenderedPage]:
    rendered: list[RenderedPage] = []
    doc = fitz.open(source_path)
    try:
        for index, page in enumerate(doc, start=1):
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            target = output_dir / f"page-{index:03d}.png"
            pixmap.save(target)
            rendered.append(RenderedPage(page_number=index, image_path=target))
    finally:
        doc.close()
    return rendered
```

- [ ] **Step 6: Run the tests and verify they pass**

Run:

```bash
cd backend
pytest tests/test_document.py -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/services backend/tests/test_document.py
git commit -m "feat: add local storage and document rendering"
```

---

## Task 4: OCR Provider And Upload Endpoint

**Files:**
- Create: `backend/app/schemas.py`
- Create: `backend/app/dependencies.py`
- Create: `backend/app/services/ocr.py`
- Create: `backend/app/routers/__init__.py`
- Create: `backend/app/routers/ocr.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/test_ocr_upload.py`

- [ ] **Step 1: Write failing upload API test**

Create `backend/tests/test_ocr_upload.py`:

```python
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


def test_upload_image_runs_ocr_and_returns_combined_markdown(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override

    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)

    client = TestClient(app)
    with image_path.open("rb") as handle:
        response = client.post(
            "/api/ocr/upload",
            files={"file": ("sample.png", handle, "image/png")},
        )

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
    response = client.post(
        "/api/ocr/upload",
        files={"file": ("notes.txt", b"text", "text/plain")},
    )

    app.dependency_overrides.clear()

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file format."
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
cd backend
pytest tests/test_ocr_upload.py -v
```

Expected: FAIL because API app, schemas, dependencies, and OCR services do not exist.

- [ ] **Step 3: Implement API schemas**

Create `backend/app/schemas.py`:

```python
from pydantic import BaseModel


class OCRPageResult(BaseModel):
    page_number: int
    image_url: str
    raw_ocr_text: str
    ocr_status: str


class OCRUploadResponse(BaseModel):
    temp_id: str
    original_filename: str
    file_type: str
    page_count: int
    ocr_provider: str
    pages: list[OCRPageResult]
    combined_markdown: str


class CleanupRequest(BaseModel):
    provider: str
    model_id: str
    input_text: str


class CleanupResponse(BaseModel):
    provider: str
    model_id: str
    output_text: str


class SaveRecordRequest(BaseModel):
    temp_id: str
    markdown_text: str
    cleanup_provider: str | None = None
    cleanup_model: str | None = None


class SaveRecordResponse(BaseModel):
    id: int
    status: str
    markdown_file_path: str
    txt_export_url: str


class RecordListItem(BaseModel):
    id: int
    original_filename: str
    file_type: str
    page_count: int
    ocr_provider: str
    cleanup_provider: str | None
    cleanup_model: str | None
    status: str
    created_at: str
    updated_at: str


class RecordDetail(BaseModel):
    id: int
    original_filename: str
    file_type: str
    page_count: int
    ocr_provider: str
    cleanup_provider: str | None
    cleanup_model: str | None
    status: str
    markdown_text: str
    pages: list[OCRPageResult]
    created_at: str
    updated_at: str
```

- [ ] **Step 4: Implement OCR provider**

Create `backend/app/services/ocr.py`:

```python
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class OCRProvider(ABC):
    @abstractmethod
    def recognize_page(self, image_path: Path) -> str:
        raise NotImplementedError


class PaddleOCRProvider(OCRProvider):
    def __init__(self, lang: str = "ch"):
        self.lang = lang
        self._reader: Any | None = None

    @property
    def reader(self) -> Any:
        if self._reader is None:
            from paddleocr import PaddleOCR

            self._reader = PaddleOCR(use_angle_cls=True, lang=self.lang)
        return self._reader

    def recognize_page(self, image_path: Path) -> str:
        result = self.reader.ocr(str(image_path), cls=True)
        lines: list[str] = []
        for block in result or []:
            for item in block or []:
                if len(item) >= 2 and item[1]:
                    lines.append(str(item[1][0]))
        return "\n".join(lines).strip()
```

- [ ] **Step 5: Implement dependencies**

Create `backend/app/dependencies.py`:

```python
from app.config import get_settings
from app.services.ocr import OCRProvider, PaddleOCRProvider
from app.services.storage import LocalStorage


def get_storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_root)


def get_ocr_provider() -> OCRProvider:
    settings = get_settings()
    return PaddleOCRProvider(lang=settings.paddleocr_lang)
```

- [ ] **Step 6: Implement upload router**

Create `backend/app/routers/__init__.py` as an empty file.

Create `backend/app/routers/ocr.py`:

```python
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from app.config import get_settings
from app.database import get_session
from app.dependencies import get_ocr_provider, get_storage
from app.models import UploadSession
from app.schemas import OCRPageResult, OCRUploadResponse
from app.services.document import convert_upload_to_pages
from app.services.markdown import build_markdown
from app.services.ocr import OCRProvider
from app.services.storage import LocalStorage


router = APIRouter(prefix="/api/ocr", tags=["ocr"])


def _file_type(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return "pdf"
    return "image"


@router.post("/upload", response_model=OCRUploadResponse)
async def upload_for_ocr(
    file: UploadFile = File(...),
    storage: LocalStorage = Depends(get_storage),
    ocr_provider: OCRProvider = Depends(get_ocr_provider),
    session: Session = Depends(get_session),
) -> OCRUploadResponse:
    settings = get_settings()
    original_filename = Path(file.filename or "upload").name
    extension = Path(original_filename).suffix.lower()
    if extension not in settings.supported_extensions:
        raise HTTPException(status_code=400, detail="Unsupported file format.")

    temp_id = storage.new_temp_id()
    content = await file.read()
    original_path = storage.save_original_bytes(temp_id, original_filename, content)
    file_type = _file_type(original_filename)
    rendered_pages = convert_upload_to_pages(original_path, file_type, storage.temp_pages_dir(temp_id))

    page_payloads: list[dict] = []
    response_pages: list[OCRPageResult] = []
    for page in rendered_pages:
        try:
            raw_text = ocr_provider.recognize_page(page.image_path)
            status = "completed"
        except Exception as exc:
            raw_text = str(exc)
            status = "failed"
        image_url = f"/api/files/tmp/{temp_id}/pages/{page.image_path.name}"
        page_payload = {
            "page_number": page.page_number,
            "image_path": str(page.image_path),
            "image_url": image_url,
            "raw_ocr_text": raw_text,
            "ocr_status": status,
        }
        page_payloads.append(page_payload)
        response_pages.append(OCRPageResult(**page_payload))

    combined_markdown = build_markdown(original_filename, page_payloads)
    manifest = {
        "temp_id": temp_id,
        "original_filename": original_filename,
        "file_type": file_type,
        "original_file_path": str(original_path),
        "ocr_provider": "paddleocr",
        "pages": page_payloads,
        "combined_markdown": combined_markdown,
    }
    manifest_path = storage.write_temp_manifest(temp_id, manifest)
    session.add(
        UploadSession(
            temp_id=temp_id,
            original_filename=original_filename,
            file_type=file_type,
            manifest_path=str(manifest_path),
        )
    )
    session.commit()

    return OCRUploadResponse(
        temp_id=temp_id,
        original_filename=original_filename,
        file_type=file_type,
        page_count=len(response_pages),
        ocr_provider="paddleocr",
        pages=response_pages,
        combined_markdown=combined_markdown,
    )
```

- [ ] **Step 7: Implement FastAPI app**

Create `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import ocr


app = FastAPI(title="Web OCR Local Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ocr.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 8: Run upload tests and verify they pass**

Run:

```bash
cd backend
pytest tests/test_ocr_upload.py -v
```

Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add backend/app/schemas.py backend/app/dependencies.py backend/app/services/ocr.py backend/app/routers backend/app/main.py backend/tests/test_ocr_upload.py
git commit -m "feat: add ocr upload endpoint"
```

---

## Task 5: File Serving, Record Save, History, And Export

**Files:**
- Create: `backend/app/routers/files.py`
- Create: `backend/app/routers/records.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_records.py`

- [ ] **Step 1: Write failing record API tests**

Create `backend/tests/test_records.py`:

```python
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


def _upload_sample(client: TestClient, tmp_path: Path) -> str:
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)
    with image_path.open("rb") as handle:
        response = client.post("/api/ocr/upload", files={"file": ("sample.png", handle, "image/png")})
    assert response.status_code == 200
    return response.json()["temp_id"]


def test_save_record_history_detail_and_export(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override

    client = TestClient(app)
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

    detail_response = client.get(f"/api/records/{record_id}")
    assert detail_response.status_code == 200
    assert detail_response.json()["markdown_text"] == "# sample.png\n\nedited text"
    assert detail_response.json()["pages"][0]["raw_ocr_text"] == "raw text"

    export_response = client.get(f"/api/records/{record_id}/export.txt")
    assert export_response.status_code == 200
    assert "edited text" in export_response.text

    app.dependency_overrides.clear()
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
cd backend
pytest tests/test_records.py -v
```

Expected: FAIL because records and files routers do not exist.

- [ ] **Step 3: Implement controlled file serving**

Create `backend/app/routers/files.py`:

```python
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.dependencies import get_storage
from app.services.storage import LocalStorage


router = APIRouter(prefix="/api/files", tags=["files"])


@router.get("/{requested_path:path}")
def serve_file(requested_path: str, storage: LocalStorage = Depends(get_storage)) -> FileResponse:
    root = storage.root.resolve()
    target = (root / requested_path).resolve()
    if not str(target).startswith(str(root)) or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(target)
```

- [ ] **Step 4: Implement records router**

Create `backend/app/routers/records.py`:

```python
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from app.database import get_session
from app.dependencies import get_storage
from app.models import OCRPage, OCRRecord, UploadSession, utc_now
from app.schemas import OCRPageResult, RecordDetail, RecordListItem, SaveRecordRequest, SaveRecordResponse
from app.services.storage import LocalStorage


router = APIRouter(prefix="/api/records", tags=["records"])


@router.post("", response_model=SaveRecordResponse)
def save_record(
    request: SaveRecordRequest,
    storage: LocalStorage = Depends(get_storage),
    session: Session = Depends(get_session),
) -> SaveRecordResponse:
    upload = session.exec(select(UploadSession).where(UploadSession.temp_id == request.temp_id)).first()
    if upload is None:
        raise HTTPException(status_code=404, detail="Upload session not found.")

    manifest = storage.read_temp_manifest(request.temp_id)
    record = OCRRecord(
        original_filename=manifest["original_filename"],
        file_type=manifest["file_type"],
        page_count=len(manifest["pages"]),
        ocr_provider=manifest["ocr_provider"],
        cleanup_provider=request.cleanup_provider,
        cleanup_model=request.cleanup_model,
        status="saved",
        original_file_path="",
        markdown_file_path="",
        txt_export_path="",
        markdown_text=request.markdown_text,
    )
    session.add(record)
    session.commit()
    session.refresh(record)

    original_dir, pages_dir = storage.promote_temp_files(request.temp_id, record.id)
    markdown_path, txt_path = storage.write_exports(record.id, request.markdown_text)

    record.original_file_path = str(original_dir)
    record.markdown_file_path = str(markdown_path)
    record.txt_export_path = str(txt_path)
    record.updated_at = utc_now()
    session.add(record)

    for page in manifest["pages"]:
        image_name = Path(page["image_path"]).name
        session.add(
            OCRPage(
                record_id=record.id,
                page_number=page["page_number"],
                image_path=str(pages_dir / image_name),
                raw_ocr_text=page["raw_ocr_text"],
                ocr_status=page["ocr_status"],
            )
        )

    session.commit()

    return SaveRecordResponse(
        id=record.id,
        status=record.status,
        markdown_file_path=record.markdown_file_path,
        txt_export_url=f"/api/records/{record.id}/export.txt",
    )


@router.get("", response_model=list[RecordListItem])
def list_records(session: Session = Depends(get_session)) -> list[RecordListItem]:
    records = session.exec(select(OCRRecord).order_by(OCRRecord.created_at.desc())).all()
    return [
        RecordListItem(
            id=record.id,
            original_filename=record.original_filename,
            file_type=record.file_type,
            page_count=record.page_count,
            ocr_provider=record.ocr_provider,
            cleanup_provider=record.cleanup_provider,
            cleanup_model=record.cleanup_model,
            status=record.status,
            created_at=record.created_at.isoformat(),
            updated_at=record.updated_at.isoformat(),
        )
        for record in records
    ]


@router.get("/{record_id}", response_model=RecordDetail)
def get_record(record_id: int, session: Session = Depends(get_session)) -> RecordDetail:
    record = session.get(OCRRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    pages = session.exec(select(OCRPage).where(OCRPage.record_id == record_id).order_by(OCRPage.page_number)).all()
    return RecordDetail(
        id=record.id,
        original_filename=record.original_filename,
        file_type=record.file_type,
        page_count=record.page_count,
        ocr_provider=record.ocr_provider,
        cleanup_provider=record.cleanup_provider,
        cleanup_model=record.cleanup_model,
        status=record.status,
        markdown_text=record.markdown_text,
        pages=[
            OCRPageResult(
                page_number=page.page_number,
                image_url=f"/api/files/pages/{record_id}/{Path(page.image_path).name}",
                raw_ocr_text=page.raw_ocr_text,
                ocr_status=page.ocr_status,
            )
            for page in pages
        ],
        created_at=record.created_at.isoformat(),
        updated_at=record.updated_at.isoformat(),
    )


@router.get("/{record_id}/export.txt")
def export_txt(record_id: int, session: Session = Depends(get_session)) -> FileResponse:
    record = session.get(OCRRecord, record_id)
    if record is None or not record.txt_export_path:
        raise HTTPException(status_code=404, detail="Record not found.")
    path = Path(record.txt_export_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Export file not found.")
    return FileResponse(path, media_type="text/plain", filename=f"{record.original_filename}.txt")
```

- [ ] **Step 5: Register routers in FastAPI app**

Modify `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import files, ocr, records


app = FastAPI(title="Web OCR Local Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ocr.router)
app.include_router(records.router)
app.include_router(files.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 6: Run record tests and verify they pass**

Run:

```bash
cd backend
pytest tests/test_records.py -v
```

Expected: PASS.

- [ ] **Step 7: Run all backend tests**

Run:

```bash
cd backend
pytest -v
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/app/routers/files.py backend/app/routers/records.py backend/app/main.py backend/tests/test_records.py
git commit -m "feat: add records history and exports"
```

---

## Task 6: LLM Cleanup Provider Endpoint

**Files:**
- Create: `backend/app/services/cleanup.py`
- Create: `backend/app/routers/cleanup.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_cleanup.py`

- [ ] **Step 1: Write failing cleanup tests**

Create `backend/tests/test_cleanup.py`:

```python
from fastapi.testclient import TestClient

from app.dependencies import get_cleanup_registry
from app.main import app
from app.services.cleanup import CleanupProvider, CleanupRegistry


class FakeCleanupProvider(CleanupProvider):
    def clean_text(self, input_text: str, model_id: str) -> str:
        return f"# Cleaned\n\n{input_text.strip()}"


class FailingCleanupProvider(CleanupProvider):
    def clean_text(self, input_text: str, model_id: str) -> str:
        raise RuntimeError("provider failed")


def test_cleanup_endpoint_returns_cleaned_text():
    registry = CleanupRegistry({"qwen": FakeCleanupProvider()})
    app.dependency_overrides[get_cleanup_registry] = lambda: registry

    client = TestClient(app)
    response = client.post(
        "/api/cleanup",
        json={"provider": "qwen", "model_id": "qwen-demo", "input_text": "raw text"},
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["output_text"] == "# Cleaned\n\nraw text"


def test_cleanup_failure_returns_502_without_replacement_text():
    registry = CleanupRegistry({"qwen": FailingCleanupProvider()})
    app.dependency_overrides[get_cleanup_registry] = lambda: registry

    client = TestClient(app)
    response = client.post(
        "/api/cleanup",
        json={"provider": "qwen", "model_id": "qwen-demo", "input_text": "raw text"},
    )

    app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json()["detail"] == "Cleanup provider qwen failed."
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
cd backend
pytest tests/test_cleanup.py -v
```

Expected: FAIL because cleanup services and router do not exist.

- [ ] **Step 3: Implement cleanup providers**

Create `backend/app/services/cleanup.py`:

```python
from abc import ABC, abstractmethod

import httpx


class CleanupProvider(ABC):
    @abstractmethod
    def clean_text(self, input_text: str, model_id: str) -> str:
        raise NotImplementedError


class CleanupRegistry:
    def __init__(self, providers: dict[str, CleanupProvider]):
        self.providers = providers

    def get(self, provider: str) -> CleanupProvider:
        if provider not in self.providers:
            raise KeyError(provider)
        return self.providers[provider]


class OpenAICompatibleCleanupProvider(CleanupProvider):
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def clean_text(self, input_text: str, model_id: str) -> str:
        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": model_id,
                "messages": [
                    {
                        "role": "system",
                        "content": "Clean and correct OCR text. Preserve meaning. Return Markdown only.",
                    },
                    {"role": "user", "content": input_text},
                ],
                "temperature": 0.1,
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


class GeminiCleanupProvider(CleanupProvider):
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def clean_text(self, input_text: str, model_id: str) -> str:
        response = httpx.post(
            f"{self.base_url}/models/{model_id}:generateContent",
            params={"key": self.api_key},
            json={
                "contents": [
                    {
                        "parts": [
                            {
                                "text": (
                                    "Clean and correct this OCR text. Preserve meaning. "
                                    "Return Markdown only.\n\n"
                                    f"{input_text}"
                                )
                            }
                        ]
                    }
                ]
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
```

- [ ] **Step 4: Add cleanup dependency registry**

Modify `backend/app/dependencies.py`:

```python
from app.config import get_settings
from app.services.cleanup import CleanupRegistry, GeminiCleanupProvider, OpenAICompatibleCleanupProvider
from app.services.ocr import OCRProvider, PaddleOCRProvider
from app.services.storage import LocalStorage


def get_storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_root)


def get_ocr_provider() -> OCRProvider:
    settings = get_settings()
    return PaddleOCRProvider(lang=settings.paddleocr_lang)


def get_cleanup_registry() -> CleanupRegistry:
    settings = get_settings()
    providers = {}
    if settings.gemini_api_key and settings.gemini_base_url:
        providers["gemini"] = GeminiCleanupProvider(settings.gemini_api_key, settings.gemini_base_url)
    if settings.kimi_api_key and settings.kimi_base_url:
        providers["kimi"] = OpenAICompatibleCleanupProvider(settings.kimi_api_key, settings.kimi_base_url)
    if settings.glm_api_key and settings.glm_base_url:
        providers["glm"] = OpenAICompatibleCleanupProvider(settings.glm_api_key, settings.glm_base_url)
    if settings.qwen_api_key and settings.qwen_base_url:
        providers["qwen"] = OpenAICompatibleCleanupProvider(settings.qwen_api_key, settings.qwen_base_url)
    return CleanupRegistry(providers)
```

- [ ] **Step 5: Implement cleanup router**

Create `backend/app/routers/cleanup.py`:

```python
from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_cleanup_registry
from app.schemas import CleanupRequest, CleanupResponse
from app.services.cleanup import CleanupRegistry


router = APIRouter(prefix="/api/cleanup", tags=["cleanup"])


@router.post("", response_model=CleanupResponse)
def cleanup_text(
    request: CleanupRequest,
    registry: CleanupRegistry = Depends(get_cleanup_registry),
) -> CleanupResponse:
    try:
        provider = registry.get(request.provider)
    except KeyError:
        raise HTTPException(status_code=400, detail=f"Cleanup provider {request.provider} is not configured.")

    try:
        output_text = provider.clean_text(request.input_text, request.model_id)
    except Exception:
        raise HTTPException(status_code=502, detail=f"Cleanup provider {request.provider} failed.")

    return CleanupResponse(provider=request.provider, model_id=request.model_id, output_text=output_text)
```

- [ ] **Step 6: Register cleanup router**

Modify `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import cleanup, files, ocr, records


app = FastAPI(title="Web OCR Local Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ocr.router)
app.include_router(records.router)
app.include_router(files.router)
app.include_router(cleanup.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 7: Run cleanup tests**

Run:

```bash
cd backend
pytest tests/test_cleanup.py -v
```

Expected: PASS.

- [ ] **Step 8: Run all backend tests**

Run:

```bash
cd backend
pytest -v
```

Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add backend/app/services/cleanup.py backend/app/dependencies.py backend/app/routers/cleanup.py backend/app/main.py backend/tests/test_cleanup.py
git commit -m "feat: add llm cleanup endpoint"
```

---

## Task 7: Frontend Scaffold And Typed API Client

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/types.ts`
- Create: `frontend/src/api.ts`
- Create: `frontend/src/test/setup.ts`
- Create: `frontend/src/__tests__/api.test.ts`

- [ ] **Step 1: Write failing API client test**

Create `frontend/src/__tests__/api.test.ts`:

```ts
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanupText, listRecords } from "../api";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("api client", () => {
  it("lists records from backend", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify([{ id: 1, original_filename: "sample.pdf" }]), { status: 200 })
    );

    const records = await listRecords();

    expect(records[0].original_filename).toBe("sample.pdf");
    expect(fetch).toHaveBeenCalledWith("/api/records");
  });

  it("throws backend detail on cleanup failure", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Cleanup provider qwen failed." }), { status: 502 })
    );

    await expect(cleanupText({ provider: "qwen", model_id: "demo", input_text: "raw" })).rejects.toThrow(
      "Cleanup provider qwen failed."
    );
  });
});
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd frontend
npm test -- --run src/__tests__/api.test.ts
```

Expected: FAIL because the frontend project does not exist.

- [ ] **Step 3: Create frontend package files**

Create `frontend/package.json`:

```json
{
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "test": "vitest",
    "preview": "vite preview"
  },
  "dependencies": {
    "@vitejs/plugin-react": "latest",
    "vite": "latest",
    "typescript": "latest",
    "react": "latest",
    "react-dom": "latest",
    "lucide-react": "latest"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "latest",
    "@testing-library/react": "latest",
    "@testing-library/user-event": "latest",
    "jsdom": "latest",
    "vitest": "latest"
  }
}
```

Create `frontend/index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Web OCR</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

Create `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["DOM", "DOM.Iterable", "ES2020"],
    "allowJs": false,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true,
    "strict": true,
    "forceConsistentCasingInFileNames": true,
    "module": "ESNext",
    "moduleResolution": "Node",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx"
  },
  "include": ["src"],
  "references": []
}
```

Create `frontend/vite.config.ts`:

```ts
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000"
    }
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts"
  }
});
```

- [ ] **Step 4: Create typed API client**

Create `frontend/src/types.ts`:

```ts
export type OcrPage = {
  page_number: number;
  image_url: string;
  raw_ocr_text: string;
  ocr_status: string;
};

export type UploadResult = {
  temp_id: string;
  original_filename: string;
  file_type: string;
  page_count: number;
  ocr_provider: string;
  pages: OcrPage[];
  combined_markdown: string;
};

export type CleanupRequest = {
  provider: string;
  model_id: string;
  input_text: string;
};

export type CleanupResponse = {
  provider: string;
  model_id: string;
  output_text: string;
};

export type SaveRecordRequest = {
  temp_id: string;
  markdown_text: string;
  cleanup_provider?: string | null;
  cleanup_model?: string | null;
};

export type SaveRecordResponse = {
  id: number;
  status: string;
  markdown_file_path: string;
  txt_export_url: string;
};

export type RecordListItem = {
  id: number;
  original_filename: string;
  file_type: string;
  page_count: number;
  ocr_provider: string;
  cleanup_provider: string | null;
  cleanup_model: string | null;
  status: string;
  created_at: string;
  updated_at: string;
};

export type RecordDetail = RecordListItem & {
  markdown_text: string;
  pages: OcrPage[];
};
```

Create `frontend/src/api.ts`:

```ts
import type {
  CleanupRequest,
  CleanupResponse,
  RecordDetail,
  RecordListItem,
  SaveRecordRequest,
  SaveRecordResponse,
  UploadResult
} from "./types";

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = response.statusText;
    try {
      const data = await response.json();
      message = data.detail || message;
    } catch {
      message = response.statusText;
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export async function uploadForOcr(file: File): Promise<UploadResult> {
  const formData = new FormData();
  formData.append("file", file);
  return parseResponse<UploadResult>(await fetch("/api/ocr/upload", { method: "POST", body: formData }));
}

export async function cleanupText(request: CleanupRequest): Promise<CleanupResponse> {
  return parseResponse<CleanupResponse>(
    await fetch("/api/cleanup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request)
    })
  );
}

export async function saveRecord(request: SaveRecordRequest): Promise<SaveRecordResponse> {
  return parseResponse<SaveRecordResponse>(
    await fetch("/api/records", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request)
    })
  );
}

export async function listRecords(): Promise<RecordListItem[]> {
  return parseResponse<RecordListItem[]>(await fetch("/api/records"));
}

export async function getRecord(id: number): Promise<RecordDetail> {
  return parseResponse<RecordDetail>(await fetch(`/api/records/${id}`));
}
```

Create `frontend/src/test/setup.ts`:

```ts
import "@testing-library/jest-dom/vitest";
```

Create `frontend/src/main.tsx`:

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

- [ ] **Step 5: Run API client test**

Run:

```bash
cd frontend
npm install
npm test -- --run src/__tests__/api.test.ts
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add frontend
git commit -m "feat: add frontend scaffold and api client"
```

---

## Task 8: OCR Workbench UI

**Files:**
- Create: `frontend/src/components/PagePreview.tsx`
- Create: `frontend/src/components/TextPanel.tsx`
- Create: `frontend/src/components/CleanupControls.tsx`
- Create: `frontend/src/components/OcrWorkbench.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles.css`
- Create: `frontend/src/__tests__/OcrWorkbench.test.tsx`

- [ ] **Step 1: Write failing workbench test**

Create `frontend/src/__tests__/OcrWorkbench.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { OcrWorkbench } from "../components/OcrWorkbench";

const uploadResult = {
  temp_id: "temp-1",
  original_filename: "sample.pdf",
  file_type: "pdf",
  page_count: 2,
  ocr_provider: "paddleocr",
  combined_markdown: "# sample.pdf\n\n## Page 1\n\nraw",
  pages: [
    { page_number: 1, image_url: "/api/files/page-001.png", raw_ocr_text: "one", ocr_status: "completed" },
    { page_number: 2, image_url: "/api/files/page-002.png", raw_ocr_text: "two", ocr_status: "completed" }
  ]
};

describe("OcrWorkbench", () => {
  it("uploads, edits, cleans, and saves markdown", async () => {
    const user = userEvent.setup();
    const uploadForOcr = vi.fn().mockResolvedValue(uploadResult);
    const cleanupText = vi.fn().mockResolvedValue({ provider: "qwen", model_id: "qwen-demo", output_text: "# cleaned" });
    const saveRecord = vi.fn().mockResolvedValue({ id: 1, status: "saved", markdown_file_path: "final.md", txt_export_url: "/api/records/1/export.txt" });

    render(<OcrWorkbench uploadForOcr={uploadForOcr} cleanupText={cleanupText} saveRecord={saveRecord} />);

    const file = new File(["content"], "sample.pdf", { type: "application/pdf" });
    await user.upload(screen.getByLabelText("Upload image or PDF"), file);

    expect(await screen.findByText("sample.pdf")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "OCR Markdown text" })).toHaveValue(uploadResult.combined_markdown);

    await user.clear(screen.getByRole("textbox", { name: "OCR Markdown text" }));
    await user.type(screen.getByRole("textbox", { name: "OCR Markdown text" }), "edited");
    await user.click(screen.getByRole("button", { name: "Clean and correct" }));
    expect(screen.getByRole("textbox", { name: "OCR Markdown text" })).toHaveValue("# cleaned");

    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(saveRecord).toHaveBeenCalledWith({
      temp_id: "temp-1",
      markdown_text: "# cleaned",
      cleanup_provider: "qwen",
      cleanup_model: "qwen-demo"
    });
    expect(await screen.findByText("Saved record #1")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
cd frontend
npm test -- --run src/__tests__/OcrWorkbench.test.tsx
```

Expected: FAIL because the workbench components do not exist.

- [ ] **Step 3: Implement page preview component**

Create `frontend/src/components/PagePreview.tsx`:

```tsx
import type { OcrPage } from "../types";

type Props = {
  pages: OcrPage[];
  currentPageIndex: number;
  onPageChange: (index: number) => void;
};

export function PagePreview({ pages, currentPageIndex, onPageChange }: Props) {
  const page = pages[currentPageIndex];
  if (!page) {
    return <section className="preview-panel">No page selected</section>;
  }

  return (
    <section className="preview-panel" aria-label="Page preview">
      <div className="preview-toolbar">
        <button onClick={() => onPageChange(Math.max(0, currentPageIndex - 1))} disabled={currentPageIndex === 0}>
          Previous
        </button>
        <span>
          Page {page.page_number} of {pages.length}
        </span>
        <button
          onClick={() => onPageChange(Math.min(pages.length - 1, currentPageIndex + 1))}
          disabled={currentPageIndex >= pages.length - 1}
        >
          Next
        </button>
      </div>
      <img src={page.image_url} alt={`Page ${page.page_number}`} />
    </section>
  );
}
```

- [ ] **Step 4: Implement text and cleanup components**

Create `frontend/src/components/TextPanel.tsx`:

```tsx
type Props = {
  value: string;
  onChange: (value: string) => void;
};

export function TextPanel({ value, onChange }: Props) {
  return (
    <label className="text-panel">
      <span>OCR Markdown text</span>
      <textarea
        aria-label="OCR Markdown text"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        spellCheck={false}
      />
    </label>
  );
}
```

Create `frontend/src/components/CleanupControls.tsx`:

```tsx
type Props = {
  provider: string;
  modelId: string;
  onProviderChange: (provider: string) => void;
  onModelIdChange: (modelId: string) => void;
  onClean: () => void;
  disabled: boolean;
};

export function CleanupControls({
  provider,
  modelId,
  onProviderChange,
  onModelIdChange,
  onClean,
  disabled
}: Props) {
  return (
    <div className="cleanup-controls">
      <label>
        Model provider
        <select value={provider} onChange={(event) => onProviderChange(event.target.value)}>
          <option value="gemini">Gemini</option>
          <option value="kimi">Kimi</option>
          <option value="glm">GLM</option>
          <option value="qwen">Qwen</option>
        </select>
      </label>
      <label>
        Model ID
        <input value={modelId} onChange={(event) => onModelIdChange(event.target.value)} />
      </label>
      <button onClick={onClean} disabled={disabled}>
        Clean and correct
      </button>
    </div>
  );
}
```

- [ ] **Step 5: Implement workbench**

Create `frontend/src/components/OcrWorkbench.tsx`:

```tsx
import { useState } from "react";
import { cleanupText as defaultCleanupText, saveRecord as defaultSaveRecord, uploadForOcr as defaultUploadForOcr } from "../api";
import type { CleanupRequest, CleanupResponse, SaveRecordRequest, SaveRecordResponse, UploadResult } from "../types";
import { CleanupControls } from "./CleanupControls";
import { PagePreview } from "./PagePreview";
import { TextPanel } from "./TextPanel";

type Props = {
  uploadForOcr?: (file: File) => Promise<UploadResult>;
  cleanupText?: (request: CleanupRequest) => Promise<CleanupResponse>;
  saveRecord?: (request: SaveRecordRequest) => Promise<SaveRecordResponse>;
};

export function OcrWorkbench({
  uploadForOcr = defaultUploadForOcr,
  cleanupText = defaultCleanupText,
  saveRecord = defaultSaveRecord
}: Props) {
  const [result, setResult] = useState<UploadResult | null>(null);
  const [markdown, setMarkdown] = useState("");
  const [pageIndex, setPageIndex] = useState(0);
  const [provider, setProvider] = useState("qwen");
  const [modelId, setModelId] = useState("qwen-demo");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleFile(file: File) {
    setBusy(true);
    setMessage("Processing...");
    try {
      const uploaded = await uploadForOcr(file);
      setResult(uploaded);
      setMarkdown(uploaded.combined_markdown);
      setPageIndex(0);
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Upload or processing failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleClean() {
    setBusy(true);
    setMessage("Cleaning...");
    try {
      const response = await cleanupText({ provider, model_id: modelId, input_text: markdown });
      setMarkdown(response.output_text);
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Cleanup failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSave() {
    if (!result) return;
    setBusy(true);
    setMessage("Saving...");
    try {
      const saved = await saveRecord({
        temp_id: result.temp_id,
        markdown_text: markdown,
        cleanup_provider: provider,
        cleanup_model: modelId
      });
      setMessage(`Saved record #${saved.id}`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Save failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCopy() {
    await navigator.clipboard.writeText(markdown);
    setMessage("Copied");
  }

  return (
    <main className="workbench">
      <header className="toolbar">
        <label className="upload-button">
          Upload image or PDF
          <input
            aria-label="Upload image or PDF"
            type="file"
            accept=".png,.jpg,.jpeg,.webp,.pdf"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void handleFile(file);
            }}
          />
        </label>
        {result && <strong>{result.original_filename}</strong>}
      </header>

      <section className="workspace">
        <PagePreview pages={result?.pages ?? []} currentPageIndex={pageIndex} onPageChange={setPageIndex} />
        <section className="editor-panel">
          <CleanupControls
            provider={provider}
            modelId={modelId}
            onProviderChange={setProvider}
            onModelIdChange={setModelId}
            onClean={handleClean}
            disabled={!markdown || busy}
          />
          <TextPanel value={markdown} onChange={setMarkdown} />
          <div className="actions">
            <button onClick={handleCopy} disabled={!markdown}>
              Copy
            </button>
            <button onClick={handleSave} disabled={!result || busy}>
              Save
            </button>
          </div>
        </section>
      </section>
      {message && <p role="status">{message}</p>}
    </main>
  );
}
```

- [ ] **Step 6: Implement app and styles**

Create `frontend/src/App.tsx`:

```tsx
import { OcrWorkbench } from "./components/OcrWorkbench";

export function App() {
  return (
    <div className="app-shell">
      <OcrWorkbench />
    </div>
  );
}
```

Create `frontend/src/styles.css`:

```css
* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: #f7f8fa;
  color: #1f2933;
}

button,
input,
select,
textarea {
  font: inherit;
}

.app-shell {
  min-height: 100vh;
}

.app-nav,
.toolbar,
.preview-toolbar,
.cleanup-controls,
.actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.app-nav {
  padding: 16px 24px;
  border-bottom: 1px solid #d8dee8;
  background: #ffffff;
}

.workbench {
  padding: 20px 24px;
}

.toolbar {
  margin-bottom: 16px;
}

.upload-button input {
  display: block;
  margin-top: 6px;
}

.workspace {
  display: grid;
  grid-template-columns: minmax(280px, 1fr) minmax(320px, 1fr);
  gap: 20px;
}

.preview-panel,
.editor-panel,
.history-page {
  background: #ffffff;
  border: 1px solid #d8dee8;
  border-radius: 8px;
  padding: 14px;
}

.preview-panel img {
  display: block;
  width: 100%;
  max-height: 72vh;
  object-fit: contain;
  margin-top: 12px;
  background: #eef2f7;
}

.text-panel {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.text-panel textarea {
  width: 100%;
  min-height: 58vh;
  resize: vertical;
  border: 1px solid #c7d0dd;
  border-radius: 8px;
  padding: 12px;
}

.cleanup-controls {
  flex-wrap: wrap;
}

.history-table {
  width: 100%;
  border-collapse: collapse;
}

.history-table th,
.history-table td {
  border-bottom: 1px solid #e3e8ef;
  padding: 10px;
  text-align: left;
}

@media (max-width: 860px) {
  .workspace {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 7: Run the workbench test**

Run:

```bash
cd frontend
npm test -- --run src/__tests__/OcrWorkbench.test.tsx
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/App.tsx frontend/src/styles.css frontend/src/components frontend/src/__tests__/OcrWorkbench.test.tsx
git commit -m "feat: add ocr workbench ui"
```

---

## Task 9: History UI

**Files:**
- Create: `frontend/src/components/HistoryPage.tsx`
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/__tests__/HistoryPage.test.tsx`
- Create: `frontend/src/__tests__/App.test.tsx`

- [ ] **Step 1: Write failing history test**

Create `frontend/src/__tests__/HistoryPage.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { HistoryPage } from "../components/HistoryPage";

describe("HistoryPage", () => {
  it("lists records and opens detail", async () => {
    const listRecords = vi.fn().mockResolvedValue([
      {
        id: 1,
        original_filename: "sample.pdf",
        file_type: "pdf",
        page_count: 2,
        ocr_provider: "paddleocr",
        cleanup_provider: "qwen",
        cleanup_model: "qwen-demo",
        status: "saved",
        created_at: "2026-06-04T00:00:00Z",
        updated_at: "2026-06-04T00:00:00Z"
      }
    ]);
    const getRecord = vi.fn().mockResolvedValue({
      id: 1,
      original_filename: "sample.pdf",
      file_type: "pdf",
      page_count: 2,
      ocr_provider: "paddleocr",
      cleanup_provider: "qwen",
      cleanup_model: "qwen-demo",
      status: "saved",
      created_at: "2026-06-04T00:00:00Z",
      updated_at: "2026-06-04T00:00:00Z",
      markdown_text: "# sample.pdf\n\nsaved",
      pages: [{ page_number: 1, image_url: "/api/files/page-001.png", raw_ocr_text: "raw", ocr_status: "completed" }]
    });

    render(<HistoryPage listRecords={listRecords} getRecord={getRecord} />);

    await userEvent.click(await screen.findByRole("button", { name: "sample.pdf" }));

    expect(await screen.findByText("# sample.pdf")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Export txt" })).toHaveAttribute("href", "/api/records/1/export.txt");
  });
});
```

Create `frontend/src/__tests__/App.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../App";

describe("App", () => {
  it("switches between workbench and history views", async () => {
    render(<App />);

    expect(screen.getByText("OCR Workbench")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "History" }));
    expect(screen.getByText("Saved OCR records")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
cd frontend
npm test -- --run src/__tests__/HistoryPage.test.tsx src/__tests__/App.test.tsx
```

Expected: FAIL because `HistoryPage` is not implemented.

- [ ] **Step 3: Implement history page**

Create `frontend/src/components/HistoryPage.tsx`:

```tsx
import { useEffect, useState } from "react";
import { getRecord as defaultGetRecord, listRecords as defaultListRecords } from "../api";
import type { RecordDetail, RecordListItem } from "../types";

type Props = {
  listRecords?: () => Promise<RecordListItem[]>;
  getRecord?: (id: number) => Promise<RecordDetail>;
};

export function HistoryPage({ listRecords = defaultListRecords, getRecord = defaultGetRecord }: Props) {
  const [records, setRecords] = useState<RecordListItem[]>([]);
  const [detail, setDetail] = useState<RecordDetail | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    listRecords()
      .then(setRecords)
      .catch((error) => setMessage(error instanceof Error ? error.message : "Failed to load records."));
  }, [listRecords]);

  async function openRecord(id: number) {
    setMessage("");
    try {
      setDetail(await getRecord(id));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Failed to open record.");
    }
  }

  return (
    <main className="history-page">
      <h1>Saved OCR records</h1>
      {message && <p role="status">{message}</p>}
      <table className="history-table">
        <thead>
          <tr>
            <th>File</th>
            <th>Type</th>
            <th>Pages</th>
            <th>OCR</th>
            <th>Cleanup</th>
            <th>Updated</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <tr key={record.id}>
              <td>
                <button onClick={() => void openRecord(record.id)}>{record.original_filename}</button>
              </td>
              <td>{record.file_type}</td>
              <td>{record.page_count}</td>
              <td>{record.ocr_provider}</td>
              <td>{record.cleanup_provider ? `${record.cleanup_provider}/${record.cleanup_model}` : "none"}</td>
              <td>{record.updated_at}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {detail && (
        <section className="record-detail">
          <h2>{detail.original_filename}</h2>
          <a href={`/api/records/${detail.id}/export.txt`}>Export txt</a>
          <pre>{detail.markdown_text}</pre>
          <div className="detail-pages">
            {detail.pages.map((page) => (
              <img key={page.page_number} src={page.image_url} alt={`Page ${page.page_number}`} />
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
```

- [ ] **Step 4: Wire history navigation into the app**

Modify `frontend/src/App.tsx`:

```tsx
import { useState } from "react";
import { HistoryPage } from "./components/HistoryPage";
import { OcrWorkbench } from "./components/OcrWorkbench";

export function App() {
  const [view, setView] = useState<"workbench" | "history">("workbench");

  return (
    <div className="app-shell">
      <nav className="app-nav">
        <button onClick={() => setView("workbench")} aria-current={view === "workbench"}>
          OCR Workbench
        </button>
        <button onClick={() => setView("history")} aria-current={view === "history"}>
          History
        </button>
      </nav>
      {view === "workbench" ? <OcrWorkbench /> : <HistoryPage />}
    </div>
  );
}
```

- [ ] **Step 5: Run history tests**

Run:

```bash
cd frontend
npm test -- --run src/__tests__/HistoryPage.test.tsx src/__tests__/App.test.tsx
```

Expected: PASS.

- [ ] **Step 6: Run all frontend tests**

Run:

```bash
cd frontend
npm test -- --run
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/HistoryPage.tsx frontend/src/App.tsx frontend/src/__tests__/HistoryPage.test.tsx frontend/src/__tests__/App.test.tsx
git commit -m "feat: add ocr history ui"
```

---

## Task 10: Documentation And End-To-End Local Verification

**Files:**
- Create: `README.md`
- Modify: `backend/tests/test_ocr_upload.py`
- Modify: `frontend/src/__tests__/OcrWorkbench.test.tsx`

- [ ] **Step 1: Add backend regression test for no file-size limit**

Modify `backend/tests/test_ocr_upload.py` by adding:

```python
def test_app_does_not_reject_upload_by_size_setting(tmp_path: Path, sqlite_session_override):
    storage = LocalStorage(tmp_path / "storage")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ocr_provider] = lambda: FakeOCRProvider()
    app.dependency_overrides[get_session] = sqlite_session_override

    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), color="white").save(image_path)

    client = TestClient(app)
    with image_path.open("rb") as handle:
        response = client.post("/api/ocr/upload", files={"file": ("sample.png", handle, "image/png")})

    app.dependency_overrides.clear()

    assert response.status_code == 200
```

- [ ] **Step 2: Add frontend regression test for cleanup failure preserving text**

Modify `frontend/src/__tests__/OcrWorkbench.test.tsx` by adding:

```tsx
it("keeps current text when cleanup fails", async () => {
  const user = userEvent.setup();
  const uploadForOcr = vi.fn().mockResolvedValue(uploadResult);
  const cleanupText = vi.fn().mockRejectedValue(new Error("Cleanup provider qwen failed."));
  const saveRecord = vi.fn();

  render(<OcrWorkbench uploadForOcr={uploadForOcr} cleanupText={cleanupText} saveRecord={saveRecord} />);

  const file = new File(["content"], "sample.pdf", { type: "application/pdf" });
  await user.upload(screen.getByLabelText("Upload image or PDF"), file);
  await user.clear(await screen.findByRole("textbox", { name: "OCR Markdown text" }));
  await user.type(screen.getByRole("textbox", { name: "OCR Markdown text" }), "keep me");
  await user.click(screen.getByRole("button", { name: "Clean and correct" }));

  expect(screen.getByRole("textbox", { name: "OCR Markdown text" })).toHaveValue("keep me");
  expect(await screen.findByText("Cleanup provider qwen failed.")).toBeInTheDocument();
});
```

- [ ] **Step 3: Write README**

Create `README.md`:

```markdown
# Web OCR Local Demo

Local browser-based OCR demo with FastAPI, React/Vite, SQLite, local file storage, PaddleOCR, and optional LLM cleanup.

## Version 1 Scope

- Upload images and PDFs.
- Render PDFs into page images.
- Run local PaddleOCR page by page.
- Show page image on the left and editable Markdown text on the right.
- Save final Markdown to SQLite and `storage/exports/<record_id>/final.md`.
- Export saved content as `.txt`.
- View saved records in history.
- Trigger optional cleanup with configured Gemini, Kimi, GLM, or Qwen providers.
- No login.
- No application-level upload file size limit.

## Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Tests

```bash
cd backend
pytest -v
```

```bash
cd frontend
npm test -- --run
npm run build
```

## Storage

Runtime files are written under `storage/`:

```text
storage/
  tmp/
  originals/
  pages/
  exports/
```

The primary saved artifact is `final.md`. The `.txt` export is generated from Markdown.
```

- [ ] **Step 4: Run all automated verification**

Run:

```bash
cd backend
pytest -v
```

Expected: PASS.

Run:

```bash
cd frontend
npm test -- --run
npm run build
```

Expected: PASS.

- [ ] **Step 5: Run local smoke test**

Terminal 1:

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2:

```bash
cd frontend
npm run dev
```

Browser check:

```text
Open http://localhost:5173
Upload a small PNG
Confirm preview appears
Confirm editable Markdown appears
Click Save
Open History
Open saved record
Click Export txt
```

Expected: all steps work. PaddleOCR model downloads may make the first OCR request slow.

- [ ] **Step 6: Commit**

```bash
git add README.md backend/tests/test_ocr_upload.py frontend/src/__tests__/OcrWorkbench.test.tsx
git commit -m "docs: add local demo setup and regressions"
```

---

## Self-Review Checklist

- Spec coverage:
  - Upload images and PDFs: Tasks 3, 4, 10.
  - Left page preview and right editable text: Task 8.
  - Save final Markdown to SQLite and local file: Tasks 2, 3, 5.
  - Copy and export `.txt`: Tasks 5, 8, 9.
  - History page: Tasks 5, 9.
  - PaddleOCR first and MinerU reserved by interface: Task 4.
  - User-triggered LLM cleanup with Gemini/Kimi/GLM/Qwen: Task 6.
  - No login: no task creates authentication.
  - No application-level upload file size limit: Tasks 1, 10.
- Placeholder scan:
  - This plan contains no unresolved marker text or unspecified implementation sections.
- Type consistency:
  - Backend schemas use snake_case to match FastAPI JSON.
  - Frontend types match API schemas.
  - `temp_id`, `markdown_text`, `cleanup_provider`, and `cleanup_model` are consistent across upload, save, and UI code.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-06-04-web-ocr-local-demo.md`. Two execution options:

**1. Subagent-Driven (recommended)** - dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** - execute tasks in this session using executing-plans, batch execution with checkpoints.

Choose one approach before implementation starts.
