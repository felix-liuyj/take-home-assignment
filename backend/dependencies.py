from __future__ import annotations

from collections.abc import Awaitable, Callable

from libs.report.runner import run_report_job

JobRunner = Callable[[str], Awaitable[None]]


def get_report_runner() -> JobRunner:
    return run_report_job
