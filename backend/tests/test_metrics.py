from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from libs.report.metrics import build_profile, compute_metrics, load_parking_records

DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


def test_hard_numbers_match_sample_data() -> None:
    records = load_parking_records(DOCS_DIR / "data.csv")
    metrics = compute_metrics(records)

    assert metrics.total_transactions == 3674
    assert metrics.total_receivable == Decimal("105795.0")
    assert metrics.total_collected == Decimal("57397.5")
    assert metrics.total_actual_deductions == Decimal("48285.0")
    assert metrics.collection_rate_percent == Decimal("54.3")
    assert metrics.top_payment_method == "微信"
    assert metrics.top_payment_method_count == 1435


def test_profile_contains_manager_useful_signals() -> None:
    records = load_parking_records(DOCS_DIR / "data.csv")
    profile = build_profile(records)

    assert profile.payment_channel_counts["线上支付"] == 3122
    assert profile.zero_collected_nonzero_receivable_count == 1294
    assert profile.max_duration_hours == Decimal("165.45")
