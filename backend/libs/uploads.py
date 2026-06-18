from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import UploadFile


async def save_upload(upload: UploadFile, destination: Path) -> str:
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = await upload.read()
    destination.write_bytes(content)
    return hashlib.sha256(content).hexdigest()
