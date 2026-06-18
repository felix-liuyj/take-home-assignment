from __future__ import annotations

from fastapi import HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, model_validator


class JobUploadForm(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    template: UploadFile
    data: UploadFile
    instructions: str | None = None

    @model_validator(mode="after")
    def validate_file_types(self) -> "JobUploadForm":
        _validate_extension(self.template, ".docx")
        _validate_extension(self.data, ".csv")
        return self


def _validate_extension(upload: UploadFile, extension: str) -> None:
    filename = upload.filename or ""
    if not filename.lower().endswith(extension):
        raise HTTPException(status_code=400, detail=f"{filename or 'file'} must be {extension}")
