from __future__ import annotations

from datetime import datetime

from pydantic import Field

from models import JobStatus, ReportJob
from responses.base import ApiResponseModel


class JobCreateResponse(ApiResponseModel):
    jobId: str = Field(description="任务 ID")
    status: JobStatus = Field(description="任务状态")


class JobStatusResponse(ApiResponseModel):
    jobId: str = Field(description="任务 ID")
    status: JobStatus = Field(description="任务状态")
    createdAt: datetime = Field(description="创建时间")
    startedAt: datetime | None = Field(default=None, description="开始时间")
    completedAt: datetime | None = Field(default=None, description="完成时间")
    errorMessage: str | None = Field(default=None, description="错误信息")
    downloadUrl: str | None = Field(default=None, description="下载地址")

    @classmethod
    def from_entity(cls, job: ReportJob) -> JobStatusResponse:
        return cls(
            jobId=job.id,
            status=JobStatus(job.status),
            createdAt=job.created_at,
            startedAt=job.started_at,
            completedAt=job.completed_at,
            errorMessage=job.error_message,
            downloadUrl=_download_url(job),
        )


def _download_url(job: ReportJob) -> str | None:
    if job.status != JobStatus.COMPLETED.value:
        return None
    return f"/jobs/{job.id}/download"
