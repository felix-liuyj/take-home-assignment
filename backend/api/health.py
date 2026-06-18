from __future__ import annotations

from fastapi import APIRouter

from responses import HealthResponse

router = APIRouter(tags=["系统/健康检查"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
    description="返回 API 服务健康状态。",
)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")
