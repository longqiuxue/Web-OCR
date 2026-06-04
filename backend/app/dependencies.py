from app.config import get_settings
from app.services.ocr import OCRProvider, PaddleOCRProvider
from app.services.storage import LocalStorage


def get_storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_root)


def get_ocr_provider() -> OCRProvider:
    settings = get_settings()
    return PaddleOCRProvider(lang=settings.paddleocr_lang)
