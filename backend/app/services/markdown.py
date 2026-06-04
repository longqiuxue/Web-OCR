from __future__ import annotations

import re
from typing import Any


def build_markdown(original_filename: str, pages: list[dict]) -> str:
    parts = [f"# {original_filename}"]
    for index, page in enumerate(pages, start=1):
        page_number = page.get("page_number", index)
        text = page.get("text", page.get("raw_ocr_text", ""))
        parts.append(f"## Page {page_number}\n\n{str(text).strip()}")
    return "\n\n".join(parts)


def markdown_to_txt(markdown_text: str) -> str:
    lines = []
    for line in markdown_text.splitlines():
        plain_line = re.sub(r"^\s{0,3}#{1,6}\s*", "", line)
        lines.append(_strip_inline_markers(plain_line))
    return "\n".join(lines)


def _strip_inline_markers(value: Any) -> str:
    text = str(value)
    for marker in ("`", "*", "_"):
        text = text.replace(marker, "")
    return text
