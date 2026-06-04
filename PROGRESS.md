# Web OCR Progress

## Current Status

Branch: `codex/web-ocr-local-demo`

Project root:

```text
/Users/longqiuxue/Documents/Web OCR
```

The project will continue in this directory. Runtime data will later be written under `storage/` and `data/`, both ignored by Git.

## Completed

### Planning

- PRD written: `docs/superpowers/specs/2026-06-04-web-ocr-prd-design.md`
- Implementation plan written: `docs/superpowers/plans/2026-06-04-web-ocr-local-demo.md`

### Task 1: Repository Skeleton And Backend Settings

Completed and reviewed.

Key files:

- `.gitignore`
- `.env.example`
- `pytest.ini`
- `backend/requirements.txt`
- `backend/app/config.py`
- `backend/tests/test_config.py`

Notes:

- `max_upload_bytes` defaults to `None`, preserving no application-level upload size limit.
- `STORAGE_ROOT` and SQLite relative paths are resolved against the project root.
- `paddlepaddle==2.6.2` is explicitly listed because PaddleOCR does not install it automatically.
- Local Python is currently 3.9.6, so backend code avoids runtime-sensitive PEP 604 annotations where libraries evaluate them.

### Task 2: Database Models And Session Management

Completed and reviewed.

Key files:

- `backend/app/database.py`
- `backend/app/models.py`
- `backend/tests/conftest.py`
- `backend/tests/test_storage.py`

Notes:

- SQLite foreign keys are explicitly enabled.
- `UploadSession`, `OCRRecord`, `OCRPage`, and `CleanupRun` tables are in place.
- Test fixtures create schema with models imported.

### Task 3: Storage, Markdown, And Document Rendering

Implementation completed and spec review passed. A quality review found issues, which were fixed before this progress checkpoint:

- Image inputs are converted to real PNG page files instead of copied with a `.png` suffix.
- `promote_temp_files()` validates all temp source directories before replacing targets to avoid partial promotion.

Key files:

- `backend/app/services/storage.py`
- `backend/app/services/markdown.py`
- `backend/app/services/document.py`
- `backend/tests/test_document.py`

Current verification:

```bash
.venv/bin/python -m pytest backend/tests/test_config.py backend/tests/test_storage.py backend/tests/test_document.py -q
```

Result:

```text
17 passed, 5 PyMuPDF/SWIG deprecation warnings
```

Remaining Task 3 action:

- Run one final code-quality review or local review pass before marking Task 3 fully complete.

## Not Started

### Task 4: OCR Provider And Upload Endpoint

Planned files:

- `backend/app/schemas.py`
- `backend/app/dependencies.py`
- `backend/app/services/ocr.py`
- `backend/app/routers/__init__.py`
- `backend/app/routers/ocr.py`
- `backend/app/main.py`
- `backend/tests/test_ocr_upload.py`

Goal:

- Add PaddleOCR provider abstraction.
- Add upload endpoint that saves original files, renders pages, runs OCR, writes temp manifest, and returns combined Markdown.

### Task 5: File Serving, Records, History, And Export

Goal:

- Add controlled file serving.
- Save final Markdown records.
- Promote temp files into permanent local storage.
- List history, load detail, and export `.txt`.

### Task 6: LLM Cleanup Endpoint

Goal:

- Add user-triggered cleanup provider registry.
- Support configured Gemini, Kimi, GLM, and Qwen providers.
- Ensure cleanup failures do not overwrite user text.

### Task 7: Frontend Scaffold And Typed API Client

Goal:

- Create React/Vite/TypeScript frontend.
- Add typed API client and tests.

### Task 8: OCR Workbench UI

Goal:

- Upload files.
- Show left page preview.
- Show right editable Markdown text.
- Support cleanup, save, copy, and export links.

### Task 9: History UI

Goal:

- List saved records.
- Open details.
- Show page images and Markdown text.
- Export `.txt`.

### Task 10: Documentation And End-To-End Local Verification

Goal:

- Add README.
- Add final regressions.
- Run backend tests, frontend tests/build, and local browser smoke test.

## Important Implementation Notes

- Use `.venv/bin/python` for backend tests. Plain `python3` is the system Python and may not have dependencies installed.
- Full `pip install -r backend/requirements.txt` was interrupted once because PaddleOCR dependencies were slow. Installed so far in `.venv` include the dependencies needed for completed tasks: `pytest`, `pydantic-settings`, `sqlmodel`, `pymupdf`, and `pillow`.
- Before implementing Task 4, verify PaddleOCR runtime dependencies. If full requirements install is slow, install only what Task 4 needs and keep progress documented.
- Continue committing after each completed task or meaningful fix.
- If work is interrupted, first run:

```bash
git status --short
.venv/bin/python -m pytest backend/tests/test_config.py backend/tests/test_storage.py backend/tests/test_document.py -q
```

## Latest Commits

```text
e481dea fix: prevent partial storage promotion
f80f0ed fix: harden document storage handling
be34f6c fix: align storage service contract
7e20b15 feat: add local storage and document rendering
c8ce22a fix: enforce sqlite foreign keys
c4286f0 fix: index record relation fields
ea4db37 feat: add sqlite data models
415e18d chore: resolve configured paths from project root
7581de5 chore: harden backend settings setup
fd8da63 chore: add backend settings skeleton
d6afd7b docs: add web ocr prd and implementation plan
```
