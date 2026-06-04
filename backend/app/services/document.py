from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz
from PIL import Image


@dataclass(frozen=True)
class RenderedPage:
    page_number: int
    image_path: Path


def convert_upload_to_pages(source_path: Path, file_type: str, output_dir: Path) -> list[RenderedPage]:
    output_dir.mkdir(parents=True, exist_ok=True)

    normalized_type = file_type.lower()
    if normalized_type == "image":
        destination = output_dir / "page-001.png"
        with Image.open(source_path) as image:
            image.convert("RGB").save(destination, format="PNG")
        return [RenderedPage(page_number=1, image_path=destination)]

    if normalized_type == "pdf":
        return _render_pdf_pages(source_path, output_dir)

    raise ValueError(f"Unsupported file_type: {file_type}")


def _render_pdf_pages(source_path: Path, output_dir: Path) -> list[RenderedPage]:
    document = fitz.open(source_path)
    try:
        rendered_pages = []
        for index, page in enumerate(document, start=1):
            destination = output_dir / f"page-{index:03d}.png"
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            pixmap.save(destination)
            rendered_pages.append(RenderedPage(page_number=index, image_path=destination))
        return rendered_pages
    finally:
        document.close()
