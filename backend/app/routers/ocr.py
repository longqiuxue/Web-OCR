from pathlib import Path
import shutil
from typing import Any, Dict, List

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


def _file_type_for_extension(extension: str) -> str:
    if extension == ".pdf":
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
    file_type = _file_type_for_extension(extension)
    try:
        rendered_pages = convert_upload_to_pages(
            original_path,
            file_type,
            storage.temp_pages_dir(temp_id),
        )
    except Exception:
        shutil.rmtree(storage.root / "tmp" / temp_id, ignore_errors=True)
        raise HTTPException(status_code=400, detail="File upload or processing failed.")

    page_payloads: List[Dict[str, Any]] = []
    response_pages: List[OCRPageResult] = []
    for page in rendered_pages:
        raw_text, ocr_status = _recognize_page(ocr_provider, page.image_path)
        image_url = f"/api/files/tmp/{temp_id}/pages/{page.image_path.name}"
        page_payload = {
            "page_number": page.page_number,
            "image_path": str(page.image_path),
            "image_url": image_url,
            "raw_ocr_text": raw_text,
            "ocr_status": ocr_status,
        }
        page_payloads.append(page_payload)
        response_pages.append(OCRPageResult(**page_payload))

    combined_markdown = build_markdown(original_filename, page_payloads)
    provider_name = settings.ocr_provider
    manifest = {
        "temp_id": temp_id,
        "original_filename": original_filename,
        "file_type": file_type,
        "original_file_path": str(original_path),
        "ocr_provider": provider_name,
        "page_count": len(response_pages),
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
        ocr_provider=provider_name,
        pages=response_pages,
        combined_markdown=combined_markdown,
    )


def _recognize_page(ocr_provider: OCRProvider, image_path: Path) -> tuple[str, str]:
    try:
        return ocr_provider.recognize_page(image_path), "completed"
    except Exception as exc:
        message = str(exc) or exc.__class__.__name__
        return message, "failed"
