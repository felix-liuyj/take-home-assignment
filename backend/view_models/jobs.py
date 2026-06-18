from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from configs import get_settings
from dependencies import JobRunner
from forms import JobUploadForm
from libs.logging import log_event
from libs.uploads import save_upload
from models import JobStatus, ReportJob, create_report_job, get_report_job
from responses import JobCreateResponse, JobStatusResponse

DEFAULT_REPORT_FILENAME = "停车明细分析报告.docx"
TEMPLATE_FILENAME_KEY = "templateFilename"


class JobSubmitViewModel:
    def __init__(self, db: AsyncSession, runner: JobRunner, form: JobUploadForm) -> None:
        self.db = db
        self.runner = runner
        self.form = form

    async def execute(self, background_tasks: BackgroundTasks) -> JobCreateResponse:
        job_id = str(uuid4())
        paths = _input_paths(job_id)
        hashes = await self._save_inputs(paths)
        job = await self._create_job(job_id, paths, hashes)
        background_tasks.add_task(self.runner, job.id)
        log_event("request.submitted", job_id=job.id, input_hashes=job.input_hashes)
        return JobCreateResponse(jobId=job.id, status=JobStatus.QUEUED)

    async def _save_inputs(self, paths: dict[str, Path]) -> dict[str, str]:
        return {
            "template": await save_upload(self.form.template, paths["template"]),
            "data": await save_upload(self.form.data, paths["data"]),
        }

    async def _create_job(self, job_id: str, paths: dict[str, Path], hashes: dict[str, str]) -> ReportJob:
        job = ReportJob(
            id=job_id,
            status=JobStatus.QUEUED.value,
            template_path=str(paths["template"]),
            data_path=str(paths["data"]),
            instructions=self.form.instructions,
            input_hashes={**hashes, TEMPLATE_FILENAME_KEY: _upload_filename(self.form.template.filename)},
        )
        return await create_report_job(self.db, job)


class JobStatusViewModel:
    def __init__(self, db: AsyncSession, job_id: str) -> None:
        self.db = db
        self.job_id = job_id

    async def execute(self) -> JobStatusResponse:
        job = await _get_job_or_404(self.db, self.job_id)
        return JobStatusResponse.from_entity(job)


class JobDownloadViewModel:
    def __init__(self, db: AsyncSession, job_id: str) -> None:
        self.db = db
        self.job_id = job_id

    async def execute(self) -> FileResponse:
        job = await _get_job_or_404(self.db, self.job_id)
        _ensure_downloadable(job)
        return _file_response(job)


def _input_paths(job_id: str) -> dict[str, Path]:
    input_dir = get_settings().storage_dir / "jobs" / job_id / "inputs"
    return {"template": input_dir / "template.docx", "data": input_dir / "data.csv"}


async def _get_job_or_404(db: AsyncSession, job_id: str) -> ReportJob:
    job = await get_report_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return job


def _ensure_downloadable(job: ReportJob) -> None:
    if job.status != JobStatus.COMPLETED.value:
        raise HTTPException(status_code=409, detail="report is not completed")
    if not job.output_path or not Path(job.output_path).exists():
        raise HTTPException(status_code=404, detail="report file not found")


def _file_response(job: ReportJob) -> FileResponse:
    return FileResponse(
        path=str(job.output_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=_download_filename(job),
    )


def _download_filename(job: ReportJob) -> str:
    stem = _template_report_stem(job) or Path(DEFAULT_REPORT_FILENAME).stem
    return f"{stem}.docx"


def _template_report_stem(job: ReportJob) -> str:
    filename = _template_filename(job)
    if filename:
        return _strip_template_marker(Path(filename).stem)
    if job.output_path:
        return Path(job.output_path).stem
    return ""


def _template_filename(job: ReportJob) -> str:
    input_hashes = job.input_hashes or {}
    filename = input_hashes.get(TEMPLATE_FILENAME_KEY)
    if isinstance(filename, str):
        return _upload_filename(filename)
    return ""


def _upload_filename(filename: str | None) -> str:
    if not filename:
        return ""
    return Path(filename.replace("\\", "/")).name


def _strip_template_marker(stem: str) -> str:
    result = stem.strip()
    for marker in ("（模板）", "(模板)", "_模板", "-模板", " 模板", "模板", "_template", "-template", " template"):
        if result.lower().endswith(marker.lower()):
            result = result[: -len(marker)].rstrip(" _-")
            break
    return result
