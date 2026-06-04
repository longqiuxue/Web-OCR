from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, List, Optional


class OCRProvider(ABC):
    @abstractmethod
    def recognize_page(self, image_path: Path) -> str:
        raise NotImplementedError


class PaddleOCRProvider(OCRProvider):
    def __init__(self, lang: str = "ch"):
        self.lang = lang
        self._reader: Optional[Any] = None

    @property
    def reader(self) -> Any:
        if self._reader is None:
            from paddleocr import PaddleOCR

            self._reader = PaddleOCR(use_angle_cls=True, lang=self.lang)
        return self._reader

    def recognize_page(self, image_path: Path) -> str:
        result = self.reader.ocr(str(image_path), cls=True)
        lines = _extract_text_lines(result)
        return "\n".join(lines).strip()


def _extract_text_lines(value: Any) -> List[str]:
    lines: List[str] = []
    _collect_text(value, lines)
    return lines


def _collect_text(value: Any, lines: List[str]) -> None:
    if value is None:
        return

    if isinstance(value, str):
        text = value.strip()
        if text:
            lines.append(text)
        return

    if isinstance(value, dict):
        found_direct_text = False
        for key in ("text", "transcription", "rec_text", "raw_ocr_text"):
            text = value.get(key)
            if isinstance(text, str) and text.strip():
                lines.append(text.strip())
                found_direct_text = True

        for key in ("rec_texts", "texts", "lines"):
            if key in value:
                _collect_text(value[key], lines)
                found_direct_text = True

        if not found_direct_text:
            for item in value.values():
                _collect_text(item, lines)
        return

    if isinstance(value, (list, tuple)):
        for item in value:
            _collect_text(item, lines)
