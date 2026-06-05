from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.dependencies import get_storage
from app.services.storage import LocalStorage


router = APIRouter(prefix="/api/files", tags=["files"])


@router.get("/{requested_path:path}")
def serve_file(requested_path: str, storage: LocalStorage = Depends(get_storage)) -> FileResponse:
    root = storage.root.resolve()
    target = (root / requested_path).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise HTTPException(status_code=404, detail="File not found.")

    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(target)
