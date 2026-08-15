"""Streamlit presentation layer for the V1 AI-native equity workflow。"""

from __future__ import annotations

import html
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

try:
    import pandas as pd
    import streamlit as st
except ModuleNotFoundError as exc:  # pragma: no cover - 由本地启动环境触发
    raise SystemExit(
        "Dashboard dependencies are missing. Run: python -m pip install -r requirements.txt"
    ) from exc

from ai_equity_analysis.dashboard import (
    HUMAN_REVIEW_ITEMS,
    PERCENT_METRICS,
    build_research_validation,
    dcf_scenario_view,
    financial_series,
    format_metric,
    historical_metric_rows,
    latest_metric,
    load_dashboard_artifacts,
    metric_label,
    optional_float,
    transform_finding_cards,
)


st.set_page_config(
    page_title="CL Equity Analysis | V1 Workflow",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
:root {
  --ink: #17202a;
  --muted: #667085;
  --line: #e5e9ef;
  --paper: #ffffff;
  --wash: #f6f8fa;
  --navy: #17365d;
  --blue: #386a9f;
  --amber: #a26716;
  --red: #a33a3a;
}
.stApp { background: #fbfcfd; color: var(--ink); }
.block-container { max-width: 1240px; padding-top: 2.2rem; padding-bottom: 5rem; }
h1, h2, h3 { color: var(--ink); letter-spacing: -0.025em; }
h2 { border-top: 1px solid var(--line); padding-top: 2.3rem; margin-top: 3.2rem !important; }
[data-testid="stMetric"] {
  background: var(--paper); border: 1px solid var(--line); border-radius: 12px;
  padding: 0.9rem 1rem; box-shadow: 0 5px 18px rgba(23,54,93,.04);
}
[data-testid="stMetricLabel"] { color: var(--muted); }
[data-testid="stMetricValue"] { color: var(--ink); font-size: 1.55rem; }
.eyebrow { color: var(--blue); font-size: .77rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
.hero { padding: 1.35rem 0 .4rem; }
.hero h1 { font-size: 2.75rem; margin: .25rem 0 .3rem; }
.hero p { color: var(--muted); font-size: 1.04rem; max-width: 780px; line-height: 1.65; }
.navigation { display:flex; flex-wrap:wrap; gap:.45rem; margin: 1.2rem 0 1.8rem; }
.navigation a { color:var(--navy)!important; background:#eef3f8; border:1px solid #dce5ee; border-radius:999px; padding:.42rem .78rem; text-decoration:none; font-size:.82rem; font-weight:600; }
.workflow { display:grid; grid-template-columns:repeat(7,1fr); gap:.45rem; margin:1.3rem 0 1.8rem; }
.workflow span { text-align:center; padding:.72rem .3rem; background:var(--paper); border:1px solid var(--line); border-radius:9px; color:var(--navy); font-size:.78rem; font-weight:650; }
.section-kicker { color:var(--blue); font-size:.74rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase; margin-bottom:-.45rem; }
.subtle { color:var(--muted); font-size:.88rem; }
.finding-card { background:var(--paper); border:1px solid var(--line); border-left:4px solid var(--blue); border-radius:11px; padding:1rem 1.05rem; min-height:206px; margin-bottom:.7rem; box-shadow:0 4px 14px rgba(23,54,93,.035); }
.finding-card.high { border-left-color:var(--red); }
.finding-card.medium { border-left-color:var(--amber); }
.finding-top { display:flex; justify-content:space-between; gap:.5rem; align-items:center; }
.finding-title { font-size:1rem; font-weight:700; color:var(--ink); }
.badge { display:inline-block; border-radius:999px; padding:.22rem .55rem; background:#eef3f8; color:var(--navy); font-size:.67rem; font-weight:750; letter-spacing:.04em; text-transform:uppercase; }
.badge.high { background:#f9eaea; color:#8d2f2f; }
.badge.medium { background:#fff3dc; color:#8a5a12; }
.finding-value { font-size:1.65rem; font-weight:720; margin:.8rem 0 .7rem; }
.reference { color:var(--muted); font-size:.78rem; line-height:1.55; }
.validation-banner { border:1px solid #bed2e5; background:#eef5fb; border-radius:10px; padding:.85rem 1rem; color:var(--navy); font-size:.82rem; font-weight:700; letter-spacing:.035em; }
.assumption-banner { border:1px solid #e2bd77; background:#fff8e9; border-radius:10px; padding:1rem 1.1rem; color:#714c13; font-weight:750; letter-spacing:.025em; }
.review-card { background:var(--paper); border:1px solid var(--line); border-radius:10px; padding:.9rem 1rem; min-height:92px; }
.review-owner { color:var(--amber); font-size:.68rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase; }
.footer-note { margin-top:3rem; padding:1.2rem; border-top:1px solid var(--line); color:var(--muted); font-size:.8rem; text-align:center; }
@media (max-width: 900px) { .workflow { grid-template-columns:repeat(2,1fr); } .hero h1 { font-size:2.1rem; } }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_artifacts() -> object:
    return load_dashboard_artifacts(ROOT / "outputs")


def section_anchor(identifier: str) -> None:
    st.markdown(f'<div id="{identifier}"></div>', unsafe_allow_html=True)


def safe(value: object) -> str:
    return html.escape(str(value))


def render_kpis(items: list[tuple[str, str, str | None]], columns: int = 4) -> None:
    for offset in range(0, len(items), columns):
        cols = st.columns(columns)
        for column, (label, value, help_text) in zip(cols, items[offset : offset + columns]):
            column.metric(label, value, help=help_text)


def difference_label(metric: str, value: float | None) -> str:
    if value is None:
        return ""
    if metric in PERCENT_METRICS:
        return f"{value * 100:+.1f}pp"
    return f"{value:+.2f}x"


artifacts = load_artifacts()

st.markdown(
    """
<div class="hero">
  <div class="eyebrow">AI-Native Equity Analysis Workflow · V1</div>
  <h1>Colgate-Palmolive <span style="color:#667085;font-weight:500">CL</span></h1>
  <p>Python handles deterministic financial analysis. AI organizes official evidence. Human review owns normalization, assumptions and the final valuation judgment.</p>
</div>
<div class="navigation">
  <a href="#snapshot">Snapshot</a><a href="#historical">Historical</a><a href="#peers">Peers</a>
  <a href="#findings">Findings</a><a href="#research">AI Research</a><a href="#dcf">DCF</a><a href="#human-review">Human Review</a>
</div>
<div class="workflow">
  <span>Data</span><span>Metrics</span><span>Peer Comparison</span><span>Findings</span><span>AI Evidence</span><span>DCF</span><span>Human Review</span>
</div>
""",
    unsafe_allow_html=True,
)

if artifacts.issues:
    with st.expander(f"Artifact health · {len(artifacts.issues)} issue(s)", expanded=True):
        for issue in artifacts.issues:
            st.error(issue)
        st.caption("Sections with available artifacts remain viewable; no missing value is inferred.")

# Executive Snapshot
section_anchor("snapshot")
st.markdown('<div class="section-kicker">01 · Decision surface</div>', unsafe_allow_html=True)
st.header("Executive Snapshot")
latest_period_row = latest_metric(artifacts.metric_rows, "revenue_growth")
latest_period = latest_period_row.get("period", "Unavailable") if latest_period_row else "Unavailable"
dcf = artifacts.dcf or {}
current_price = optional_float(dcf.get("historical_anchors", {}).get("current_price"))
scenarios = dcf_scenario_view(dcf)
base_scenario = next((item for item in scenarios if item["scenario"] == "Base"), None)

snapshot_metrics = []
for label, name in (
    ("Revenue Growth", "revenue_growth"),
    ("Operating Margin", "operating_margin"),
    ("ROIC", "roic"),
    ("Free Cash Flow", "fcf"),
    ("Net Debt / EBITDA", "net_debt_to_ebitda"),
    ("P/E", "pe"),
):
    row = latest_metric(artifacts.metric_rows, name)
    snapshot_metrics.append(
        (label, format_metric(name, row.get("value") if row else None, row.get("status", "") if row else "unavailable"), None)
    )
render_kpis(
    [
        ("Latest reporting period", latest_period, "Latest TTM period available in metric artifacts"),
        ("Current price", f"${current_price:.2f}" if current_price is not None else "Unavailable", "DCF sample price observation"),
        *snapshot_metrics[:2],
        *snapshot_metrics[2:],
        ("DCF Base Value", base_scenario["implied_value_label"] if base_scenario else "Unavailable", "Sample, user-supplied assumptions"),
    ],
    columns=4,
)
finding_cards = transform_finding_cards(artifacts.finding_rows)
high_count = sum(card["severity"] == "high" for card in finding_cards)
render_kpis(
    [
        ("Finding candidates", str(len(finding_cards)), "Deterministic finding candidates"),
        ("High severity", str(high_count), "Materiality priority, not good/bad"),
        ("Human Review items", str(len(HUMAN_REVIEW_ITEMS)), "Judgments intentionally retained by the analyst"),
    ],
    columns=3,
)

# Historical Performance
section_anchor("historical")
st.markdown('<div class="section-kicker">02 · Deterministic trends</div>', unsafe_allow_html=True)
st.header("Historical Performance")
st.caption("FY2021–FY2025 plus latest TTM where the production metric artifact provides it.")
chart_left, chart_right = st.columns(2)
revenue = financial_series(artifacts.financial_rows, "revenue")
fcf_rows = historical_metric_rows(artifacts.metric_rows, ("fcf",))
dollar_rows = revenue + [
    {"period": row["period"], "metric": row["label"], "value": row["value"]}
    for row in fcf_rows
    if row["frequency"] == "annual"
]
with chart_left:
    st.subheader("Revenue and FCF")
    if dollar_rows:
        dollar_frame = pd.DataFrame(dollar_rows)
        dollar_frame["value"] = dollar_frame["value"] / 1_000_000_000
        st.line_chart(dollar_frame, x="period", y="value", color="metric", height=290)
        st.caption("USD billions · annual periods")
    else:
        st.warning("Revenue / FCF artifacts unavailable.")
with chart_right:
    st.subheader("Growth and margins")
    percent_rows = historical_metric_rows(
        artifacts.metric_rows,
        ("revenue_growth", "gross_margin", "operating_margin", "net_margin"),
    )
    if percent_rows:
        percent_frame = pd.DataFrame(percent_rows)
        percent_frame["value"] = percent_frame["value"] * 100
        percent_frame["period_label"] = percent_frame.apply(
            lambda row: f"{row['period']}{' · TTM' if row['frequency'] == 'ttm' else ''}", axis=1
        )
        st.line_chart(percent_frame, x="period_label", y="value", color="label", height=290)
        st.caption("Percent · TTM is explicitly labeled")
    else:
        st.warning("Growth / margin artifacts unavailable.")

historical_names = (
    "revenue_growth",
    "gross_margin",
    "operating_margin",
    "net_margin",
    "roic",
    "fcf",
    "cfo_to_net_income",
    "net_debt_to_ebitda",
)
history = historical_metric_rows(artifacts.metric_rows, historical_names)
if history:
    history_display = pd.DataFrame(history)
    history_display["Period"] = history_display.apply(
        lambda row: f"{row['period']}{' · TTM' if row['frequency'] == 'ttm' else ''}", axis=1
    )
    history_display["Value"] = history_display.apply(
        lambda row: format_metric(row["metric"], row["value"]), axis=1
    )
    history_table = history_display.pivot(index="Period", columns="label", values="Value").reset_index()
    st.dataframe(history_table, hide_index=True, width="stretch")

# Peer Comparison
section_anchor("peers")
st.markdown('<div class="section-kicker">03 · Relative context</div>', unsafe_allow_html=True)
st.header("Peer Comparison")
st.markdown("**Core quantitative peers:** `PG` · `CHD` · `KVUE` &nbsp;&nbsp; **Reference peers:** `CLX` · `KMB` *(context only; excluded from quantitative median)*")
peer_metrics = (
    "revenue_growth",
    "operating_margin",
    "roic",
    "net_debt_to_ebitda",
    "pe",
    "ev_to_ebitda",
    "ev_to_sales",
    "fcf_yield",
)
selected_peer_metric = st.selectbox(
    "Inspect metric",
    peer_metrics,
    format_func=metric_label,
    label_visibility="collapsed",
)
selected_rows = [
    row
    for row in artifacts.peer_rows
    if row.get("metric") == selected_peer_metric and row.get("status") == "available"
]
peer_left, peer_right = st.columns([1.05, 1.45])
with peer_left:
    if selected_rows:
        chart = pd.DataFrame(
            {
                "Company": [row["ticker"] for row in selected_rows],
                metric_label(selected_peer_metric): [float(row["value"]) for row in selected_rows],
            }
        ).set_index("Company")
        st.bar_chart(chart, height=300)
        median_value = optional_float(selected_rows[0].get("peer_median"))
        st.caption(
            f"Peer median: {format_metric(selected_peer_metric, median_value)} · Values are descriptive, not rated good/bad."
        )
    else:
        st.warning("Selected peer metric is unavailable.")
with peer_right:
    compact_rows = []
    for metric in peer_metrics:
        cl_row = next(
            (
                row
                for row in artifacts.peer_rows
                if row.get("ticker") == "CL" and row.get("metric") == metric
            ),
            None,
        )
        if cl_row:
            compact_rows.append(
                {
                    "Metric": metric_label(metric),
                    "CL": format_metric(metric, cl_row.get("value"), cl_row.get("status", "")),
                    "Peer median": format_metric(metric, cl_row.get("peer_median")),
                    "CL − median": difference_label(metric, optional_float(cl_row.get("cl_vs_peer_median"))),
                    "Peers": cl_row.get("peer_count", ""),
                }
            )
    if compact_rows:
        st.dataframe(pd.DataFrame(compact_rows), hide_index=True, width="stretch", height=318)

# Finding Cards
section_anchor("findings")
st.markdown('<div class="section-kicker">04 · What deserves investigation</div>', unsafe_allow_html=True)
st.header("Finding Candidates")
st.caption("Deterministic signals only. Severity reflects materiality thresholds—not investment direction.")
for offset in range(0, len(finding_cards), 2):
    columns = st.columns(2)
    for column, card in zip(columns, finding_cards[offset : offset + 2]):
        references = []
        if card["historical_reference"]:
            references.append(
                f"Historical: {safe(card['historical_reference'])} ({safe(difference_label(card['metric'], card['historical_difference']))})"
            )
        if card["peer_reference"]:
            references.append(
                f"Peer median: {safe(card['peer_reference'])} ({safe(difference_label(card['metric'], card['peer_difference']))})"
            )
        if card["reference_value"] and not references:
            references.append(f"Reference: {safe(card['reference_value'])}")
        column.markdown(
            f"""
<div class="finding-card {safe(card['severity'])}">
  <div class="finding-top"><span class="finding-title">{safe(card['label'])}</span><span class="badge {safe(card['severity'])}">{safe(card['severity'])}</span></div>
  <div class="finding-value">{safe(card['current_value'])}</div>
  <div class="reference">{'<br>'.join(references)}<br>Signal: {safe(card['signal_type'].replace('_', ' '))} · Period: {safe(card['period'])}</div>
</div>
""",
            unsafe_allow_html=True,
        )

# AI Research
section_anchor("research")
st.markdown('<div class="section-kicker">05 · Evidence, not invention</div>', unsafe_allow_html=True)
st.header("AI Research Evidence")
st.markdown(
    '<div class="validation-banner">AI VALIDATION RESULTS ARE HUMAN-REVIEWED EXAMPLES. Artifact status remains <code>llm_not_run</code>; this dashboard does not fabricate a live LLM response.</div>',
    unsafe_allow_html=True,
)
research_results = build_research_validation(artifacts.research_packages)
tabs = st.tabs([result["label"] for result in research_results])
for tab, result in zip(tabs, research_results):
    with tab:
        st.caption(
            f"{result['validation_label']} · Evidence chunks: {result['evidence_count']} · Package status: {result['package_status']}"
        )
        finding_names = [metric_label(item.get("metric", "")) for item in result["findings"]]
        st.markdown("**Finding →** " + (" · ".join(finding_names) if finding_names else "Unavailable"))
        if result["limitation"]:
            st.warning(result["limitation"])
            st.markdown("**Human Review →** Determine whether additional working-capital evidence is required before drawing a conclusion.")
            continue
        for driver in result["drivers"]:
            evidence = driver["evidence"]
            with st.container(border=True):
                st.markdown(f"**Driver →** {driver['driver']}")
                st.markdown(f"**Confidence →** `{driver['confidence']}`")
                if evidence:
                    st.markdown(
                        f"**Evidence →** `{evidence.get('evidence_id', '')}` · {evidence.get('source_type', '')} · {evidence.get('source_date', '')}"
                    )
                    st.write(evidence.get("evidence_summary", ""))
                    if evidence.get("document_url"):
                        st.markdown(f"[Open official document]({evidence['document_url']})")
                else:
                    st.warning("Mapped official evidence is unavailable — Human Review required.")
        st.markdown("**Human Review →** Validate normalization and do not infer peer-relative causes from CL-only documents.")

# DCF
section_anchor("dcf")
st.markdown('<div class="section-kicker">06 · Explicit assumptions</div>', unsafe_allow_html=True)
st.header("5-Year FCFF DCF | V1.1")
st.markdown(
    '<div class="assumption-banner">SAMPLE / USER-SUPPLIED ASSUMPTIONS &nbsp;·&nbsp; NOT INVESTMENT RECOMMENDATION</div>',
    unsafe_allow_html=True,
)
if dcf:
    scenario_map = {item["scenario"]: item for item in scenarios}
    render_kpis(
        [
            ("Current Price", f"${current_price:.2f}" if current_price is not None else "Unavailable", dcf.get("historical_anchors", {}).get("price_observation_date")),
            ("Bear", scenario_map.get("Bear", {}).get("implied_value_label", "Unavailable"), scenario_map.get("Bear", {}).get("upside_downside_label")),
            ("Base", scenario_map.get("Base", {}).get("implied_value_label", "Unavailable"), scenario_map.get("Base", {}).get("upside_downside_label")),
            ("Bull", scenario_map.get("Bull", {}).get("implied_value_label", "Unavailable"), scenario_map.get("Bull", {}).get("upside_downside_label")),
        ]
    )
    base_raw = next((item for item in dcf.get("scenarios", []) if item.get("scenario") == "base"), {})
    render_kpis(
        [
            ("Historical Anchor", dcf.get("historical_anchors", {}).get("period", "Unavailable"), "Latest complete financial anchor"),
            ("WACC", f"{float(dcf['wacc']['wacc']):.2%}", "Calculated; no WACC floor"),
            ("Valuation Beta", f"{float(dcf.get('valuation_beta')):.3f}", dcf.get("valuation_beta_source")),
            ("Terminal Growth", f"{float(base_raw.get('terminal_growth')):.2%}", "Base sample assumption"),
        ]
    )
    st.subheader("WACC × Terminal Growth Sensitivity")
    sensitivity = pd.DataFrame(dcf.get("sensitivity", []))
    if not sensitivity.empty:
        sensitivity["WACC"] = sensitivity["wacc"].map(lambda value: f"{value:.2%}")
        sensitivity["Terminal Growth"] = sensitivity["terminal_growth"].map(lambda value: f"{value:.2%}")
        sensitivity["Implied Value / Share"] = sensitivity["implied_value_per_share"].map(
            lambda value: f"${value:.2f}" if pd.notna(value) else "Invalid"
        )
        matrix = sensitivity.pivot(
            index="WACC", columns="Terminal Growth", values="Implied Value / Share"
        )
        st.dataframe(matrix, width="stretch")
    st.subheader("Warnings")
    warning_labels = {
        "terminal_value_concentration": "Terminal value concentration remains above the review threshold.",
        "negative_raw_beta_diagnostic": "Short-window beta is negative; five-year weekly beta is used for valuation.",
        "finance_lease_scope_unverified": "Finance Lease inclusion has not been independently verified.",
        "operating_lease_scope": "Operating Lease is outside the current debt bridge.",
        "stale_historical_anchor": "Historical financial anchor lags the current price observation.",
    }
    for warning in dcf.get("warnings", []):
        st.warning(warning_labels.get(warning.get("code"), warning.get("message", "DCF warning")))
else:
    st.error("DCF artifact unavailable. Generate outputs/CL_DCF_SAMPLE.json before starting the dashboard.")

# Human Review
section_anchor("human-review")
st.markdown('<div class="section-kicker">07 · Analyst control</div>', unsafe_allow_html=True)
st.header("Human Review")
st.markdown("### AI does not replace analyst judgment.")
st.caption("These items are deliberately unresolved by deterministic code or evidence retrieval.")
for offset in range(0, len(HUMAN_REVIEW_ITEMS), 3):
    columns = st.columns(3)
    for column, item in zip(columns, HUMAN_REVIEW_ITEMS[offset : offset + 3]):
        column.markdown(
            f'<div class="review-card"><div class="review-owner">Human-owned</div><div style="margin-top:.42rem;font-weight:650">{safe(item)}</div></div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="footer-note">For workflow demonstration only · No recommendation · No missing financial data inferred</div>',
    unsafe_allow_html=True,
)
