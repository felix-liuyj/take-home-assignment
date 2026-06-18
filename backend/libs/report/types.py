from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ParkingRecord:
    receivable: Decimal
    collected: Decimal
    free_amount: Decimal
    card_deduction: Decimal
    deduction_amount: Decimal
    deduction_hours: Decimal
    actual_deduction: Decimal
    payment_method: str
    payment_channel: str
    charged_at: str
    entered_at: str
    duration_hours: Decimal


@dataclass(frozen=True)
class MetricBundle:
    total_transactions: int
    total_receivable: Decimal
    total_collected: Decimal
    total_actual_deductions: Decimal
    collection_rate_percent: Decimal
    top_payment_method: str
    top_payment_method_count: int
    period_start: str
    period_end: str


@dataclass(frozen=True)
class ProfileBundle:
    payment_method_counts: dict[str, int]
    payment_method_collected: dict[str, Decimal]
    payment_channel_counts: dict[str, int]
    payment_channel_collected: dict[str, Decimal]
    duration_bins: dict[str, int]
    entry_hour_counts: dict[str, int]
    charge_hour_counts: dict[str, int]
    average_duration_hours: Decimal
    max_duration_hours: Decimal
    long_parking_records: list[dict[str, Any]]
    zero_collected_nonzero_receivable_count: int
    zero_receivable_count: int
    free_total: Decimal
    card_deduction_total: Decimal


@dataclass(frozen=True)
class ChartBundle:
    payment_method_chart: Path
    duration_chart: Path


@dataclass(frozen=True)
class ReportGenerationResult:
    output_path: Path
    metrics: dict[str, Any]
    agent_plan: dict[str, Any]
