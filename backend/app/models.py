from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UploadSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    temp_id: str = Field(index=True, unique=True)
    original_filename: str
    file_type: str
    manifest_path: str
    created_at: datetime = Field(default_factory=utc_now)


class OCRRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    original_filename: str
    file_type: str
    page_count: int
    ocr_provider: str = Field(default="paddleocr")
    cleanup_provider: Optional[str] = Field(default=None)
    cleanup_model: Optional[str] = Field(default=None)
    status: str = Field(default="saved")
    original_file_path: str
    markdown_file_path: str
    txt_export_path: Optional[str] = Field(default=None)
    markdown_text: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class OCRPage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    record_id: int = Field(foreign_key="ocrrecord.id", index=True)
    page_number: int
    image_path: str
    raw_ocr_text: str = Field(default="")
    ocr_status: str = Field(default="completed")
    created_at: datetime = Field(default_factory=utc_now)


class CleanupRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    record_id: Optional[int] = Field(default=None, foreign_key="ocrrecord.id", index=True)
    provider: str
    model: str
    input_text: str
    output_text: str = Field(default="")
    status: str
    error_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)
