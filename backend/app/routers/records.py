from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from app.database import get_session
from app.dependencies import get_storage
from app.models import OCRPage, OCRRecord, UploadSession, utc_now
from app.schemas import (
    OCRPageResult,
    RecordDetail,
    RecordListItem,
    SaveRecordRequest,
    SaveRecordResponse,
)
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
        page_count=int(manifest.get("page_count") or len(manifest["pages"])),
        ocr_provider=manifest["ocr_provider"],
        cleanup_provider=request.cleanup_provider,
        cleanup_model=request.cleanup_model,
        status="saved",
        original_file_path="",
        markdown_file_path="",
        txt_export_path=None,
        markdown_text=request.markdown_text,
    )
    session.add(record)
    session.flush()
    if record.id is None:
        raise HTTPException(status_code=500, detail="Record save failed.")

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
    session.refresh(record)

    return SaveRecordResponse(
        id=record.id,
        status=record.status,
        markdown_file_path=record.markdown_file_path,
        txt_export_url=f"/api/records/{record.id}/export.txt",
    )


@router.get("", response_model=List[RecordListItem])
def list_records(session: Session = Depends(get_session)) -> List[RecordListItem]:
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

    pages = session.exec(
        select(OCRPage).where(OCRPage.record_id == record_id).order_by(OCRPage.page_number)
    ).all()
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
