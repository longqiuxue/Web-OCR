from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Any

from app.services.markdown import markdown_to_txt


class LocalStorage:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.ensure_root()

    def ensure_root(self) -> None:
        for directory in (
            self.root / "tmp",
            self.root / "originals",
            self.root / "pages",
            self.root / "exports",
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def new_temp_id(self) -> str:
        return uuid.uuid4().hex

    def create_temp_workspace(self, temp_id: str) -> Path:
        workspace = self._temp_workspace(temp_id)
        (workspace / "originals").mkdir(parents=True, exist_ok=True)
        (workspace / "pages").mkdir(parents=True, exist_ok=True)
        return workspace

    def save_original_bytes(self, temp_id: str, filename: str, content: bytes) -> Path:
        workspace = self.create_temp_workspace(temp_id)
        destination = workspace / "originals" / Path(filename).name
        destination.write_bytes(content)
        return destination

    def temp_pages_dir(self, temp_id: str) -> Path:
        pages_dir = self._temp_workspace(temp_id) / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        return pages_dir

    def write_temp_manifest(self, temp_id: str, manifest: dict) -> Path:
        workspace = self.create_temp_workspace(temp_id)
        manifest_path = workspace / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return manifest_path

    def read_temp_manifest(self, temp_id: str) -> dict:
        manifest_path = self._temp_workspace(temp_id) / "manifest.json"
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    def promote_temp_files(self, temp_id: str, record_id: Any) -> tuple[Path, Path]:
        workspace = self._temp_workspace(temp_id)
        originals_source = workspace / "originals"
        pages_source = workspace / "pages"
        originals_target = self._record_directory("originals", record_id)
        pages_target = self._record_directory("pages", record_id)

        self._ensure_promotable_sources(originals_source, pages_source)
        self._replace_directory(originals_source, originals_target)
        self._replace_directory(pages_source, pages_target)

        return originals_target, pages_target

    def write_exports(self, record_id: Any, markdown_text: str) -> tuple[Path, Path]:
        exports_dir = self._record_directory("exports", record_id)
        exports_dir.mkdir(parents=True, exist_ok=True)

        markdown_path = exports_dir / "final.md"
        txt_path = exports_dir / "final.txt"
        markdown_path.write_text(markdown_text, encoding="utf-8")
        txt_path.write_text(markdown_to_txt(markdown_text), encoding="utf-8")
        return markdown_path, txt_path

    def _temp_workspace(self, temp_id: str) -> Path:
        return self.root / "tmp" / self._safe_name(temp_id, "temp_id")

    def _record_directory(self, directory_name: str, record_id: Any) -> Path:
        return self.root / directory_name / self._safe_name(record_id, "record_id")

    def _replace_directory(self, source: Path, target: Path) -> None:
        if not self._is_known_record_target(target):
            raise ValueError(f"Refusing to replace unexpected storage path: {target}")

        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)

    def _ensure_promotable_sources(self, *sources: Path) -> None:
        missing = [source for source in sources if not source.exists()]
        if missing:
            raise FileNotFoundError(f"Cannot promote missing storage directory: {missing[0]}")

    def _is_known_record_target(self, path: Path) -> bool:
        resolved = path.resolve()
        allowed_parents = {
            (self.root / "originals").resolve(),
            (self.root / "pages").resolve(),
        }
        return resolved.parent in allowed_parents

    def _safe_name(self, value: Any, label: str) -> str:
        name = str(value)
        if name in {"", ".", ".."} or "/" in name or "\\" in name:
            raise ValueError(f"{label} must be a plain path segment")
        return name
