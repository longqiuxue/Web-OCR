import pytest
from sqlalchemy.exc import IntegrityError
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


def test_database_rejects_page_without_parent_record(db_session):
    db_session.add(
        OCRPage(
            record_id=999,
            page_number=1,
            image_path="/storage/pages/missing/page-001.png",
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()
