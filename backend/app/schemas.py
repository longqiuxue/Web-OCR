from typing import List, Optional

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
    pages: List[OCRPageResult]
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
    cleanup_provider: Optional[str] = None
    cleanup_model: Optional[str] = None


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
    cleanup_provider: Optional[str]
    cleanup_model: Optional[str]
    status: str
    created_at: str
    updated_at: str


class RecordDetail(BaseModel):
    id: int
    original_filename: str
    file_type: str
    page_count: int
    ocr_provider: str
    cleanup_provider: Optional[str]
    cleanup_model: Optional[str]
    status: str
    markdown_text: str
    pages: List[OCRPageResult]
    created_at: str
    updated_at: str
