"""Serving Decision Explorer: Stage 11's measured results, explored. Simulated engagement, synthetic data.

    streamlit run explorer/streamlit_app.py

Reads only the published results in this repo. No API keys, no model calls, no network, no analytics.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from explorer.model import (
    CAPACITIES,
    OPTIONS,
    PATTERNS,
    PRESET_PROPERTIES,
    SCHEDULES,
    SELF_HOSTED,
    Inputs,
    Line,
    build,
)

REPO = "https://github.com/vamsialladev/stage11-draft-serving-public"
CASE_STUDY = "https://vamsialla.com/projects/support-draft-serving.html"
DOCS = {
    "Decision records (D-019, D-021, D-024, D-025, D-026)": f"{REPO}/blob/main/docs/decisions.md",
    "Arm B report: templates + API against the API alone": f"{REPO}/blob/main/docs/m5-arm-b-report.md",
    "Arm C report: the self-hosted model on an L4": f"{REPO}/blob/main/docs/m6-arm-c-report.md",
    "Faster-GPU report and the cost model": f"{REPO}/blob/main/docs/m6x-faster-gpu-report.md",
    "The paired comparison file": f"{REPO}/blob/main/results/compare/a-vs-b-heldout.json",
    "The cost model script": f"{REPO}/blob/main/scripts/serving_cost_model.py",
}
TAG = {"measured": "Measured", "projection": "Projection", "assumption": "Assumption", "not measured": "Not measured"}

st.set_page_config(page_title="Serving Decision Explorer · Stage 11", page_icon="⚖️", layout="wide")
# Long values (a count "in each of three runs", a rate with its count) wrap instead of ending in an ellipsis.
METRIC_WRAP = (
    "<style>[data-testid='stMetricValue'], [data-testid='stMetricValue'] * "
    "{white-space: normal !important; overflow-wrap: anywhere; overflow: visible !important; "
    "text-overflow: clip !important;}</style>"
)
st.markdown(METRIC_WRAP, unsafe_allow_html=True)


def sources(line: Line) -> str:
    seen: list[str] = []
    for fig in line.figures:
        cite = f"`{fig.source}` · {fig.where}" if fig.source != "input" else "your input"
        if cite not in seen:
            seen.append(cite)
    return "\n".join(f"- {c}" for c in seen) or "- nothing measured for this choice"


def show(line: Line, col: st.delta_generator.DeltaGenerator) -> None:
    with col:
        st.metric(line.label, line.text)
        st.caption(f"**{TAG[line.kind]}** · {line.note}" if line.note else f"**{TAG[line.kind]}**")
        with st.popover("Source"):
            st.markdown(sources(line))


st.title("Serving Decision Explorer")
st.markdown(
    "How should a hotel group serve the AI step that drafts replies to loyalty support cases? Pick a size, a serving "
    "option and a traffic pattern. Every number comes from a stored run in "
    f"[the public repo]({REPO}), with its source one click away. Costs for a whole month are **projections** from "
    "stated assumptions."
)
st.info(
    "Independent project: a simulated client engagement for a fictional hotel group. Members, cases and messages "
    "are synthetic. No model is called here and nothing is sent anywhere.",
    icon="ℹ️",
)

with st.sidebar:
    st.header("Your scenario")
    size = st.radio("Properties", [*map(str, PRESET_PROPERTIES), "Custom"], horizontal=True, key="size")
    if size == "Custom":
        properties = st.slider("Custom number of properties", 1, 500, 50, key="custom")
    else:
        properties = int(size)
    option = st.radio("Serving option", list(OPTIONS), format_func=OPTIONS.get, key="option")
    pattern = st.radio("Traffic pattern", list(PATTERNS), format_func=PATTERNS.get, key="pattern")
    schedule, capacity = "support", "sequential"
    if option in SELF_HOSTED:
        st.subheader("Self-hosted GPU")
        schedule = st.radio("GPU switched on", list(SCHEDULES), format_func=SCHEDULES.get, key="schedule")
        capacity = st.radio("Cases per GPU-hour", list(CAPACITIES), format_func=CAPACITIES.get, key="capacity")
    st.caption("Simulated engagement · synthetic data")

view = build(Inputs(properties, option, pattern, schedule, capacity))

st.subheader(OPTIONS[option])
if view.rule_pass and option == "templates":
    st.success(view.recommendation.text, icon="✅")
elif view.rule_pass:
    st.warning(view.recommendation.text, icon="⚠️")
else:
    st.error(view.recommendation.text, icon="⛔")
st.caption(f"**{TAG[view.recommendation.kind]}** where it says so.")

st.markdown("#### Cost")
c1, c2 = st.columns(2)
show(view.cost_case, c1)
show(view.cost_month, c2)

st.markdown("#### Speed: time until a checked draft is ready")
c1, c2 = st.columns(2)
show(view.p50, c1)
show(view.p95, c2)

st.markdown("#### Quality")
c1, c2, c3 = st.columns(3)
show(view.success, c1)
show(view.false_approvals, c2)
show(view.rule, c3)

with st.expander("Projection inputs: what the monthly figures assume"):
    for line in view.projection_inputs:
        st.markdown(f"**{line.label}:** {line.text} ({TAG[line.kind].lower()}; {line.note})")
        st.caption(sources(line).replace("\n", " "))
    st.markdown(
        "Not included in any monthly figure: engineering and on-call time, storage, egress, and the gateway, which "
        "every option needs."
    )

with st.expander("How we measured this", expanded=False):
    st.markdown(
        "- **Three ways to serve one step:** the API alone (arm A), templates plus the API (arm B), and a "
        "self-hosted open model on a rented GPU (arm C).\n"
        "- **Arms A and B** ran on a sealed held-out split, three paired runs each. The cases were kept out of all "
        "tuning, and they stay private, so the results can't be tuned toward them. The comparison is paired, case by "
        "case, with a bootstrap.\n"
        "- **Arm C** had to pass a quality rule on the dev cases before it could see the sealed split. The rule was "
        "fixed before any result. It failed on both GPUs, so it never ran on the sealed split.\n"
        "- **Bursts and the busiest hour** are load runs. They measure time, not quality.\n"
        "- **Monthly costs** are projections: measured cost per case or measured GPU capacity, times a stated "
        "volume and list prices."
    )
    st.markdown(f"[Read the case study]({CASE_STUDY}) · " + " · ".join(f"[{k}]({v})" for k, v in DOCS.items()))

st.divider()
st.caption(f"Built by Vamsi Alla · [case study]({CASE_STUDY}) · [code]({REPO}) · simulated engagement, synthetic data")
