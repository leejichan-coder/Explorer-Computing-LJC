"""Silence Bias Lab: a Streamlit sensitivity-analysis application."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analysis_engine import (
    build_failure_chain,
    build_html_report,
    clean_dataframe,
    fragility_score,
    group_analysis,
    monte_carlo_simulation,
    recommendations,
    read_csv_bytes,
    response_options,
    scenario_curve,
    summarize_survey,
    tipping_point_details,
)


APP_DIR = Path(__file__).resolve().parent
DEMO_FILE = APP_DIR / "demo_survey.csv"


st.set_page_config(
    page_title="침묵 편향 연구소",
    page_icon="◐",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');

:root {
  --ink: #172554;
  --violet: #5b5bd6;
  --coral: #ff766c;
  --mint: #4ecdc4;
  --paper: #f7f8fc;
}

html, body, [class*="css"] { font-family: 'Noto Sans KR', sans-serif; }
.stApp { background: linear-gradient(180deg, #f8f9fd 0%, #ffffff 34%); }
.block-container { max-width: 1320px; padding-top: 2rem; padding-bottom: 4rem; }

.hero {
  padding: 2.4rem 2.6rem;
  border-radius: 26px;
  background:
    radial-gradient(circle at 88% 22%, rgba(78,205,196,.32), transparent 26%),
    radial-gradient(circle at 76% 76%, rgba(255,118,108,.27), transparent 28%),
    linear-gradient(135deg, #172554, #29236b 62%, #4338a8);
  color: white;
  box-shadow: 0 18px 44px rgba(23,37,84,.18);
  margin-bottom: 1.7rem;
}
.hero-kicker { color: #8ff4e9; font-weight: 800; letter-spacing: .12em; font-size: .82rem; }
.hero h1 { font-size: clamp(2.2rem, 4vw, 4.2rem); line-height: 1.08; margin: .55rem 0 .8rem; }
.hero p { max-width: 760px; color: #e6e8ff; font-size: 1.08rem; line-height: 1.75; }
.hero-tag { display: inline-block; margin: .7rem .4rem 0 0; padding: .38rem .72rem; border: 1px solid rgba(255,255,255,.24); border-radius: 999px; color: #fff; font-size: .85rem; background: rgba(255,255,255,.08); }

.section-title { font-size: 1.5rem; font-weight: 800; color: var(--ink); margin: 1rem 0 .2rem; }
.section-copy { color: #667085; margin-bottom: 1rem; }
.metric-card {
  min-height: 150px; border: 1px solid #e4e7ef; border-radius: 20px; padding: 1.25rem;
  background: rgba(255,255,255,.93); box-shadow: 0 8px 24px rgba(23,37,84,.06);
}
.metric-label { color: #667085; font-size: .88rem; font-weight: 600; }
.metric-value { color: var(--ink); font-size: 2rem; line-height: 1.25; font-weight: 800; margin: .35rem 0; }
.metric-note { color: #8a94a6; font-size: .82rem; }
.risk-high { color: #d9485f; }
.risk-mid { color: #e98934; }
.risk-low { color: #1f9d8f; }

.chain {
  border-left: 4px solid var(--coral); border-radius: 0 14px 14px 0;
  background: #fff6f5; padding: .9rem 1.1rem; margin: .65rem 0; color: #4b3440;
}
.advice {
  border-left: 4px solid var(--mint); border-radius: 0 14px 14px 0;
  background: #f0fbfa; padding: .9rem 1.1rem; margin: .65rem 0; color: #244b49;
}
.notice { background: #f1f4ff; border: 1px solid #dfe4ff; border-radius: 16px; padding: 1rem 1.15rem; color: #39426c; }
[data-testid="stSidebar"] { background: #f1f3fa; border-right: 1px solid #e2e6f0; }
[data-testid="stFileUploader"] { background: white; border-radius: 16px; padding: .4rem; }
div[data-testid="stMetric"] { background: white; border: 1px solid #e4e7ef; padding: 1rem; border-radius: 18px; }
.stDownloadButton button, .stButton button { border-radius: 12px; font-weight: 700; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def load_demo() -> pd.DataFrame:
    return pd.read_csv(DEMO_FILE)


def read_uploaded_csv(uploaded_file) -> pd.DataFrame:
    return read_csv_bytes(uploaded_file.getvalue())


def metric_card(label: str, value: str, note: str, risk_class: str = "") -> None:
    st.markdown(
        f"""<div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value {risk_class}">{value}</div>
        <div class="metric-note">{note}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def chart_layout(fig, height: int = 390):
    fig.update_layout(
        height=height,
        margin=dict(l=22, r=22, t=55, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Noto Sans KR, Arial", color="#344054"),
        legend_title_text="",
        hoverlabel=dict(bgcolor="white"),
    )
    return fig


st.markdown(
    """
<section class="hero">
  <div class="hero-kicker">SILENCE BIAS LAB</div>
  <h1>침묵은 동의가 아닙니다.</h1>
  <p>설문 결과에서 보이지 않는 미응답자의 영향력을 시뮬레이션합니다. 현재 결론이 얼마나 쉽게 뒤집히는지, 어떤 집단의 목소리가 사라졌는지, 결과를 어디까지 신뢰할 수 있는지 확인하세요.</p>
  <span class="hero-tag">미응답 민감도 분석</span>
  <span class="hero-tag">Monte Carlo 시뮬레이션</span>
  <span class="hero-tag">그룹 대표성 진단</span>
</section>
""",
    unsafe_allow_html=True,
)


with st.sidebar:
    st.markdown("## 분석 데이터")
    data_source = st.radio(
        "데이터 선택",
        ["예시 데이터로 체험", "내 CSV 업로드"],
        index=0,
    )
    uploaded = None
    if data_source == "내 CSV 업로드":
        uploaded = st.file_uploader("CSV 파일", type=["csv"])
        st.caption("한 행은 한 사람, 빈 응답은 침묵(미응답)으로 인식합니다.")

    st.markdown("---")
    st.markdown("### 개인정보 보호")
    st.caption("업로드한 데이터는 현재 실행 중인 세션에서만 분석되며 별도로 저장하지 않습니다.")


if data_source == "내 CSV 업로드" and uploaded is None:
    st.markdown('<div class="section-title">분석을 시작할 준비가 되었습니다</div>', unsafe_allow_html=True)
    st.info("왼쪽에서 CSV 파일을 업로드하세요. 먼저 예시 데이터를 선택해 기능을 확인할 수도 있습니다.")
    with st.expander("CSV 파일은 어떻게 준비하나요?"):
        st.markdown(
            """
- 한 행은 설문 대상자 한 명이어야 합니다.
- 분석할 응답 열에서 답하지 않은 사람의 셀은 비워 두세요.
- 그룹 비교를 하려면 학년·소속·역할 같은 열을 포함하세요.
- 이름, 전화번호처럼 분석에 필요 없는 개인정보는 삭제하는 것이 안전합니다.
"""
        )
    st.stop()


try:
    raw_frame = load_demo() if data_source == "예시 데이터로 체험" else read_uploaded_csv(uploaded)
    frame = clean_dataframe(raw_frame)
except Exception as exc:
    st.error(f"데이터를 불러오지 못했습니다: {exc}")
    st.stop()

if frame.empty:
    st.error("CSV 파일에 분석할 행이 없습니다.")
    st.stop()


st.markdown('<div class="section-title">분석 조건 설정</div>', unsafe_allow_html=True)
st.markdown('<div class="section-copy">어떤 응답을 긍정으로 볼지 정하고, 결론이 통과해야 하는 기준을 설정합니다.</div>', unsafe_allow_html=True)

available_response_columns = [
    column for column in frame.columns if 1 <= frame[column].dropna().nunique() <= 20
]
if not available_response_columns:
    st.error("응답 후보 열을 찾지 못했습니다. 값의 종류가 20개 이하인 범주형 열이 필요합니다.")
    st.stop()

default_response_index = (
    available_response_columns.index("policy_support")
    if "policy_support" in available_response_columns
    else 0
)

setup_a, setup_b, setup_c, setup_d = st.columns([1.25, 1.15, 1, 1])
with setup_a:
    response_column = st.selectbox(
        "분석할 응답 열",
        available_response_columns,
        index=default_response_index,
    )

options = response_options(frame[response_column])
if not options:
    st.error("선택한 열에 실제 응답값이 없습니다.")
    st.stop()

preferred_positive = next(
    (value for value in options if value.lower() in {"찬성", "동의", "yes", "support", "agree"}),
    options[0],
)
with setup_b:
    positive_value = st.selectbox(
        "긍정으로 볼 응답",
        options,
        index=options.index(preferred_positive),
    )
with setup_c:
    decision_threshold_percent = st.slider(
        "의사결정 기준",
        min_value=30,
        max_value=80,
        value=50,
        step=1,
        format="%d%%",
    )
    decision_threshold = decision_threshold_percent / 100
with setup_d:
    group_candidates = [
        column
        for column in frame.columns
        if column != response_column and 1 < frame[column].dropna().nunique() <= 15
    ]
    group_default = "department" if "department" in group_candidates else "사용하지 않음"
    group_column = st.selectbox(
        "그룹 비교 열",
        ["사용하지 않음"] + group_candidates,
        index=(["사용하지 않음"] + group_candidates).index(group_default),
    )


try:
    summary = summarize_survey(frame, response_column, positive_value)
    groups = group_analysis(frame, response_column, positive_value, group_column)
    tipping = tipping_point_details(summary, decision_threshold)
    fragility = fragility_score(summary, decision_threshold, groups)
except Exception as exc:
    st.error(f"분석 중 오류가 발생했습니다: {exc}")
    st.stop()


st.markdown('<div class="section-title">보이는 결과와 보이지 않는 위험</div>', unsafe_allow_html=True)
metric_columns = st.columns(4)
risk_class = "risk-high" if fragility["score"] >= 70 else "risk-mid" if fragility["score"] >= 45 else "risk-low"
with metric_columns[0]:
    metric_card("응답률", f"{summary.response_rate:.1%}", f"{summary.total:,}명 중 {summary.responded:,}명 응답")
with metric_columns[1]:
    metric_card("관측 긍정률", f"{summary.observed_positive_rate:.1%}", "응답자만 기준으로 계산")
with metric_columns[2]:
    metric_card("침묵 인원", f"{summary.missing:,}명", f"전체의 {summary.missing_share:.1%}")
with metric_columns[3]:
    metric_card("결론 취약성", f"{fragility['score']}/100", fragility["level"], risk_class)


tab_overview, tab_simulation, tab_groups, tab_report = st.tabs(
    ["결론 진단", "침묵 시뮬레이션", "그룹 대표성", "분석 보고서"]
)


with tab_overview:
    left, right = st.columns([1.05, 1])
    with left:
        gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=fragility["score"],
                number={"suffix": "/100", "font": {"size": 36, "color": "#172554"}},
                title={"text": "결론 취약성", "font": {"size": 18}},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#5b5bd6"},
                    "bgcolor": "#edf0f7",
                    "steps": [
                        {"range": [0, 20], "color": "#dff7f3"},
                        {"range": [20, 45], "color": "#eef4cf"},
                        {"range": [45, 70], "color": "#fff0cf"},
                        {"range": [70, 100], "color": "#ffe1e4"},
                    ],
                    "threshold": {
                        "line": {"color": "#ff5d6c", "width": 4},
                        "thickness": 0.8,
                        "value": fragility["score"],
                    },
                },
            )
        )
        st.plotly_chart(chart_layout(gauge, 350))
        st.markdown(f"<div class='notice'><b>{fragility['level']}</b><br>{fragility['explanation']}</div>", unsafe_allow_html=True)

    with right:
        critical = tipping["critical_probability"]
        if critical is None:
            critical_label = "계산 불가"
            critical_note = "분석할 데이터가 없습니다."
        elif critical <= 0:
            critical_label = "항상 통과"
            critical_note = "침묵 집단이 모두 반대해도 기준을 통과합니다."
        elif critical > 1:
            critical_label = "통과 불가"
            critical_note = "침묵 집단이 모두 찬성해도 기준에 도달하지 못합니다."
        else:
            critical_label = f"{critical:.1%}"
            critical_note = "침묵 집단의 긍정률이 이 값을 넘으면 전체 기준을 통과합니다."

        st.markdown("#### 결론 반전 경계")
        metric_card("침묵 집단에 필요한 긍정률", critical_label, critical_note, "risk-mid")
        st.markdown("#### 실패 경로")
        for chain in build_failure_chain(summary, tipping, groups):
            st.markdown(f"<div class='chain'>{html.escape(chain)}</div>", unsafe_allow_html=True)

    curve = scenario_curve(summary, decision_threshold)
    curve_fig = px.line(
        curve,
        x="silent_support_probability",
        y="final_support_rate",
        color_discrete_sequence=["#5b5bd6"],
        labels={
            "silent_support_probability": "침묵 집단의 가정 긍정률",
            "final_support_rate": "예상 전체 긍정률",
        },
        title="침묵 집단에 대한 가정이 결론을 어떻게 바꾸는가",
    )
    curve_fig.add_hline(
        y=decision_threshold,
        line_dash="dash",
        line_color="#ff766c",
        annotation_text=f"의사결정 기준 {decision_threshold:.0%}",
    )
    if critical is not None and 0 <= critical <= 1:
        curve_fig.add_vline(
            x=critical,
            line_dash="dot",
            line_color="#4ecdc4",
            annotation_text="결론 반전 경계",
        )
    curve_fig.update_xaxes(tickformat=".0%")
    curve_fig.update_yaxes(tickformat=".0%", range=[0, 1])
    st.plotly_chart(chart_layout(curve_fig, 430))


with tab_simulation:
    st.markdown("### 가정을 하나의 숫자가 아닌 범위로 검사합니다")
    st.caption("침묵 집단의 실제 의견을 예측하는 것이 아니라, 가정이 흔들릴 때 결론이 얼마나 살아남는지 확인합니다.")

    control_a, control_b, control_c = st.columns(3)
    with control_a:
        silent_support_percent = st.slider(
            "침묵 집단의 예상 긍정률",
            min_value=0,
            max_value=100,
            value=40,
            step=1,
            format="%d%%",
        )
        silent_support = silent_support_percent / 100
    with control_b:
        uncertainty_percent = st.slider(
            "가정의 불확실성",
            min_value=0,
            max_value=100,
            value=55,
            step=5,
            format="%d%%",
        )
        uncertainty = uncertainty_percent / 100
    with control_c:
        iterations = st.select_slider(
            "시뮬레이션 횟수",
            options=[1000, 3000, 5000, 10000],
            value=5000,
        )

    simulation = monte_carlo_simulation(
        summary,
        silent_support,
        uncertainty,
        decision_threshold,
        iterations=iterations,
    )

    sim_metrics = st.columns(4)
    sim_metrics[0].metric("기준 통과 확률", f"{simulation['pass_probability']:.1%}")
    sim_metrics[1].metric("예상 전체 긍정률", f"{simulation['mean_final_rate']:.1%}")
    sim_metrics[2].metric("보수적 결과 (5%)", f"{simulation['p05']:.1%}")
    sim_metrics[3].metric("낙관적 결과 (95%)", f"{simulation['p95']:.1%}")

    distribution = pd.DataFrame({"final_support_rate": simulation["final_rates"]})
    hist = px.histogram(
        distribution,
        x="final_support_rate",
        nbins=35,
        color_discrete_sequence=["#5b5bd6"],
        labels={"final_support_rate": "시뮬레이션된 전체 긍정률", "count": "횟수"},
        title="가능한 최종 결과의 분포",
    )
    hist.add_vline(
        x=decision_threshold,
        line_dash="dash",
        line_color="#ff766c",
        annotation_text="의사결정 기준",
    )
    hist.update_xaxes(tickformat=".0%", range=[0, 1])
    st.plotly_chart(chart_layout(hist, 430))

    survival_color = "#1f9d8f" if simulation["pass_probability"] >= 0.8 else "#e98934" if simulation["pass_probability"] >= 0.4 else "#d9485f"
    st.markdown(
        f"<div class='notice'><b style='color:{survival_color}'>결론 생존 확률 {simulation['pass_probability']:.1%}</b><br>"
        f"현재 가정에서는 전체 긍정률의 90% 범위가 {simulation['p05']:.1%}부터 {simulation['p95']:.1%}까지입니다.</div>",
        unsafe_allow_html=True,
    )


with tab_groups:
    if groups.empty:
        st.info("분석 조건에서 그룹 비교 열을 선택하면 집단별 응답률과 침묵 영향력을 확인할 수 있습니다.")
    else:
        st.markdown("### 누가 말했고, 누가 보이지 않았는가")
        display_groups = groups.copy()
        response_bar = px.bar(
            display_groups.sort_values("response_rate"),
            x="response_rate",
            y="group",
            orientation="h",
            color="silent_leverage",
            color_continuous_scale=["#4ecdc4", "#ffe0a3", "#ff766c"],
            labels={
                "response_rate": "응답률",
                "group": "그룹",
                "silent_leverage": "침묵 영향력",
            },
            title="그룹별 응답률",
        )
        response_bar.update_xaxes(tickformat=".0%", range=[0, 1])
        st.plotly_chart(chart_layout(response_bar, max(360, 74 * len(groups))))

        bubble = px.scatter(
            display_groups,
            x="response_rate",
            y="observed_positive_rate",
            size="population",
            color="silent_leverage",
            hover_name="group",
            size_max=60,
            color_continuous_scale=["#4ecdc4", "#ffe0a3", "#ff766c"],
            labels={
                "response_rate": "응답률",
                "observed_positive_rate": "관측 긍정률",
                "silent_leverage": "침묵 영향력",
                "population": "대상 인원",
            },
            title="대표성 지도 — 왼쪽에 있을수록 목소리가 적게 반영됨",
        )
        bubble.update_xaxes(tickformat=".0%", range=[0, 1.03])
        bubble.update_yaxes(tickformat=".0%", range=[0, 1.03])
        st.plotly_chart(chart_layout(bubble, 450))

        table = display_groups.rename(
            columns={
                "group": "그룹",
                "population": "대상 인원",
                "responded": "응답",
                "silent": "침묵",
                "response_rate": "응답률",
                "observed_positive_rate": "관측 긍정률",
                "silent_leverage": "침묵 영향력",
            }
        )
        st.dataframe(
            table.style.format({"응답률": "{:.1%}", "관측 긍정률": "{:.1%}", "침묵 영향력": "{:.1%}"}),
            width="stretch",
            hide_index=True,
        )


with tab_report:
    if "simulation" not in locals():
        simulation = monte_carlo_simulation(
            summary,
            0.40,
            0.55,
            decision_threshold,
            iterations=5000,
        )

    chains = build_failure_chain(summary, tipping, groups)
    advice = recommendations(summary, tipping, groups)
    st.markdown("### 결론을 확정하기 전에 할 일")
    for item in advice:
        st.markdown(f"<div class='advice'>{html.escape(item)}</div>", unsafe_allow_html=True)

    report_title = st.text_input("보고서 제목", value="침묵 편향 민감도 분석 보고서")
    report_html = build_html_report(
        report_title,
        response_column,
        positive_value,
        decision_threshold,
        summary,
        tipping,
        fragility,
        simulation,
        chains,
        advice,
    )

    download_a, download_b = st.columns(2)
    with download_a:
        st.download_button(
            "HTML 분석 보고서 다운로드",
            data=report_html.encode("utf-8"),
            file_name="silence_bias_report.html",
            mime="text/html",
            width="stretch",
        )
    with download_b:
        results_frame = pd.DataFrame(
            [
                {
                    "total": summary.total,
                    "responded": summary.responded,
                    "silent": summary.missing,
                    "response_rate": summary.response_rate,
                    "observed_positive_rate": summary.observed_positive_rate,
                    "fragility_score": fragility["score"],
                    "simulation_pass_probability": simulation["pass_probability"],
                    "simulation_p05": simulation["p05"],
                    "simulation_p95": simulation["p95"],
                }
            ]
        )
        st.download_button(
            "핵심 결과 CSV 다운로드",
            data=results_frame.to_csv(index=False).encode("utf-8-sig"),
            file_name="silence_bias_results.csv",
            mime="text/csv",
            width="stretch",
        )

    with st.expander("분석 방법과 한계"):
        st.markdown(
            """
**분석 방법**

- 빈 응답을 침묵 집단으로 분류합니다.
- 침묵 집단의 긍정률을 0%부터 100%까지 바꾸어 결론 반전 지점을 계산합니다.
- Monte Carlo 시뮬레이션으로 가정 자체의 불확실성까지 반영합니다.
- 그룹별 응답률 차이와 관측 긍정률 차이를 결론 취약성 점수에 반영합니다.

**한계**

- 미응답자의 실제 의견을 맞히는 예측 도구가 아닙니다.
- 업로드 데이터가 모집단 전체를 포함하지 않으면 표본추출 편향은 별도로 검토해야 합니다.
- 취약성 점수는 위험을 비교하기 위한 진단 지표이며 통계적 진실을 보장하지 않습니다.
"""
        )


st.markdown("---")
st.caption("침묵 편향 연구소 · 설문 결과가 누구의 목소리를 놓쳤는지 확인하는 의사결정 안전장치")
