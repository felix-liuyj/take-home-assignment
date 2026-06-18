from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from libs.report.formatting import money_text, percent_text
from libs.report.types import MetricBundle, ParkingRecord, ProfileBundle

DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
REQUIRED_COLUMNS = {
    "应收金额",
    "实收金额(元)",
    "免费金额(元)",
    "充值卡扣费(元)",
    "抵扣金额(元)",
    "抵扣时长(小时)",
    "实际抵扣额(元)",
    "支付方式",
    "支付渠道",
    "收费时间",
    "进车时间",
}


def _decimal(value: str) -> Decimal:
    cleaned = value.strip()
    return Decimal(cleaned or "0")


def _datetime(value: str) -> datetime:
    return datetime.strptime(value.strip(), DATETIME_FORMAT)


def _duration_bin(hours: Decimal) -> str:
    upper_bounds = [2, 4, 6, 8, 10, 12]
    for upper in upper_bounds:
        lower = upper - 2
        if hours <= Decimal(upper):
            return f"{lower}-{upper}小时"
    return "12小时以上"


def load_parking_records(path: Path) -> list[ParkingRecord]:
    with path.open(newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames is None:
            raise ValueError("CSV is empty")
        missing = REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing:
            raise ValueError(f"CSV missing columns: {', '.join(sorted(missing))}")
        return [_record_from_row(row) for row in reader]


def _record_from_row(row: dict[str, str]) -> ParkingRecord:
    charged_at = _datetime(row["收费时间"])
    entered_at = _datetime(row["进车时间"])
    duration = Decimal(str((charged_at - entered_at).total_seconds() / 3600))
    return ParkingRecord(
        receivable=_decimal(row["应收金额"]),
        collected=_decimal(row["实收金额(元)"]),
        free_amount=_decimal(row["免费金额(元)"]),
        card_deduction=_decimal(row["充值卡扣费(元)"]),
        deduction_amount=_decimal(row["抵扣金额(元)"]),
        deduction_hours=_decimal(row["抵扣时长(小时)"]),
        actual_deduction=_decimal(row["实际抵扣额(元)"]),
        payment_method=row["支付方式"].strip() or "未标记",
        payment_channel=row["支付渠道"].strip() or "未标记",
        charged_at=row["收费时间"].strip(),
        entered_at=row["进车时间"].strip(),
        duration_hours=duration,
    )


def compute_metrics(records: list[ParkingRecord]) -> MetricBundle:
    if not records:
        raise ValueError("CSV contains no transaction rows")
    receivable, collected, deductions = _metric_totals(records)
    top_method, top_count = Counter(record.payment_method for record in records).most_common(1)[0]
    charge_times = [_datetime(record.charged_at) for record in records]
    return MetricBundle(
        total_transactions=len(records),
        total_receivable=receivable,
        total_collected=collected,
        total_actual_deductions=deductions,
        collection_rate_percent=_collection_rate(collected, receivable),
        top_payment_method=top_method,
        top_payment_method_count=top_count,
        period_start=min(charge_times).strftime("%Y-%m-%d"),
        period_end=max(charge_times).strftime("%Y-%m-%d"),
    )


def build_profile(records: list[ParkingRecord]) -> ProfileBundle:
    counters = _profile_counters(records)
    average_duration = sum((record.duration_hours for record in records), Decimal("0")) / Decimal(len(records))
    longest = sorted(records, key=lambda record: record.duration_hours, reverse=True)[:5]
    return ProfileBundle(
        payment_method_counts=dict(counters["method_counts"].most_common()),
        payment_method_collected=_sorted_decimal_dict(counters["method_collected"]),
        payment_channel_counts=dict(counters["channel_counts"].most_common()),
        payment_channel_collected=_sorted_decimal_dict(counters["channel_collected"]),
        duration_bins=_ordered_duration_bins(counters["duration_bins"]),
        entry_hour_counts=_ordered_hour_counts(counters["entry_hour_counts"]),
        charge_hour_counts=_ordered_hour_counts(counters["charge_hour_counts"]),
        average_duration_hours=average_duration.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        max_duration_hours=max(record.duration_hours for record in records).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        long_parking_records=[_long_record_payload(record) for record in longest],
        zero_collected_nonzero_receivable_count=sum(
            1 for record in records if record.receivable > 0 and record.collected == 0
        ),
        zero_receivable_count=sum(1 for record in records if record.receivable == 0),
        free_total=sum((record.free_amount for record in records), Decimal("0")),
        card_deduction_total=sum((record.card_deduction for record in records), Decimal("0")),
    )


def _metric_totals(records: list[ParkingRecord]) -> tuple[Decimal, Decimal, Decimal]:
    return (
        sum((record.receivable for record in records), Decimal("0")),
        sum((record.collected for record in records), Decimal("0")),
        sum((record.actual_deduction for record in records), Decimal("0")),
    )


def _collection_rate(collected: Decimal, receivable: Decimal) -> Decimal:
    if receivable == 0:
        return Decimal("0.0")
    return (collected / receivable * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _profile_counters(records: list[ParkingRecord]) -> dict[str, Any]:
    counters = _empty_profile_counters(records)
    for record in records:
        _add_profile_record(counters, record)
    return counters


def _empty_profile_counters(records: list[ParkingRecord]) -> dict[str, Any]:
    return {
        "method_counts": Counter(record.payment_method for record in records),
        "channel_counts": Counter(record.payment_channel for record in records),
        "method_collected": defaultdict(lambda: Decimal("0")),
        "channel_collected": defaultdict(lambda: Decimal("0")),
        "duration_bins": Counter(),
        "entry_hour_counts": Counter(),
        "charge_hour_counts": Counter(),
    }


def _add_profile_record(counters: dict[str, Any], record: ParkingRecord) -> None:
    counters["method_collected"][record.payment_method] += record.collected
    counters["channel_collected"][record.payment_channel] += record.collected
    counters["duration_bins"][_duration_bin(record.duration_hours)] += 1
    _add_hour_count(counters["entry_hour_counts"], _datetime(record.entered_at).hour)
    _add_hour_count(counters["charge_hour_counts"], _datetime(record.charged_at).hour)


def _add_hour_count(counter: Counter[str], hour: int) -> None:
    if 6 <= hour <= 20:
        counter[f"{hour:02d}:00"] += 1


def _sorted_decimal_dict(values: dict[str, Decimal]) -> dict[str, Decimal]:
    return dict(sorted(values.items(), key=lambda item: item[1], reverse=True))


def _ordered_duration_bins(duration_bins: Counter[str]) -> dict[str, int]:
    labels = ["0-2小时", "2-4小时", "4-6小时", "6-8小时", "8-10小时", "10-12小时", "12小时以上"]
    return {label: duration_bins[label] for label in labels}


def _ordered_hour_counts(hour_counts: Counter[str]) -> dict[str, int]:
    return {f"{hour:02d}:00": hour_counts[f"{hour:02d}:00"] for hour in range(6, 21)}


def metric_payload(metrics: MetricBundle) -> dict[str, Any]:
    return {
        "totalTransactions": metrics.total_transactions,
        "totalReceivable": money_text(metrics.total_receivable),
        "totalCollected": money_text(metrics.total_collected),
        "totalActualDeductions": money_text(metrics.total_actual_deductions),
        "collectionRatePercent": percent_text(metrics.collection_rate_percent),
        "topPaymentMethod": metrics.top_payment_method,
        "topPaymentMethodCount": metrics.top_payment_method_count,
        "periodStart": metrics.period_start,
        "periodEnd": metrics.period_end,
    }


def profile_payload(profile: ProfileBundle) -> dict[str, Any]:
    return {
        "paymentMethodCounts": profile.payment_method_counts,
        "paymentMethodCollected": {key: money_text(value) for key, value in profile.payment_method_collected.items()},
        "paymentChannelCounts": profile.payment_channel_counts,
        "paymentChannelCollected": {key: money_text(value) for key, value in profile.payment_channel_collected.items()},
        "durationBins": profile.duration_bins,
        "entryHourCounts": profile.entry_hour_counts,
        "chargeHourCounts": profile.charge_hour_counts,
        "averageDurationHours": str(profile.average_duration_hours),
        "maxDurationHours": str(profile.max_duration_hours),
        "longParkingRecords": profile.long_parking_records,
        "zeroCollectedNonzeroReceivableCount": profile.zero_collected_nonzero_receivable_count,
        "zeroReceivableCount": profile.zero_receivable_count,
        "freeTotal": money_text(profile.free_total),
        "cardDeductionTotal": money_text(profile.card_deduction_total),
    }


def _long_record_payload(record: ParkingRecord) -> dict[str, Any]:
    return {
        "durationHours": str(record.duration_hours.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "receivable": money_text(record.receivable),
        "collected": money_text(record.collected),
        "paymentMethod": record.payment_method,
        "paymentChannel": record.payment_channel,
        "enteredAt": record.entered_at,
        "chargedAt": record.charged_at,
    }
