from pathlib import Path

import fitz
from PIL import Image

from app.services.document import convert_upload_to_pages
from app.services.markdown import build_markdown, markdown_to_txt
from app.services.storage import LocalStorage


def test_local_storage_temp_manifest_and_exports_write_final_files(tmp_path: Path):
    storage = LocalStorage(tmp_path / "storage")
    temp_id = storage.new_temp_id()

    storage.create_temp_workspace(temp_id)
    storage.write_temp_manifest(
        temp_id,
        {
            "original_filename": "sample.pdf",
            "pages": [{"page_number": 1, "text": "one"}],
        },
    )
    storage.write_exports("record-1", "# sample.pdf\n\n## Page 1\n\none")

    manifest_path = tmp_path / "storage" / "tmp" / temp_id / "manifest.json"
    markdown_path = tmp_path / "storage" / "exports" / "record-1" / "final.md"
    txt_path = tmp_path / "storage" / "exports" / "record-1" / "final.txt"

    assert manifest_path.read_text(encoding="utf-8") == (
        '{\n'
        '  "original_filename": "sample.pdf",\n'
        '  "pages": [\n'
        '    {\n'
        '      "page_number": 1,\n'
        '      "text": "one"\n'
        '    }\n'
        '  ]\n'
        '}'
    )
    assert markdown_path.read_text(encoding="utf-8") == "# sample.pdf\n\n## Page 1\n\none"
    assert txt_path.read_text(encoding="utf-8") == "sample.pdf\n\nPage 1\n\none"


def test_build_markdown_groups_pdf_pages():
    result = build_markdown(
        "sample.pdf",
        [
            {"page_number": 1, "text": "one"},
            {"page_number": 2, "text": "two"},
        ],
    )

    assert result == "# sample.pdf\n\n## Page 1\n\none\n\n## Page 2\n\ntwo"


def test_markdown_to_txt_strips_simple_heading_and_inline_markers():
    result = markdown_to_txt("# sample.pdf\n\n## Page 1\n\n`*_one_*`")

    assert result == "sample.pdf\n\nPage 1\n\none"


def test_convert_upload_to_pages_creates_single_page_for_image(tmp_path: Path):
    source_path = tmp_path / "source.png"
    output_dir = tmp_path / "pages"
    Image.new("RGB", (1, 1), color="white").save(source_path)

    pages = convert_upload_to_pages(source_path, "image", output_dir)

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert pages[0].image_path == output_dir / "page-001.png"
    assert (output_dir / "page-001.png").read_bytes() == source_path.read_bytes()


def test_convert_upload_to_pages_renders_one_page_pdf(tmp_path: Path):
    source_path = tmp_path / "source.pdf"
    output_dir = tmp_path / "pages"
    doc = fitz.open()
    doc.new_page(width=12, height=12)
    doc.save(source_path)
    doc.close()

    pages = convert_upload_to_pages(source_path, "pdf", output_dir)

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert pages[0].image_path == output_dir / "page-001.png"
    assert (output_dir / "page-001.png").exists()
    assert (output_dir / "page-001.png").stat().st_size > 0
