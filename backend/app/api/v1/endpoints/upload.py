"""File upload endpoints — receipt images for manual payments."""

import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.api.v1.deps import CurrentUser

router = APIRouter()

UPLOAD_DIR = Path("uploads/receipts")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
MAX_SIZE = 5 * 1024 * 1024  # 5 MB


@router.post("/receipt", status_code=status.HTTP_201_CREATED)
async def upload_receipt(
    user: CurrentUser,
    file: UploadFile = File(...),
) -> dict:
    """Upload a receipt image (max 5 MB). Returns its public URL."""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. Allowed: JPG, PNG, WEBP, PDF",
        )

    contents = await file.read()
    if len(contents) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 5 MB)")

    ext = Path(file.filename or "receipt.jpg").suffix.lower() or ".jpg"
    if ext not in {".jpg", ".jpeg", ".png", ".webp", ".pdf"}:
        ext = ".jpg"

    filename = f"{user.telegram_id}_{uuid.uuid4().hex[:12]}{ext}"
    filepath = UPLOAD_DIR / filename
    filepath.write_bytes(contents)

    return {
        "url": f"/uploads/receipts/{filename}",
        "size": len(contents),
        "filename": filename,
    }
