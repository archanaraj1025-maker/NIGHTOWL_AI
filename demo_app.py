from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="NIGHTOWL AI | Midnight Commerce Intelligence",
    page_icon="🌙",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {background: linear-gradient(135deg, #080d1b 0%, #10182b 55%, #17132d 100%);}
    [data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 2rem; padding-bottom: 2rem;}
    h1, h2, h3, p, label {color: #f3f5fb;}
    [data-testid="stMetric"] {
        background: rgba(255,255,255,0.055);
        border: 1px solid rgba(255,255,255,0.10);
        padding: 16px;
        border-radius: 14px;
    }
    [data-testid="stMetricLabel"] {color: #b9c3d8;}
    [data-testid="stMetricValue"] {color: #ffffff;}
    .subtle {color: #b9c3d8; font-size: 0.92rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🌙 NIGHTOWL AI")
st.subheader("Midnight Commerce Intelligence Platform")
st.caption("Beyond Orders. Into Midnight Profit.")

st.info(
    "Public demo built from aggregated challenge findings only. "
    "No customer-level records, order IDs, raw transactions, or personal data are included."
)

st.markdown("### Executive snapshot")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Night orders", "29,343", "00:00–03:59 IST")
c2.metric("Night contribution", "−₹7.15 lakh", "−₹24.38 per order")
c3.metric("Day contribution / order", "₹94.86", "Since launch")
c4.metric("Night share of orders", "16.89%", "Since launch")

st.markdown("---")
left, right = st.columns(2)

with left:
    st.markdown("### Night vs day economics")
    economics = pd.DataFrame(
        {
            "Period": ["Night", "Day"],
            "Contribution per order (₹)": [-24.38, 94.86],
            "Contribution margin (%)": [-21.99, 69.41],
        }
    )
    fig = px.bar(
        economics,
        x="Period",
        y="Contribution per order (₹)",
        color="Period",
        text="Contribution per order (₹)",
        title="Contribution per order",
        color_discrete_sequence=["#f97373", "#55c6a9"],
    )
    fig.update_traces(texttemplate="₹%{y:.2f}", textposition="outside")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        yaxis_title="₹ per order",
        xaxis_title="",
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown("### City-level night contribution")
    city = pd.DataFrame(
        {
            "City": ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"],
            "Contribution per order (₹)": [-4.70, -53.52, -54.69, -12.35],
        }
    )
    fig = px.bar(
        city.sort_values("Contribution per order (₹)"),
        x="Contribution per order (₹)",
        y="City",
        orientation="h",
        text="Contribution per order (₹)",
        title="Night contribution per order by city",
        color="Contribution per order (₹)",
        color_continuous_scale=["#f97373", "#f5b85b"],
    )
    fig.update_traces(texttemplate="₹%{x:.2f}", textposition="outside")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
        xaxis_title="₹ per order",
        yaxis_title="",
    )
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.markdown("### Free-delivery experiment")
st.caption(
    "Customer-level randomized experiment summary. All 42,000 assigned customers "
    "were included in the analysis, including customers with zero night orders."
)

exp = pd.DataFrame(
    {
        "Metric": [
            "Night orders per assigned user",
            "Net revenue per assigned user (₹)",
            "Contribution per assigned user (₹)",
            "Night conversion (%)",
        ],
        "Control": [0.6501, 80.68, 38.43, 21.175],
        "Free delivery": [0.7467, 74.24, 25.70, 21.528],
    }
)
st.dataframe(exp, hide_index=True, use_container_width=True)

a, b, c = st.columns(3)
a.metric("Night orders / user lift", "+14.85%")
b.metric("Contribution / user change", "−33.11%")
c.metric("Conversion change", "+0.353 pp", "Not statistically significant")

st.warning(
    "Decision: CAUTION — free delivery increased night-order frequency, but "
    "contribution per assigned customer fell. Do not scale the offer based on "
    "order lift alone."
)

st.markdown("---")
st.markdown("### Business interpretation")
st.write(
    "The analysis indicates that late-night demand exists, but the current night "
    "operating model is contribution-negative after rider, packaging, and night "
    "store fixed costs. City economics vary materially: Bengaluru is closest to "
    "break-even, while Gurugram and Hyderabad show the largest per-order losses."
)
st.write(
    "The free-delivery experiment increased night orders per assigned customer "
    "by 14.85%, but reduced contribution per assigned customer by ₹12.72. "
    "Order growth alone is therefore not sufficient evidence for profitable scale."
)

with st.expander("Methodology, scope & limitations"):
    st.markdown(
        """
        - Night is defined as 00:00–03:59 IST.
        - Since-launch analysis begins 28 September 2026.
        - Delivered orders are deduplicated and test orders are excluded.
        - Refunds are linked to original orders and treated as negative goods GMV adjustments.
        - Night store fixed cost is allocated across all night-enabled store-nights,
          including zero-order store-nights.
        - The public page contains aggregate metrics only; it does not expose source
          customer records, order IDs, raw data, or row-level experiment assignments.
        - Experiment contribution figures are before fixed night store costs and
          should not be interpreted as fully loaded operating profit.
        - These are challenge-dataset findings, not live operational metrics.
        """
    )

st.caption("NIGHTOWL AI · Public aggregate demo · Challenge analysis")
