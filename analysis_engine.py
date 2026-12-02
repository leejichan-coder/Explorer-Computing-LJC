"""Core analysis functions for Silence Bias Lab."""

from __future__ import annotations

import html
import math
from dataclasses import dataclass
from io import BytesIO
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SurveySummary:
    total: int
    responded: int
    missing: int
    positive: int
    negative: int
    response_rate: float
    observed_positive_rate: float
    missing_share: float


def clean_dataframe(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a safe copy with normalized headers and blank cells as missing."""
    cleaned = frame.copy()
    cleaned.columns = [str(column).strip() for column in cleaned.columns]
    duplicate_columns = cleaned.columns[cleaned.columns.duplicated()].tolist()
    if duplicate_columns:
        names = ", ".join(sorted(set(duplicate_columns)))
        raise ValueError(f"중복된 열 이름이 있습니다: {names}")

    for column in cleaned.select_dtypes(include=["object", "string"]).columns:
        cleaned[column] = cleaned[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )
        cleaned[column] = cleaned[column].replace(r"^\s*$", np.nan, regex=True)
    return cleaned


def read_csv_bytes(
    raw: bytes,
    max_rows: int = 200_000,
    max_columns: int = 100,
) -> pd.DataFrame:
    """Read common Korean CSV encodings and enforce resource limits."""
    if not raw:
        raise ValueError("CSV 파일이 비어 있습니다.")

    parsing_errors = []
    for encoding in ("utf-8-sig", "utf-8", "cp949", "euc-kr"):
        try:
            frame = pd.read_csv(
                BytesIO(raw),
                encoding=encoding,
                nrows=max_rows + 1,
                on_bad_lines="error",
            )
        except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
            parsing_errors.append(f"{encoding}: {type(exc).__name__}")
            continue

        if len(frame) > max_rows:
            raise ValueError(f"행 수가 너무 많습니다. 최대 {max_rows:,}행까지 분석할 수 있습니다.")
        if len(frame.columns) > max_columns:
            raise ValueError(f"열 수가 너무 많습니다. 최대 {max_columns:,}열까지 분석할 수 있습니다.")
        return frame

    error_summary = ", ".join(parsing_errors)
    raise ValueError(
        "CSV 파일을 읽지 못했습니다. UTF-8 또는 CP949 형식과 열 구분자를 확인하세요. "
        f"({error_summary})"
    )


def response_options(series: pd.Series) -> List[str]:
    """Return display-safe unique response values."""
    values = series.dropna().astype(str).str.strip()
    return sorted(value for value in values.unique().tolist() if value)


def summarize_survey(
    frame: pd.DataFrame,
    response_column: str,
    positive_value: Any,
) -> SurveySummary:
    if response_column not in frame.columns:
        raise KeyError(f"응답 열을 찾을 수 없습니다: {response_column}")

    series = frame[response_column]
    responded_mask = series.notna()
    positive_mask = responded_mask & (series.astype(str) == str(positive_value))

    total = int(len(frame))
    responded = int(responded_mask.sum())
    positive = int(positive_mask.sum())
    missing = total - responded
    negative = responded - positive

    return SurveySummary(
        total=total,
        responded=responded,
        missing=missing,
        positive=positive,
        negative=negative,
        response_rate=_safe_divide(responded, total),
        observed_positive_rate=_safe_divide(positive, responded),
        missing_share=_safe_divide(missing, total),
    )


def critical_silent_probability(
    summary: SurveySummary,
    decision_threshold: float,
) -> Optional[float]:
    """Return silent-group support needed for the full population to pass."""
    if summary.total == 0:
        return None
    required_total_positive = decision_threshold * summary.total
    if summary.missing == 0:
        return 0.0 if summary.positive >= required_total_positive else 1.0
    return (required_total_positive - summary.positive) / summary.missing


def tipping_point_details(
    summary: SurveySummary,
    decision_threshold: float,
) -> Dict[str, Any]:
    required = math.ceil(decision_threshold * summary.total - 1e-12)
    needed_from_silent = max(0, required - summary.positive)
    possible = needed_from_silent <= summary.missing
    critical = critical_silent_probability(summary, decision_threshold)

    if summary.missing == 0:
        status = "응답 누락 없음"
    elif critical is not None and critical <= 0:
        status = "침묵 응답과 관계없이 기준 통과"
    elif critical is not None and critical > 1:
        status = "침묵 응답이 모두 찬성해도 기준 미달"
    else:
        status = "침묵 응답에 따라 결론이 바뀔 수 있음"

    return {
        "required_total_positive": required,
        "needed_positive_from_silent": needed_from_silent,
        "possible": possible,
        "critical_probability": critical,
        "status": status,
    }


def scenario_curve(
    summary: SurveySummary,
    decision_threshold: float,
    steps: int = 101,
) -> pd.DataFrame:
    probabilities = np.linspace(0.0, 1.0, steps)
    if summary.total == 0:
        final_rates = np.zeros_like(probabilities)
    else:
        final_rates = (
            summary.positive + probabilities * summary.missing
        ) / summary.total
    return pd.DataFrame(
        {
            "silent_support_probability": probabilities,
            "final_support_rate": final_rates,
            "decision_threshold": decision_threshold,
            "passes": final_rates >= decision_threshold,
        }
    )


def monte_carlo_simulation(
    summary: SurveySummary,
    assumed_silent_support: float,
    uncertainty: float,
    decision_threshold: float,
    iterations: int = 5000,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Simulate unknown responses with uncertainty around the user's assumption."""
    if summary.total == 0:
        raise ValueError("분석할 행이 없습니다.")
    if not 0 <= assumed_silent_support <= 1:
        raise ValueError("침묵 집단 찬성 확률은 0과 1 사이여야 합니다.")
    if not 0 <= uncertainty <= 1:
        raise ValueError("불확실성은 0과 1 사이여야 합니다.")
    if iterations < 100:
        raise ValueError("시뮬레이션 횟수는 100회 이상이어야 합니다.")

    rng = np.random.default_rng(seed)
    if summary.missing == 0:
        final_rates = np.full(iterations, summary.positive / summary.total)
        sampled_probabilities = np.full(iterations, assumed_silent_support)
    else:
        concentration = 4.0 + (1.0 - uncertainty) * 196.0
        mean = min(max(assumed_silent_support, 0.001), 0.999)
        alpha = mean * concentration
        beta = (1.0 - mean) * concentration
        sampled_probabilities = rng.beta(alpha, beta, size=iterations)
        silent_positive = rng.binomial(summary.missing, sampled_probabilities)
        final_rates = (summary.positive + silent_positive) / summary.total

    quantiles = np.quantile(final_rates, [0.05, 0.25, 0.5, 0.75, 0.95])
    return {
        "final_rates": final_rates,
        "sampled_probabilities": sampled_probabilities,
        "pass_probability": float(np.mean(final_rates >= decision_threshold)),
        "mean_final_rate": float(np.mean(final_rates)),
        "p05": float(quantiles[0]),
        "p25": float(quantiles[1]),
        "median": float(quantiles[2]),
        "p75": float(quantiles[3]),
        "p95": float(quantiles[4]),
    }


def group_analysis(
    frame: pd.DataFrame,
    response_column: str,
    positive_value: Any,
    group_column: Optional[str],
) -> pd.DataFrame:
    if not group_column or group_column == "사용하지 않음":
        return pd.DataFrame()
    if group_column not in frame.columns:
        raise KeyError(f"그룹 열을 찾을 수 없습니다: {group_column}")

    working = frame[[group_column, response_column]].copy()
    working[group_column] = working[group_column].fillna("(그룹 정보 없음)").astype(str)
    rows: List[Dict[str, Any]] = []

    for group_name, group in working.groupby(group_column, dropna=False, sort=True):
        summary = summarize_survey(group, response_column, positive_value)
        rows.append(
            {
                "group": str(group_name),
                "population": summary.total,
                "responded": summary.responded,
                "silent": summary.missing,
                "response_rate": summary.response_rate,
                "observed_positive_rate": summary.observed_positive_rate,
                "silent_leverage": summary.missing_share,
            }
        )
    return pd.DataFrame(rows)


def fragility_score(
    summary: SurveySummary,
    decision_threshold: float,
    groups: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Calculate a transparent 0-100 conclusion-fragility score."""
    missing_risk = summary.missing_share
    critical = critical_silent_probability(summary, decision_threshold)

    if summary.missing == 0 or critical is None or critical < 0 or critical > 1:
        tipping_risk = 0.0
    else:
        tipping_risk = max(0.0, 1.0 - abs(critical - 0.5) / 0.5)

    response_gap = 0.0
    support_gap = 0.0
    if groups is not None and not groups.empty:
        response_gap = float(groups["response_rate"].max() - groups["response_rate"].min())
        valid_support = groups.loc[groups["responded"] > 0, "observed_positive_rate"]
        if len(valid_support) > 1:
            support_gap = float(valid_support.max() - valid_support.min())

    score = round(
        100
        * (
            0.45 * missing_risk
            + 0.30 * tipping_risk
            + 0.15 * response_gap
            + 0.10 * support_gap
        )
    )
    score = int(min(max(score, 0), 100))

    if score >= 70:
        level = "매우 취약"
        explanation = "침묵 집단에 대한 가정이 조금만 달라져도 결론이 바뀔 가능성이 큽니다."
    elif score >= 45:
        level = "주의 필요"
        explanation = "현재 결론을 사용할 수 있지만, 침묵 집단을 고려한 추가 검증이 필요합니다."
    elif score >= 20:
        level = "비교적 안정"
        explanation = "일부 위험 요소가 있으나 결론은 비교적 안정적입니다."
    else:
        level = "안정"
        explanation = "현재 데이터에서는 침묵 편향으로 결론이 뒤집힐 위험이 낮습니다."

    return {
        "score": score,
        "level": level,
        "explanation": explanation,
        "components": {
            "missing_risk": missing_risk,
            "tipping_risk": tipping_risk,
            "response_gap": response_gap,
            "support_gap": support_gap,
        },
    }


def build_failure_chain(
    summary: SurveySummary,
    tipping: Dict[str, Any],
    groups: pd.DataFrame,
) -> List[str]:
    chains: List[str] = []
    if summary.missing > 0:
        chains.append(
            f"전체 {summary.total}명 중 {summary.missing}명 침묵 → "
            f"미응답자 의견 미확인 → 전체 의견으로 일반화할 때 편향 위험"
        )

    critical = tipping.get("critical_probability")
    if critical is not None and 0 <= critical <= 1:
        chains.append(
            f"침묵 집단 찬성률이 {critical:.1%}를 경계로 이동 → "
            "의사결정 기준 통과 여부 반전"
        )

    if not groups.empty:
        weakest = groups.sort_values("response_rate").iloc[0]
        chains.append(
            f"'{weakest['group']}' 그룹 응답률 {weakest['response_rate']:.1%} → "
            "특정 집단의 목소리 과소대표 → 그룹 간 비교 왜곡 가능"
        )
    return chains


def recommendations(
    summary: SurveySummary,
    tipping: Dict[str, Any],
    groups: pd.DataFrame,
) -> List[str]:
    items: List[str] = []
    if summary.response_rate < 0.6:
        items.append("전체 응답률이 60% 미만입니다. 결과 확정 전에 추가 응답 기간을 운영하세요.")
    elif summary.response_rate < 0.8:
        items.append("미응답자에게 한 번 더 안내하고, 응답자·미응답자의 특성 차이를 확인하세요.")

    critical = tipping.get("critical_probability")
    if critical is not None and 0.35 <= critical <= 0.65:
        items.append("결론 반전 경계가 50% 부근입니다. 단일 결론 대신 시나리오 범위를 함께 보고하세요.")

    if not groups.empty:
        gap = float(groups["response_rate"].max() - groups["response_rate"].min())
        if gap >= 0.2:
            weakest = groups.sort_values("response_rate").iloc[0]["group"]
            items.append(f"응답률이 가장 낮은 '{weakest}' 그룹을 대상으로 보완 조사를 진행하세요.")

    if not items:
        items.append("현재 결론은 비교적 안정적입니다. 그래도 응답률과 가정값을 결과와 함께 공개하세요.")
    items.append("침묵 집단의 실제 의견을 단정하지 말고, 분석 결과를 가능한 범위로 표현하세요.")
    return items


def build_html_report(
    title: str,
    response_column: str,
    positive_value: str,
    threshold: float,
    summary: SurveySummary,
    tipping: Dict[str, Any],
    fragility: Dict[str, Any],
    simulation: Dict[str, Any],
    chains: Sequence[str],
    advice: Sequence[str],
) -> str:
    def list_items(values: Sequence[str]) -> str:
        return "".join(f"<li>{html.escape(value)}</li>" for value in values)

    critical = tipping.get("critical_probability")
    critical_text = "해당 없음" if critical is None else f"{critical:.1%}"
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; max-width: 900px; margin: 40px auto; line-height: 1.65; color: #18212f; }}
    h1, h2 {{ color: #172554; }}
    .card {{ background: #f4f7fb; border-left: 5px solid #5b5bd6; padding: 18px; margin: 16px 0; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d8dee9; padding: 10px; text-align: left; }}
    th {{ background: #edf1f7; }}
  </style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p>침묵 편향 연구소에서 생성한 민감도 분석 보고서입니다.</p>
  <div class="card"><strong>결론 취약성:</strong> {fragility['score']}/100 · {html.escape(fragility['level'])}</div>
  <h2>분석 설정</h2>
  <table>
    <tr><th>응답 열</th><td>{html.escape(response_column)}</td></tr>
    <tr><th>긍정 응답</th><td>{html.escape(str(positive_value))}</td></tr>
    <tr><th>의사결정 기준</th><td>{threshold:.1%}</td></tr>
  </table>
  <h2>핵심 결과</h2>
  <table>
    <tr><th>전체 인원</th><td>{summary.total:,}</td></tr>
    <tr><th>응답 / 침묵</th><td>{summary.responded:,} / {summary.missing:,}</td></tr>
    <tr><th>관측 긍정률</th><td>{summary.observed_positive_rate:.1%}</td></tr>
    <tr><th>결론 반전 경계</th><td>침묵 집단 긍정률 {critical_text}</td></tr>
    <tr><th>시뮬레이션 기준 통과 확률</th><td>{simulation['pass_probability']:.1%}</td></tr>
    <tr><th>예상 전체 긍정률 90% 범위</th><td>{simulation['p05']:.1%} – {simulation['p95']:.1%}</td></tr>
  </table>
  <h2>실패 경로</h2><ul>{list_items(chains)}</ul>
  <h2>권고 사항</h2><ul>{list_items(advice)}</ul>
  <p><small>주의: 이 결과는 미응답자의 실제 의견을 예측한 것이 아니라, 가정 변화에 대한 결론의 민감도를 보여줍니다.</small></p>
</body>
</html>"""


def _safe_divide(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator else 0.0
