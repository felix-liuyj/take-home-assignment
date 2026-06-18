from __future__ import annotations

from pydantic import Field

from responses.base import ApiResponseModel


class HealthResponse(ApiResponseModel):
    status: str = Field(description="服务状态")
