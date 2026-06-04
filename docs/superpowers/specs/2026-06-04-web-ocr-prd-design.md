# Web OCR Local Demo PRD Design

## 1. Product Goal

Build a locally deployed Web OCR demo that runs on macOS during development and can later move to a Linux server. Users access the app through a browser, upload images or PDFs, compare page previews with OCR text, edit the recognized text, save the final result as Markdown, export text, and review previous OCR records.

Version 1 focuses on a complete local workflow:

- Browser-based OCR workbench.
- FastAPI backend service.
- Local file storage.
- SQLite database.
- PaddleOCR as the first OCR engine.
- A provider interface reserved for MinerU.
- Optional user-triggered LLM cleanup and correction.
- Local shared history without login.

## 2. Users And Scope

### Target User

The first user is a single local operator running the demo on a Mac. The user wants to process images and PDFs through a website-like interface without building a multi-user production system yet.

### In Scope For Version 1

- Upload images and PDFs.
- Convert PDF files into page images.
- Run OCR page by page.
- Show the current page image on the left.
- Show editable OCR text on the right.
- Allow users to save text with or without manual edits.
- Save the final confirmed text as Markdown.
- Store structured metadata in SQLite.
- Store original files, page images, and Markdown exports in local folders.
- Support copying text from the browser.
- Support exporting saved content as `.txt`.
- Provide a history page for previously saved OCR records.
- Support user-triggered LLM cleanup and correction with configurable providers:
  - Gemini
  - Kimi
  - GLM
  - Qwen

### Out Of Scope For Version 1

- User login.
- Multi-user permission isolation.
- Online file sharing.
- Production-grade asynchronous task queues.
- Batch upload.
- Full-text search.
- Rich Markdown editor.
- Markdown preview mode.
- Complex layout reconstruction.
- DOCX export.
- Searchable PDF export.
- PostgreSQL migration.
- MinerU implementation.

These items can be introduced in later phases without changing the first version's core workflow.

## 3. Recommended Approach

Use a lightweight local demo architecture:

- Frontend: React + Vite.
- Backend: Python FastAPI.
- Database: SQLite.
- Storage: local filesystem.
- OCR: PaddleOCR first.
- Future OCR extension: MinerU provider.
- Text cleanup: optional LLM provider selected by the user.

This approach is recommended because Python fits the OCR ecosystem, FastAPI keeps the backend small and explicit, React/Vite gives a fast browser UI, and SQLite/local storage are enough for the first local demo. The architecture keeps provider boundaries clear so Linux deployment, MinerU, PostgreSQL, and task queues can be added later.

## 4. Core User Flow

1. User opens the local Web OCR app in a browser.
2. User uploads an image or PDF.
3. Backend saves the original file under local storage.
4. If the file is a PDF, backend converts it into page images.
5. Backend runs PaddleOCR on the image or each PDF page image.
6. Frontend shows the current page image on the left.
7. Frontend shows OCR text on the right in an editable text area.
8. User may edit the text manually.
9. User may select Gemini, Kimi, GLM, or Qwen and click "clean/correct".
10. Backend calls the selected cleanup provider and returns cleaned Markdown text.
11. Frontend places the cleaned text into the editable text area.
12. User clicks save.
13. Backend writes structured metadata and text content to SQLite.
14. Backend writes the final Markdown file to local storage.
15. User can copy text, export `.txt`, or open the saved item from history.

## 5. Pages

### 5.1 OCR Workbench

The workbench is the main first screen. It contains:

- Upload control for images and PDFs.
- Processing state while OCR is running.
- Left page preview area.
- Page navigation for PDFs:
  - current page number
  - total page count
  - previous page
  - next page
- Right editable text area.
- Cleanup provider/model selector.
- Clean/correct button.
- Save button.
- Copy button.
- Export `.txt` action after saving.
- Error message area.

Image files are treated as one-page documents. PDF files are processed page by page.

### 5.2 History Page

The history page lists saved OCR records. Each row shows:

- Original filename.
- File type.
- Page count.
- OCR provider.
- Cleanup provider and model when used.
- Status.
- Created time.
- Updated time.

Clicking a record opens the record detail view. The detail view shows saved page images and the final Markdown text. Users can copy text and export `.txt`.

## 6. Architecture

The system uses a browser frontend, a FastAPI backend, SQLite, and local storage.

```text
React/Vite frontend
  -> FastAPI REST API
    -> Storage service
    -> SQLite database service
    -> OCR provider
       -> PaddleOCR
       -> MinerU reserved for later
    -> Cleanup provider
       -> Gemini
       -> Kimi
       -> GLM
       -> Qwen
```

### 6.1 Frontend App

Responsibilities:

- Render the OCR workbench.
- Render the history page.
- Upload files to the backend.
- Display page images returned by the backend.
- Display and edit OCR text.
- Trigger cleanup/correction.
- Save final Markdown text.
- Copy text.
- Export saved text.
- Show loading and error states.

The frontend does not run OCR and does not store API keys.

### 6.2 API Layer

Responsibilities:

- Receive uploaded files.
- Start OCR processing.
- Return OCR page results.
- Accept cleanup requests.
- Save records.
- Return history records.
- Return record details.
- Serve local page images and export files.

Version 1 can use synchronous processing. The upload endpoint may wait until OCR completes before returning. The response must include loading/error behavior on the frontend because large PDFs can take time.

### 6.3 Storage Service

The storage service writes files to a local `storage` directory.

Recommended structure:

```text
storage/
  originals/
    <record_or_temp_id>/
      original_filename.ext
  pages/
    <record_or_temp_id>/
      page-001.png
      page-002.png
  exports/
    <record_id>/
      final.md
      final.txt
```

`final.md` is the primary saved artifact. `final.txt` is generated for text export.

### 6.4 Database Service

SQLite stores structured metadata, page data, raw OCR text, final Markdown text, cleanup runs, and file paths.

SQLite is enough for Version 1. PostgreSQL can be added later if the app becomes multi-user or needs stronger search and operational capabilities.

### 6.5 OCR Provider

The OCR provider has a stable interface:

```text
recognize_page(image_path) -> raw_ocr_text
```

Version 1 implements PaddleOCR. MinerU is reserved as a later provider, especially for complex PDF layout parsing and Markdown-oriented document extraction.

### 6.6 Cleanup Provider

The cleanup provider has a stable interface:

```text
clean_text(input_text, provider, model_id) -> cleaned_markdown_text
```

The user selects the provider/model in the frontend. The backend reads provider configuration from environment variables. LLM cleanup is optional and user-triggered. OCR recognition itself remains local in Version 1.

## 7. Data Flow

```text
Upload file
  -> Save original file
  -> Convert PDF to page images if needed
  -> Run PaddleOCR page by page
  -> Return page image URLs and raw OCR text
  -> User edits text
  -> Optional LLM cleanup
  -> User saves final Markdown
  -> Write SQLite records
  -> Write final.md
  -> Generate or serve final.txt export
  -> Show in history
```

## 8. Markdown Storage

The final user-confirmed text is stored as Markdown.

For image uploads, the Markdown can be:

```md
# original-image-name.png

Recognized and edited content...
```

For PDF uploads, the Markdown can be organized by page:

```md
# original-document-name.pdf

## Page 1

Page 1 recognized and edited content...

## Page 2

Page 2 recognized and edited content...
```

The first version uses a plain text area for Markdown editing. It does not require a rich Markdown editor or preview mode. The database also stores `markdown_text` so history can load quickly even if the exported Markdown file needs to be regenerated.

## 9. Functional Requirements

### 9.1 File Upload

- Support `.png`, `.jpg`, `.jpeg`, `.webp`, and `.pdf`.
- Do not set an application-level upload file size limit in Version 1.
- The frontend does not reject files by size.
- The backend does not enforce a fixed maximum file size.
- Very large files can still fail because of local memory, disk capacity, PDF rendering time, or OCR processing time.
- Upload and processing failures should show a clear retryable error instead of a "file too large" message.

### 9.2 PDF Processing

- Accept a whole PDF upload.
- Convert each PDF page into an image.
- Run OCR page by page.
- Return page count and page image URLs.
- Allow the user to navigate pages in the frontend.

### 9.3 OCR

- Use PaddleOCR in Version 1.
- Return raw OCR text per page.
- If one page fails, mark that page failed while preserving successful page results.
- Do not call an LLM for image/PDF recognition in Version 1.

### 9.4 Text Editing

- Show OCR text in an editable text area.
- Allow users to save without editing.
- Allow users to manually correct text before saving.
- Save the final content as Markdown.

### 9.5 LLM Cleanup And Correction

- Provide a provider/model selector.
- Support configured providers:
  - Gemini
  - Kimi
  - GLM
  - Qwen
- Trigger cleanup only when the user clicks the cleanup button.
- Send the current editable text to the backend.
- Return cleaned Markdown text.
- Fill the returned content into the editable text area.
- If cleanup fails, keep the user's current text unchanged.

### 9.6 Save

- Save original file metadata.
- Save page metadata.
- Save raw OCR text per page.
- Save final Markdown text.
- Write `final.md` to local storage.
- Make the record visible in history.

### 9.7 Copy And Export

- Allow users to copy the current editable Markdown text.
- Allow users to export saved records as `.txt`.
- The `.txt` export can be generated from Markdown content. Version 1 may use the Markdown text directly as plain text or apply a simple Markdown-to-text conversion.

### 9.8 History

- List saved OCR records.
- Open a saved record.
- Show original metadata.
- Show page previews.
- Show final Markdown text.
- Allow copy and `.txt` export from history detail.

## 10. API Draft

### `POST /api/ocr/upload`

Upload a file, save it locally, run OCR, and return a temporary OCR result.

Response shape:

```json
{
  "temp_id": "string",
  "original_filename": "example.pdf",
  "file_type": "pdf",
  "page_count": 2,
  "ocr_provider": "paddleocr",
  "pages": [
    {
      "page_number": 1,
      "image_url": "/api/files/pages/temp-id/page-001.png",
      "raw_ocr_text": "text",
      "ocr_status": "completed"
    }
  ],
  "combined_markdown": "# example.pdf\n\n## Page 1\n\ntext"
}
```

### `POST /api/cleanup`

Clean or correct the current editable text.

Request shape:

```json
{
  "provider": "qwen",
  "model_id": "configured-model-id",
  "input_text": "markdown or raw text"
}
```

Response shape:

```json
{
  "provider": "qwen",
  "model_id": "configured-model-id",
  "output_text": "cleaned markdown text"
}
```

### `POST /api/records`

Save the final Markdown text as a history record.

Request shape:

```json
{
  "temp_id": "string",
  "markdown_text": "# example.pdf\n\n## Page 1\n\nfinal text",
  "cleanup_provider": "qwen",
  "cleanup_model": "configured-model-id"
}
```

Response shape:

```json
{
  "id": 1,
  "status": "saved",
  "markdown_file_path": "storage/exports/1/final.md",
  "txt_export_url": "/api/records/1/export.txt"
}
```

### `GET /api/records`

Return saved OCR history records.

### `GET /api/records/{id}`

Return one saved OCR record with metadata, pages, and Markdown text.

### `GET /api/records/{id}/export.txt`

Return a `.txt` export for a saved record.

### `GET /api/files/{path}`

Serve local page images and export files through controlled file access.

## 11. Database Draft

### `ocr_records`

```text
id
original_filename
file_type
page_count
ocr_provider
cleanup_provider
cleanup_model
status
original_file_path
markdown_file_path
txt_export_path
markdown_text
created_at
updated_at
```

### `ocr_pages`

```text
id
record_id
page_number
image_path
raw_ocr_text
ocr_status
created_at
```

### `cleanup_runs`

```text
id
record_id nullable
provider
model
input_text
output_text
status
error_message
created_at
```

`cleanup_runs.record_id` is nullable because cleanup may happen before the final record is saved.

## 12. Configuration

Use `.env` for runtime configuration.

```text
DATABASE_URL=sqlite:///./data/web_ocr.db
STORAGE_ROOT=./storage
OCR_PROVIDER=paddleocr
PADDLEOCR_LANG=ch
CLEANUP_PROVIDERS=gemini,kimi,glm,qwen
GEMINI_API_KEY=
GEMINI_MODEL=
KIMI_API_KEY=
KIMI_MODEL=
GLM_API_KEY=
GLM_MODEL=
QWEN_API_KEY=
QWEN_MODEL=
```

Provider base URLs can also be configured if a provider supports OpenAI-compatible APIs or custom endpoints.

## 13. Error Handling

Version 1 should handle these cases:

- Upload failure: show that the file format is unsupported, the file could not be saved, or processing failed.
- PDF conversion failure: show that the PDF could not be converted for OCR.
- Single-page OCR failure: show a failed state for that page while keeping successful pages available.
- LLM cleanup failure: keep the user's current editable text unchanged and show the failed provider/model.
- Save failure: keep the current text on screen and allow retry.
- Missing local file in history: show the database record and explain that the local file is missing.

The app should not show "file too large" as an application-level error in Version 1 because no upload size limit is set by the app.

## 14. Deployment Notes

### Mac Demo

```text
frontend: Vite dev server
backend: FastAPI with uvicorn
database: SQLite
storage: ./storage
ocr: PaddleOCR local runtime
```

### Future Linux Server

```text
frontend: built static files
backend: uvicorn/gunicorn or Docker
database: SQLite first, PostgreSQL later
storage: local disk or NAS
ocr: PaddleOCR first, MinerU later
```

The first version should include clear startup documentation for Mac local development. Linux deployment documentation can be added once the demo is stable.

## 15. Acceptance Criteria

Version 1 is accepted when:

1. A user can upload an image and see a left-side preview with right-side OCR text.
2. A user can upload a PDF and navigate page images with corresponding text.
3. The right-side text is editable.
4. A user can save without editing.
5. A user can edit text and save the edited version.
6. Saving writes a structured record to SQLite.
7. Saving writes a local `final.md` file.
8. The app can copy text from the browser.
9. The app can export saved content as `.txt`.
10. The history page lists saved records.
11. Opening a history record shows page images and final Markdown text.
12. Configured Gemini, Kimi, GLM, or Qwen models can be selected for cleanup.
13. Cleanup is only triggered by user action.
14. Cleanup failure does not overwrite the current text.
15. The app does not set an application-level upload file size limit.
16. Upload, PDF conversion, OCR, cleanup, and save failures show clear messages.
17. The app can run locally on macOS.
18. The architecture leaves clear extension points for MinerU, PostgreSQL, async jobs, and Linux deployment.

## 16. Later Roadmap

Potential later phases:

- Implement MinerU provider for complex PDFs and layout-aware Markdown output.
- Add asynchronous task queue for large PDFs.
- Add PostgreSQL migration.
- Add full-text search over history.
- Add Markdown preview mode.
- Add batch upload.
- Add login and user-level history isolation.
- Add DOCX, HTML, Markdown download, and searchable PDF export.
- Add production Linux deployment guide.
