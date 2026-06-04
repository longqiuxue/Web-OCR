from pathlib import Path

import fitz
import pytest
from PIL import Image

from app.services.document import convert_upload_to_pages
from app.services.markdown import build_markdown, markdown_to_txt
from app.services.storage import LocalStorage


def test_local_storage_temp_manifest_and_exports_write_final_files(tmp_path: Path):
    storage = LocalStorage(tmp_path / "storage")
    temp_id = storage.new_temp_id()

    workspace = storage.create_temp_workspace(temp_id)
    manifest_path = storage.write_temp_manifest(
        temp_id,
        {
            "original_filename": "sample.pdf",
            "pages": [{"page_number": 1, "text": "one"}],
        },
    )
    markdown_path, txt_path = storage.write_exports("record-1", "# sample.pdf\n\n## Page 1\n\none")

    assert temp_id and len(temp_id) == 32
    int(temp_id, 16)
    assert workspace == tmp_path / "storage" / "tmp" / temp_id
    assert storage.read_temp_manifest(temp_id)["original_filename"] == "sample.pdf"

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


def test_local_storage_saves_original_basename_and_exposes_temp_pages_dir(tmp_path: Path):
    storage = LocalStorage(tmp_path / "storage")
    temp_id = "temp-1"

    original_path = storage.save_original_bytes(temp_id, "../sample.png", b"image-bytes")
    pages_dir = storage.temp_pages_dir(temp_id)

    assert original_path == tmp_path / "storage" / "tmp" / temp_id / "originals" / "sample.png"
    assert original_path.read_bytes() == b"image-bytes"
    assert pages_dir == tmp_path / "storage" / "tmp" / temp_id / "pages"
    assert pages_dir.exists()


def test_local_storage_promotes_temp_files_and_replaces_existing_targets(tmp_path: Path):
    storage = LocalStorage(tmp_path / "storage")
    temp_id = "temp-1"
    storage.save_original_bytes(temp_id, "sample.png", b"original")
    page_path = storage.temp_pages_dir(temp_id) / "page-001.png"
    page_path.write_bytes(b"page")

    existing = tmp_path / "storage" / "pages" / "7"
    existing.mkdir(parents=True)
    (existing / "stale.png").write_bytes(b"stale")

    originals_target, pages_target = storage.promote_temp_files(temp_id, 7)

    assert originals_target == tmp_path / "storage" / "originals" / "7"
    assert pages_target == tmp_path / "storage" / "pages" / "7"
    assert (originals_target / "sample.png").read_bytes() == b"original"
    assert (pages_target / "page-001.png").read_bytes() == b"page"
    assert not (pages_target / "stale.png").exists()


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
    with Image.open(output_dir / "page-001.png") as image:
        assert image.format == "PNG"


def test_convert_upload_to_pages_converts_jpeg_to_png(tmp_path: Path):
    source_path = tmp_path / "source.jpg"
    output_dir = tmp_path / "pages"
    Image.new("RGB", (2, 2), color="white").save(source_path, format="JPEG")

    pages = convert_upload_to_pages(source_path, "image", output_dir)

    assert pages[0].image_path == output_dir / "page-001.png"
    with Image.open(output_dir / "page-001.png") as image:
        assert image.format == "PNG"


def test_local_storage_promote_missing_workspace_preserves_existing_targets(tmp_path: Path):
    storage = LocalStorage(tmp_path / "storage")
    stale_target = tmp_path / "storage" / "pages" / "8"
    stale_target.mkdir(parents=True)
    (stale_target / "stale.png").write_bytes(b"stale")

    with pytest.raises(FileNotFoundError):
        storage.promote_temp_files("missing-temp", 8)

    assert (stale_target / "stale.png").read_bytes() == b"stale"


def test_local_storage_promote_partial_workspace_makes_no_replacements(tmp_path: Path):
    storage = LocalStorage(tmp_path / "storage")
    temp_id = "partial-temp"
    storage.save_original_bytes(temp_id, "sample.png", b"new-original")
    (tmp_path / "storage" / "tmp" / temp_id / "pages").rmdir()

    old_originals = tmp_path / "storage" / "originals" / "9"
    old_pages = tmp_path / "storage" / "pages" / "9"
    old_originals.mkdir(parents=True)
    old_pages.mkdir(parents=True)
    (old_originals / "old.png").write_bytes(b"old-original")
    (old_pages / "old-page.png").write_bytes(b"old-page")

    with pytest.raises(FileNotFoundError):
        storage.promote_temp_files(temp_id, 9)

    assert (old_originals / "old.png").read_bytes() == b"old-original"
    assert (old_pages / "old-page.png").read_bytes() == b"old-page"
    assert not (old_originals / "sample.png").exists()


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


def test_convert_upload_to_pages_rejects_unsupported_type(tmp_path: Path):
    with pytest.raises(ValueError, match="Unsupported file_type"):
        convert_upload_to_pages(tmp_path / "source.txt", "text", tmp_path / "pages")
