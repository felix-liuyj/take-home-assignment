from __future__ import annotations

from pathlib import Path
from typing import Any

from libs.report.agent import ReportPlanningAgent
from libs.report.charts import create_charts
from libs.report.docx_writer import write_report_docx
from libs.report.metrics import build_profile, compute_metrics, load_parking_records, metric_payload, profile_payload
from libs.report.types import MetricBundle, ProfileBundle, ReportGenerationResult


class ReportGenerator:
    async def generate(
        self,
        job_id: str,
        template_path: Path,
        data_path: Path,
        output_dir: Path,
        instructions: str | None,
    ) -> ReportGenerationResult:
        metrics, profile = _analyze_data(data_path)
        charts = create_charts(profile, output_dir / "charts")
        plan = await ReportPlanningAgent().build_plan(job_id, metrics, profile, instructions)
        output_path = output_dir / "停车明细分析报告.docx"
        write_report_docx(template_path, output_path, metrics, charts, plan)
        return ReportGenerationResult(
            output_path=output_path,
            metrics=_metrics_json(metrics, profile),
            agent_plan=plan,
        )


def _analyze_data(data_path: Path) -> tuple[MetricBundle, ProfileBundle]:
    records = load_parking_records(data_path)
    return compute_metrics(records), build_profile(records)


def _metrics_json(metrics: MetricBundle, profile: ProfileBundle) -> dict[str, Any]:
    return {**metric_payload(metrics), "profile": profile_payload(profile)}
