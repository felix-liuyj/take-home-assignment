from __future__ import annotations

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from libs.report.formatting import money_text, percent_text
from libs.report.llm_client import LLMClient
from libs.report.types import MetricBundle, ProfileBundle


@dataclass(frozen=True)
class Candidate:
    id: str
    priority: int
    text: str


class ReportPlanningAgent:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    async def build_plan(
        self,
        job_id: str,
        metrics: MetricBundle,
        profile: ProfileBundle,
        instructions: str | None,
    ) -> dict[str, Any]:
        candidates = self._build_candidates(metrics, profile)
        fallback = _fallback_plan(metrics, profile, candidates)
        if not self.llm_client.enabled:
            return {**fallback, "mode": "deterministic_fallback", "llmError": "OPENAI_API_KEY is not configured"}
        return await self._build_llm_plan(job_id, metrics, profile, instructions, candidates, fallback)

    async def _build_llm_plan(
        self,
        job_id: str,
        metrics: MetricBundle,
        profile: ProfileBundle,
        instructions: str | None,
        candidates: list[Candidate],
        fallback: dict[str, Any],
    ) -> dict[str, Any]:
        payload = self._llm_payload(metrics, profile, instructions, candidates)
        for attempt in range(2):
            fallback, result = await self._try_llm_plan(job_id, payload, metrics, profile, candidates, fallback, attempt)
            if result is not None:
                return result
        return {**fallback, "mode": "grounded_fallback"}

    def _build_candidates(self, metrics: MetricBundle, profile: ProfileBundle) -> list[Candidate]:
        return [
            _payment_dominance_candidate(metrics, profile),
            _deduction_exposure_candidate(metrics),
            _channel_mix_candidate(metrics, profile),
            _zero_collection_candidate(profile),
            _long_parking_candidate(profile),
        ]

    async def _try_llm_plan(
        self,
        job_id: str,
        payload: dict[str, Any],
        metrics: MetricBundle,
        profile: ProfileBundle,
        candidates: list[Candidate],
        fallback: dict[str, Any],
        attempt: int,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        try:
            raw = await self.llm_client.generate_json(job_id, _system_prompt(), payload)
            normalized = self._normalize_plan(json.loads(raw), fallback, candidates)
            if _is_grounded(normalized, metrics, profile, candidates):
                return fallback, {**normalized, "mode": "llm", "attempt": attempt + 1}
        except Exception as exc:
            return {**fallback, "llmError": str(exc)}, None
        return fallback, None

    def _llm_payload(
        self,
        metrics: MetricBundle,
        profile: ProfileBundle,
        instructions: str | None,
        candidates: list[Candidate],
    ) -> dict[str, Any]:
        return {
            "metricBundle": _metric_prompt(metrics),
            "profileBundle": _profile_prompt(profile),
            "candidateObservations": [candidate.__dict__ for candidate in candidates],
            "instructions": instructions or "",
        }

    def _normalize_plan(
        self,
        plan: dict[str, Any],
        fallback: dict[str, Any],
        candidates: list[Candidate],
    ) -> dict[str, Any]:
        selected_ids, observations = _selected_observations(plan, fallback, candidates)
        recommendations = _recommendations_from_plan(plan, fallback)
        return {
            "paymentChannelNarrative": plan.get("paymentChannelNarrative") or fallback["paymentChannelNarrative"],
            "durationNarrative": plan.get("durationNarrative") or fallback["durationNarrative"],
            "supplementaryObservations": observations[:3],
            "recommendations": recommendations,
            "selectedCandidateIds": selected_ids,
        }


def _payment_dominance_candidate(metrics: MetricBundle, profile: ProfileBundle) -> Candidate:
    collected_share = Decimal("0")
    if metrics.total_collected > 0:
        collected_share = Decimal(profile.payment_method_collected.get("微信", Decimal("0"))) / metrics.total_collected
    return Candidate(
        id="payment_dominance",
        priority=95,
        text=(
            f"微信为主要支付方式，共 {metrics.top_payment_method_count} 笔；"
            f"微信实收 {money_text(profile.payment_method_collected.get('微信', Decimal('0')))} 元，"
            f"约占总实收 {percent_text((collected_share * Decimal('100')).quantize(Decimal('0.1')))}。"
        ),
    )


def _deduction_exposure_candidate(metrics: MetricBundle) -> Candidate:
    deduction_share = Decimal("0")
    if metrics.total_receivable > 0:
        deduction_share = metrics.total_actual_deductions / metrics.total_receivable * Decimal("100")
    return Candidate(
        id="deduction_exposure",
        priority=90,
        text=(
            f"实际抵扣总额 {money_text(metrics.total_actual_deductions)} 元，"
            f"相当于应收总额的 {percent_text(deduction_share.quantize(Decimal('0.1')))}，"
            "优惠与积分抵扣对收入结构影响明显。"
        ),
    )


def _channel_mix_candidate(metrics: MetricBundle, profile: ProfileBundle) -> Candidate:
    online_count = profile.payment_channel_counts.get("线上支付", 0)
    online_share = Decimal(online_count) / Decimal(metrics.total_transactions) * Decimal("100")
    return Candidate(
        id="channel_mix",
        priority=80,
        text=(
            f"线上支付渠道共 {online_count} 笔，"
            f"占总交易 {percent_text(online_share.quantize(Decimal('0.1')))}；"
            "出口贴码仍贡献较高实收金额，适合持续监控线下出口转化。"
        ),
    )


def _zero_collection_candidate(profile: ProfileBundle) -> Candidate:
    return Candidate(
        id="zero_collection",
        priority=75,
        text=(
            f"存在 {profile.zero_collected_nonzero_receivable_count} 笔应收大于 0 但实收为 0 的记录，"
            "需要重点复核优惠券、会员积分及人工放行规则。"
        ),
    )


def _long_parking_candidate(profile: ProfileBundle) -> Candidate:
    return Candidate(
        id="long_parking",
        priority=70,
        text=(
            f"平均停车时长为 {profile.average_duration_hours} 小时，"
            f"最长记录达到 {profile.max_duration_hours} 小时，长时停车主要需要结合异常放行和优惠规则复核。"
        ),
    )


def _fallback_plan(metrics: MetricBundle, profile: ProfileBundle, candidates: list[Candidate]) -> dict[str, Any]:
    selected = sorted(candidates, key=lambda candidate: candidate.priority, reverse=True)[:3]
    return {
        "paymentChannelNarrative": _payment_narrative(metrics, profile),
        "durationNarrative": _duration_narrative(profile),
        "supplementaryObservations": [candidate.text for candidate in selected],
        "recommendations": _recommendations(),
        "selectedCandidateIds": [candidate.id for candidate in selected],
    }


def _payment_narrative(metrics: MetricBundle, profile: ProfileBundle) -> str:
    channel_name, channel_count = next(iter(profile.payment_channel_counts.items()))
    return (
        f"本期共 {metrics.total_transactions} 笔交易，主要支付方式为"
        f"{metrics.top_payment_method}，共 {metrics.top_payment_method_count} 笔。"
        f"支付渠道以{channel_name}为主，共 {channel_count} 笔；"
        f"实收总金额 {money_text(metrics.total_collected)} 元，实收率 {percent_text(metrics.collection_rate_percent)}。"
    )


def _duration_narrative(profile: ProfileBundle) -> str:
    dominant_bin = max(profile.duration_bins.items(), key=lambda item: item[1])
    return (
        f"平均停车时长为 {profile.average_duration_hours} 小时，"
        f"停车时长最集中在 {dominant_bin[0]} 区间，共 {dominant_bin[1]} 笔。"
        f"最长停车记录为 {profile.max_duration_hours} 小时，应结合进出场记录复核异常滞留。"
    )


def _recommendations() -> list[str]:
    return [
        "按周复核应收大于 0 但实收为 0 的记录，优先核查优惠券、会员积分和人工放行链路。",
        "将支付方式与渠道结构纳入经营看板，持续观察线上支付与出口贴码的转化差异。",
        "对超过 12 小时的停车记录建立抽样复盘机制，区分真实长停、滞留车辆和系统记录异常。",
    ]


def _is_grounded(
    plan: dict[str, Any],
    metrics: MetricBundle,
    profile: ProfileBundle,
    candidates: list[Candidate],
) -> bool:
    allowed_text = json.dumps(
        {"metrics": _metric_prompt(metrics), "profile": _profile_prompt(profile), "candidates": [c.text for c in candidates]},
        ensure_ascii=False,
    )
    allowed = set(re.findall(r"\d+(?:\.\d+)?%?", allowed_text))
    observed = set(re.findall(r"\d+(?:\.\d+)?%?", json.dumps(plan, ensure_ascii=False)))
    return observed.issubset(allowed)


def _metric_prompt(metrics: MetricBundle) -> dict[str, Any]:
    return {
        "totalTransactions": metrics.total_transactions,
        "totalReceivable": money_text(metrics.total_receivable),
        "totalCollected": money_text(metrics.total_collected),
        "totalActualDeductions": money_text(metrics.total_actual_deductions),
        "collectionRatePercent": percent_text(metrics.collection_rate_percent),
        "topPaymentMethod": metrics.top_payment_method,
        "topPaymentMethodCount": metrics.top_payment_method_count,
        "period": f"{metrics.period_start} 至 {metrics.period_end}",
    }


def _profile_prompt(profile: ProfileBundle) -> dict[str, Any]:
    return {
        "paymentMethodCounts": profile.payment_method_counts,
        "paymentChannelCounts": profile.payment_channel_counts,
        "durationBins": profile.duration_bins,
        "averageDurationHours": str(profile.average_duration_hours),
        "maxDurationHours": str(profile.max_duration_hours),
        "zeroCollectedNonzeroReceivableCount": profile.zero_collected_nonzero_receivable_count,
    }


def _system_prompt() -> str:
    return (
        "你是停车场经营分析报告 agent。只能基于用户给出的 JSON 事实写报告内容，"
        "不得自行计算或编造数字。返回 JSON 对象，字段为 paymentChannelNarrative、"
        "durationNarrative、selectedCandidateIds、recommendations。"
        "selectedCandidateIds 必须从 candidateObservations 的 id 中选择 2 到 3 个。"
    )


def _selected_observations(
    plan: dict[str, Any],
    fallback: dict[str, Any],
    candidates: list[Candidate],
) -> tuple[list[str], list[str]]:
    candidate_map = {candidate.id: candidate.text for candidate in candidates}
    selected_ids = [candidate_id for candidate_id in plan.get("selectedCandidateIds", []) if candidate_id in candidate_map][:3]
    observations = [candidate_map[candidate_id] for candidate_id in selected_ids]
    if observations:
        return selected_ids, observations
    return fallback["selectedCandidateIds"], fallback["supplementaryObservations"]


def _recommendations_from_plan(plan: dict[str, Any], fallback: dict[str, Any]) -> list[str]:
    recommendations = plan.get("recommendations")
    if not isinstance(recommendations, list) or not recommendations:
        recommendations = fallback["recommendations"]
    return [str(item) for item in recommendations[:4]]
