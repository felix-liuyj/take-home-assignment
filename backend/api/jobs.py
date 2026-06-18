from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import JobRunner, get_report_runner
from forms import JobUploadForm
from libs.ctrl.db import get_db
from responses import JobCreateResponse, JobStatusResponse
from view_models import JobDownloadViewModel, JobStatusViewModel, JobSubmitViewModel

router = APIRouter(tags=["管理端/报告任务"])


@router.post(
    "/jobs",
    response_model=JobCreateResponse,
    summary="提交报告生成任务",
    description="上传 Word 模板和 CSV 数据文件，并异步创建停车明细分析报告。",
)
async def create_job(
    background_tasks: BackgroundTasks,
    form: Annotated[JobUploadForm, Form(media_type="multipart/form-data")],
    db: AsyncSession = Depends(get_db),
    runner: JobRunner = Depends(get_report_runner),
) -> JobCreateResponse:
    return await JobSubmitViewModel(db, runner, form).execute(background_tasks)


@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    summary="查询报告生成状态",
    description="返回报告生成任务的持久化生命周期状态。",
)
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db)) -> JobStatusResponse:
    return await JobStatusViewModel(db, job_id).execute()


@router.get(
    "/jobs/{job_id}/download",
    summary="下载生成的报告",
    description="任务完成后返回生成的 Word 报告文件。",
)
async def download_job_report(job_id: str, db: AsyncSession = Depends(get_db)) -> FileResponse:
    return await JobDownloadViewModel(db, job_id).execute()
