from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from libs.ctrl.db import new_async_session
from dependencies import get_report_runner
from main import app
from models import JobStatus, ReportJob
from view_models.jobs import _download_filename

DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


def test_submit_rejects_invalid_template_extension_without_database() -> None:
    client = TestClient(app)
    response = client.post(
        "/jobs",
        files={
            "template": ("template.txt", b"not a docx", "text/plain"),
            "data": ("data.csv", b"a,b\n", "text/csv"),
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "template.txt must be .docx"


def test_download_filename_uses_template_prefix_without_template_marker() -> None:
    job = ReportJob(
        id="job-id",
        status=JobStatus.COMPLETED.value,
        template_path="/tmp/template.docx",
        data_path="/tmp/data.csv",
        output_path="/tmp/outputs/generated.docx",
        input_hashes={"templateFilename": "停车明细分析报告_模板.docx"},
    )

    assert _download_filename(job) == "停车明细分析报告.docx"


def test_download_filename_sanitizes_uploaded_template_path() -> None:
    job = ReportJob(
        id="job-id",
        status=JobStatus.COMPLETED.value,
        template_path="/tmp/template.docx",
        data_path="/tmp/data.csv",
        input_hashes={"templateFilename": "C:\\fakepath\\停车日报模板.docx"},
    )

    assert _download_filename(job) == "停车日报.docx"


def test_download_filename_falls_back_to_output_stem_for_existing_jobs() -> None:
    job = ReportJob(
        id="job-id",
        status=JobStatus.COMPLETED.value,
        template_path="/tmp/template.docx",
        data_path="/tmp/data.csv",
        output_path="/tmp/outputs/停车明细分析报告.docx",
        input_hashes={},
    )

    assert _download_filename(job) == "停车明细分析报告.docx"


@pytest.mark.usefixtures("configured_database")
def test_submit_status_download_with_mocked_generation(tmp_path) -> None:
    async def mock_runner(job_id: str) -> None:
        async with new_async_session() as db:
            job = await db.get(ReportJob, job_id)
            assert job is not None
            output_path = Path(job.data_path).parents[1] / "outputs" / "mock-report.docx"
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(b"mock docx content")
            job.status = JobStatus.COMPLETED.value
            job.started_at = datetime.now(timezone.utc)
            job.completed_at = datetime.now(timezone.utc)
            job.output_path = str(output_path)
            job.metrics = {"totalTransactions": 1}
            job.agent_plan = {"mode": "mock"}
            await db.commit()

    app.dependency_overrides[get_report_runner] = lambda: mock_runner
    client = TestClient(app)
    template_path = DOCS_DIR / "停车明细分析报告_模板.docx"
    data_path = DOCS_DIR / "data.csv"
    with template_path.open("rb") as template_file, data_path.open("rb") as data_file:
        response = client.post(
            "/jobs",
            files={
                "template": ("template.docx", template_file, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
                "data": ("data.csv", data_file, "text/csv"),
            },
            data={"instructions": "关注优惠"},
        )
    assert response.status_code == 200
    job_id = response.json()["jobId"]

    status_response = client.get(f"/jobs/{job_id}")
    assert status_response.status_code == 200
    status_payload = status_response.json()
    assert status_payload["status"] == "completed"
    assert status_payload["downloadUrl"] == f"/jobs/{job_id}/download"

    download_response = client.get(f"/jobs/{job_id}/download")
    assert download_response.status_code == 200
    assert download_response.content == b"mock docx content"
    app.dependency_overrides.clear()
