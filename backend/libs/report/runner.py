from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from traceback import format_exc
from typing import Any

from configs import get_settings
from libs.ctrl.db import new_async_session
from libs.logging import log_event
from libs.report.generator import ReportGenerator
from libs.report.types import ReportGenerationResult
from models import JobStatus, ReportJob


async def run_report_job(job_id: str) -> None:
    job = await _mark_running(job_id)
    if job is None:
        return
    log_event("job.running", job_id=job_id)
    try:
        result = await _generate_report(job)
    except Exception as exc:
        await _mark_failed(job_id, exc)
        log_event("job.failed", job_id=job_id, error=str(exc))
        return
    await _mark_completed(job_id, result.output_path, result.metrics, result.agent_plan)
    log_event("job.completed", job_id=job_id, output_path=str(result.output_path))


async def _mark_running(job_id: str) -> ReportJob | None:
    async with new_async_session() as db:
        job = await db.get(ReportJob, job_id)
        if job is None:
            log_event("job.failed", job_id=job_id, error="job not found")
            return None
        job.status = JobStatus.RUNNING.value
        job.started_at = datetime.now(timezone.utc)
        job.attempts += 1
        await db.commit()
        return job


async def _generate_report(job: ReportJob) -> ReportGenerationResult:
    output_dir = get_settings().storage_dir / "jobs" / job.id / "outputs"
    return await ReportGenerator().generate(
        job_id=job.id,
        template_path=Path(job.template_path),
        data_path=Path(job.data_path),
        output_dir=output_dir,
        instructions=job.instructions,
    )


async def _mark_failed(job_id: str, exc: Exception) -> None:
    async with new_async_session() as db:
        job = await db.get(ReportJob, job_id)
        if job is None:
            return
        job.status = JobStatus.FAILED.value
        job.error_message = str(exc)
        job.agent_plan = {"traceback": format_exc()}
        job.completed_at = datetime.now(timezone.utc)
        await db.commit()


async def _mark_completed(job_id: str, output_path: Path, metrics: dict[str, Any], agent_plan: dict[str, Any]) -> None:
    async with new_async_session() as db:
        job = await db.get(ReportJob, job_id)
        if job is None:
            log_event("job.failed", job_id=job_id, error="job disappeared before completion")
            return
        job.status = JobStatus.COMPLETED.value
        job.output_path = str(output_path)
        job.metrics = metrics
        job.agent_plan = agent_plan
        job.completed_at = datetime.now(timezone.utc)
        await db.commit()
