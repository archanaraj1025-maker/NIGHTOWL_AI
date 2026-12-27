from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# =========================================================
# NIGHTOWL AI — MIDNIGHT COMMERCE INTELLIGENCE PLATFORM
# =========================================================

st.set_page_config(
    page_title="NIGHTOWL AI | Midnight Commerce Intelligence",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

COLORS = {
    "background": "#101426",
    "card": "#191F36",
    "violet": "#7547F5",
    "cyan": "#22D3EE",
    "gold": "#F4B942",
    "red": "#FF647C",
    "green": "#32D399",
    "text": "#F4F5FA",
    "muted": "#A7AEC4"
}

# ------------------------- CSS ----------------------------

st.markdown("""
<style>
/* Main application */
.stApp, [data-testid="stMain"] {
    background-color: #101426;
    color: #F4F5FA;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #191F36;
}
[data-testid="stSidebar"] [data-testid="stMarkdown"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {
    color: #E6EAF5 !important;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #FFFFFF !important;
}

/* KPI cards */
[data-testid="stMetric"] {
    background: #191F36;
    border: 1px solid #303955;
    padding: 17px;
    border-radius: 13px;
}
[data-testid="stMetricLabel"] { color: #A7AEC4 !important; }
[data-testid="stMetricValue"] { color: #F4F5FA !important; }

/* Headings and general text */
h1, h2, h3 { color: #F4F5FA !important; }
p, li, label { color: #E6EAF5; }

/* Hero */
.hero {
    background: linear-gradient(110deg, #191F36, #30215D);
    border: 1px solid #7547F5;
    padding: 25px;
    border-radius: 16px;
    margin-bottom: 22px;
}
.hero-title {
    font-size: 34px;
    font-weight: 800;
    color: #FFFFFF;
    margin-bottom: 4px;
}
.hero-subtitle {
    font-size: 15px;
    color: #22D3EE;
}

/* Insight cards */
.insight {
    background: #191F36;
    border-left: 4px solid #7547F5;
    padding: 15px;
    border-radius: 8px;
    margin: 10px 0;
}
.positive { color: #32D399; font-weight: bold; }
.negative { color: #FF647C; font-weight: bold; }
.muted { color: #A7AEC4; font-size: 12px; }

/* Tabs */
div[data-testid="stTabs"] button { color: #E6EAF5 !important; }
div[data-testid="stTabs"] button[aria-selected="true"] {
    color: #22D3EE !important;
    border-bottom-color: #7547F5 !important;
}

/* Streamlit header and toolbar */
header[data-testid="stHeader"],
[data-testid="stAppHeader"],
[data-testid="stToolbar"] {
    background-color: #101426 !important;
}

/* Dataframes and separators */
[data-testid="stDataFrame"] {
    border: 1px solid #303955;
    border-radius: 10px;
}
hr { border-color: #303955 !important; }
</style>
""", unsafe_allow_html=True)


# ---------------------- DATA LOADING ----------------------

@st.cache_data(show_spinner="Loading NIGHTOWL AI data...")
def load_csv(path):
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


orders = load_csv(DATA_DIR / "final_delivered_orders.csv")
economics = load_csv(DATA_DIR / "unit_economics_order_level.csv")
night_day = load_csv(DATA_DIR / "night_day_unit_economics.csv")
city_economics = load_csv(DATA_DIR / "city_unit_economics.csv")
store_nights = load_csv(DATA_DIR / "store_night_cost_detail.csv")

experiment = load_csv(REPORT_DIR / "experiment_group_summary.csv")
stat_tests = load_csv(REPORT_DIR / "experiment_statistical_tests.csv")
reconciliation = load_csv(REPORT_DIR / "final_transaction_reconciliation.csv")


# ---------------------- VALIDATION ------------------------

required = {
    "orders": ["order_id", "city", "gmv", "order_hour_ist",
               "order_date_ist", "since_launch"],
    "economics": ["order_id", "hour_band", "net_revenue",
                  "rider_cost", "packaging_cost",
                  "contribution_after_active_store_cost"],
    "experiment": ["experiment_group", "assigned_users",
                   "total_night_orders", "contribution_per_assigned_user"]
}

for name, columns in required.items():
    frame = {
        "orders": orders,
        "economics": economics,
        "experiment": experiment
    }[name]

    missing = [column for column in columns if column not in frame.columns]

    if missing:
        st.error(f"Missing columns in {name}: {missing}")
        st.stop()

if orders.empty or economics.empty:
    st.error("Required data files are empty or unavailable.")
    st.stop()


# ---------------------- DATA PREPARATION ------------------

orders["order_date_ist"] = pd.to_datetime(
    orders["order_date_ist"], errors="coerce"
)

orders["order_hour_ist"] = pd.to_numeric(
    orders["order_hour_ist"], errors="coerce"
)

orders["gmv"] = pd.to_numeric(orders["gmv"], errors="coerce").fillna(0)
orders["refund_gmv"] = pd.to_numeric(
    orders["refund_gmv"], errors="coerce"
).fillna(0)

economics["order_date_ist"] = pd.to_datetime(
    economics["order_date_ist"], errors="coerce"
)

for col in [
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "contribution_after_active_store_cost",
    "contribution_before_store_cost"
]:
    if col in economics.columns:
        economics[col] = pd.to_numeric(
            economics[col], errors="coerce"
        ).fillna(0)

orders_since = orders[orders["since_launch"] == True].copy()
econ_since = economics.copy()

# Keep only records with valid dates.
orders_since = orders_since.dropna(subset=["order_date_ist"])
econ_since = econ_since.dropna(subset=["order_date_ist"])

# ---------------------- SIDEBAR FILTERS -------------------

st.sidebar.markdown("## 🦉 NIGHTOWL AI")
st.sidebar.caption("Midnight Commerce Intelligence")

st.sidebar.markdown("---")
st.sidebar.markdown("### Dashboard Filters")

available_cities = sorted(orders_since["city"].dropna().unique())

selected_cities = st.sidebar.multiselect(
    "Select cities",
    available_cities,
    default=available_cities
)

min_date = orders_since["order_date_ist"].min().date()
max_date = orders_since["order_date_ist"].max().date()

date_range = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

if start_date > end_date:
    st.sidebar.error("Start date cannot be after end date.")
    st.stop()

filtered_orders = orders_since[
    orders_since["city"].isin(selected_cities)
    & (orders_since["order_date_ist"].dt.date >= start_date)
    & (orders_since["order_date_ist"].dt.date <= end_date)
].copy()

filtered_econ = econ_since[
    econ_since["city"].isin(selected_cities)
    & (econ_since["order_date_ist"].dt.date >= start_date)
    & (econ_since["order_date_ist"].dt.date <= end_date)
].copy()

st.sidebar.markdown("---")
st.sidebar.caption("Data period: Since 28 September 2026")
st.sidebar.caption("Night definition: 00:00–03:59 IST")
st.sidebar.caption("Source: Challenge dataset")


# ---------------------- HELPER FUNCTIONS -----------------

def inr(value, decimals=0):
    if pd.isna(value):
        value = 0
    return f"₹{value:,.{decimals}f}"


def make_chart(fig, height=370):
    fig.update_layout(
        height=height,
        paper_bgcolor=COLORS["card"],
        plot_bgcolor=COLORS["card"],
        font=dict(family="Arial", size=12, color="#F4F5FA"),
        title_font=dict(size=17, color="#FFFFFF"),
        margin=dict(l=35, r=25, t=50, b=40),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F4F5FA", size=12)
        ),
        hoverlabel=dict(
            bgcolor="#101426",
            font=dict(color="#FFFFFF", size=12),
            bordercolor="#7547F5"
        )
    )
    fig.update_xaxes(
        color="#E6EAF5",
        tickfont=dict(color="#E6EAF5", size=11),
        title_font=dict(color="#FFFFFF", size=13),
        gridcolor="#303955",
        zerolinecolor="#59627D",
        linecolor="#59627D"
    )
    fig.update_yaxes(
        color="#E6EAF5",
        tickfont=dict(color="#E6EAF5", size=11),
        title_font=dict(color="#FFFFFF", size=13),
        gridcolor="#303955",
        zerolinecolor="#59627D",
        linecolor="#59627D"
    )
    return fig


def metric_row(items):
    cols = st.columns(len(items))
    for col, (label, value, delta) in zip(cols, items):
        col.metric(label, value, delta)


def get_band_data(frame, band):
    return frame[frame["hour_band"] == band].copy()


# ---------------------- HEADER ----------------------------

st.markdown("""
<div class="hero">
    <div class="hero-title">🦉 NIGHTOWL AI</div>
    <div class="hero-subtitle">
        MIDNIGHT COMMERCE INTELLIGENCE PLATFORM
    </div>
    <p style="color:#F4F5FA; margin-top:12px;">
        Beyond Orders. Into Midnight Profit.
    </p>
</div>
""", unsafe_allow_html=True)

st.caption(
    f"Analysis window: {start_date} to {end_date} | "
    f"Selected cities: {len(selected_cities)}"
)

if filtered_orders.empty or filtered_econ.empty:
    st.warning("No records available for the selected filters.")
    st.stop()


# ---------------------- SUMMARY CALCULATIONS --------------

night_orders = filtered_econ[
    filtered_econ["hour_band"].str.lower() == "night"
]

day_orders = filtered_econ[
    filtered_econ["hour_band"].str.lower() == "day"
]

total_orders = len(filtered_orders)
total_gmv = filtered_orders["gmv"].sum()
total_net_revenue = filtered_econ["net_revenue"].sum()
total_contribution = filtered_econ[
    "contribution_after_active_store_cost"
].sum()

night_count = len(night_orders)
day_count = len(day_orders)

night_contribution = night_orders[
    "contribution_after_active_store_cost"
].sum()

day_contribution = day_orders[
    "contribution_after_active_store_cost"
].sum()

night_contribution_per_order = (
    night_contribution / night_count if night_count else 0
)

day_contribution_per_order = (
    day_contribution / day_count if day_count else 0
)

night_share = (
    night_count / (night_count + day_count) * 100
    if (night_count + day_count) else 0
)


# =========================================================
# DASHBOARD TABS
# =========================================================

tabs = st.tabs([
    "📊 Executive Overview",
    "🌙 Night vs Day",
    "🏙️ City Intelligence",
    "⏰ Hourly Analysis",
    "📦 Refund & Delivery",
    "🧪 Experiment Results",
    "🔍 Data Quality"
])


# =========================================================
# TAB 1 — EXECUTIVE OVERVIEW
# =========================================================

with tabs[0]:

    st.subheader("Executive Overview")
    st.caption("Business performance since launch")

    metric_row([
        ("Delivered Orders", f"{total_orders:,}", None),
        ("Gross Merchandise Value", inr(total_gmv / 100000, 2) + " L", None),
        ("Net Revenue", inr(total_net_revenue / 100000, 2) + " L", None),
        ("Contribution", inr(total_contribution / 100000, 2) + " L", None)
    ])

    st.markdown("### Midnight Business Snapshot")

    metric_row([
        ("Night Orders", f"{night_count:,}", f"{night_share:.2f}% of orders"),
        ("Night Contribution", inr(night_contribution), None),
        ("Night Contribution / Order", inr(night_contribution_per_order, 2), None),
        ("Day Contribution / Order", inr(day_contribution_per_order, 2), None)
    ])

    left, right = st.columns(2)

    with left:
        band_summary = pd.DataFrame({
            "Period": ["Night", "Day"],
            "Orders": [night_count, day_count]
        })

        fig = px.pie(
            band_summary,
            names="Period",
            values="Orders",
            hole=0.62,
            title="Night vs Day Order Share",
            color="Period",
            color_discrete_map={
                "Night": COLORS["violet"],
                "Day": COLORS["cyan"]
            }
        )
        st.plotly_chart(make_chart(fig), use_container_width=True)

    with right:
        contribution_summary = pd.DataFrame({
            "Period": ["Night", "Day"],
            "Contribution": [night_contribution, day_contribution]
        })

        fig = px.bar(
            contribution_summary,
            x="Period",
            y="Contribution",
            color="Period",
            title="Contribution by Time Period",
            color_discrete_map={
                "Night": COLORS["red"],
                "Day": COLORS["green"]
            }
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(make_chart(fig), use_container_width=True)

    st.markdown("### Business Finding")

    st.markdown(f"""
    <div class="insight">
        Night orders contribute <b>{night_share:.2f}%</b> of delivered orders,
        but their contribution after active-store costs is
        <span class="negative">{inr(night_contribution)}</span>.
        Night contribution per order is
        <span class="negative">{inr(night_contribution_per_order, 2)}</span>,
        compared with
        <span class="positive">{inr(day_contribution_per_order, 2)}</span>
        during the day.
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# TAB 2 — NIGHT VS DAY
# =========================================================

with tabs[1]:

    st.subheader("Night vs Day Profitability")
    st.caption("Financial comparison using order-level unit economics")

    comparison = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Orders": [night_count, day_count],
        "Net Revenue": [
            night_orders["net_revenue"].sum(),
            day_orders["net_revenue"].sum()
        ],
        "Rider Cost": [
            night_orders["rider_cost"].sum(),
            day_orders["rider_cost"].sum()
        ],
        "Packaging Cost": [
            night_orders["packaging_cost"].sum(),
            day_orders["packaging_cost"].sum()
        ],
        "Contribution": [
            night_contribution,
            day_contribution
        ]
    })

    comparison["Contribution per Order"] = (
        comparison["Contribution"] / comparison["Orders"].replace(0, np.nan)
    )

    metric_row([
        ("Night Revenue", inr(comparison.iloc[0]["Net Revenue"]), None),
        ("Night Rider Cost", inr(comparison.iloc[0]["Rider Cost"]), None),
        ("Night Packaging", inr(comparison.iloc[0]["Packaging Cost"]), None),
        ("Night Contribution", inr(night_contribution), None)
    ])

    fig = go.Figure()

    for col, color in [
        ("Net Revenue", COLORS["cyan"]),
        ("Rider Cost", COLORS["gold"]),
        ("Packaging Cost", COLORS["violet"]),
        ("Contribution", COLORS["red"])
    ]:
        fig.add_trace(go.Bar(
            name=col,
            x=comparison["Period"],
            y=comparison[col],
            marker_color=color
        ))

    fig.update_layout(
        barmode="group",
        title="Night vs Day Financial Components"
    )

    st.plotly_chart(make_chart(fig), use_container_width=True)

    st.markdown("### Unit Economics Comparison")

    display_comparison = comparison[
        ["Period", "Orders", "Net Revenue", "Rider Cost",
         "Packaging Cost", "Contribution", "Contribution per Order"]
    ].copy()

    for col in [
        "Net Revenue", "Rider Cost", "Packaging Cost",
        "Contribution", "Contribution per Order"
    ]:
        display_comparison[col] = display_comparison[col].map(
            lambda x: inr(x, 2)
        )

    st.dataframe(display_comparison, use_container_width=True, hide_index=True)

    st.info(
        "Night fixed-store costs are included through the "
        "contribution_after_active_store_cost field. "
        "These costs are not added again in this dashboard."
    )


# =========================================================
# TAB 3 — CITY INTELLIGENCE
# =========================================================

with tabs[2]:

    st.subheader("City Intelligence")
    st.caption("Which cities are performing better during midnight hours?")

    city_night = filtered_econ[
        filtered_econ["hour_band"].str.lower() == "night"
    ].groupby("city", as_index=False).agg(
        delivered_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        contribution=(
            "contribution_after_active_store_cost", "sum"
        )
    )

    city_night["contribution_per_order"] = (
        city_night["contribution"]
        / city_night["delivered_orders"].replace(0, np.nan)
    )

    if not city_night.empty:

        fig = px.bar(
            city_night.sort_values("contribution_per_order"),
            x="city",
            y="contribution_per_order",
            color="contribution_per_order",
            color_continuous_scale=["#FF647C", "#7547F5", "#32D399"],
            title="Night Contribution per Order by City",
            labels={
                "city": "City",
                "contribution_per_order": "Contribution per Order (₹)"
            }
        )
        st.plotly_chart(make_chart(fig), use_container_width=True)

        fig = px.bar(
            city_night,
            x="city",
            y="delivered_orders",
            color="city",
            title="Night Delivered Orders by City"
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(make_chart(fig), use_container_width=True)

        display_city = city_night.copy()
        for col in ["net_revenue", "contribution", "contribution_per_order"]:
            display_city[col] = display_city[col].map(
                lambda x: inr(x, 2)
            )

        st.dataframe(
            display_city,
            use_container_width=True,
            hide_index=True
        )

        worst = city_night.sort_values(
            "contribution_per_order"
        ).iloc[0]

        st.markdown(f"""
        <div class="insight">
            <b>City requiring attention:</b> {worst['city']} has the
            lowest night contribution per order at
            <span class="negative">
                {inr(worst['contribution_per_order'], 2)}
            </span>.
        </div>
        """, unsafe_allow_html=True)

    else:
        st.warning("No night city records for the selected filters.")


# =========================================================
# TAB 4 — HOURLY ANALYSIS
# =========================================================

with tabs[3]:

    st.subheader("24-Hour Commerce Analysis")
    st.caption("Order volume, revenue and contribution by hour")

    hourly = filtered_econ.groupby(
        "order_hour_ist", as_index=False
    ).agg(
        orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        contribution=(
            "contribution_after_active_store_cost", "sum"
        )
    )

    hourly["order_hour_ist"] = pd.to_numeric(
        hourly["order_hour_ist"], errors="coerce"
    )

    hourly = hourly.dropna(subset=["order_hour_ist"])
    hourly["order_hour_ist"] = hourly["order_hour_ist"].astype(int)
    hourly = hourly.sort_values("order_hour_ist")

    fig = px.bar(
        hourly,
        x="order_hour_ist",
        y="orders",
        color="orders",
        color_continuous_scale="Purples",
        title="Delivered Orders by Hour",
        labels={
            "order_hour_ist": "Hour (IST)",
            "orders": "Delivered Orders"
        }
    )
    fig.update_xaxes(dtick=1)
    st.plotly_chart(make_chart(fig), use_container_width=True)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=hourly["order_hour_ist"],
        y=hourly["net_revenue"],
        mode="lines+markers",
        name="Net Revenue",
        line=dict(color=COLORS["cyan"], width=3)
    ))

    fig.add_trace(go.Scatter(
        x=hourly["order_hour_ist"],
        y=hourly["contribution"],
        mode="lines+markers",
        name="Contribution",
        line=dict(color=COLORS["gold"], width=3)
    ))

    fig.update_layout(
        title="Hourly Net Revenue vs Contribution",
        xaxis_title="Hour (IST)",
        yaxis_title="Amount (₹)"
    )
    fig.update_xaxes(dtick=1)

    st.plotly_chart(make_chart(fig), use_container_width=True)

    st.markdown("### Hourly Data")
    st.dataframe(hourly, use_container_width=True, hide_index=True)


# =========================================================
# TAB 5 — REFUND & DELIVERY
# =========================================================

with tabs[4]:

    st.subheader("Refund & Delivery Intelligence")
    st.caption("Refund exposure and delivery service performance")

    refund_total = filtered_orders["refund_gmv"].sum()
    original_gmv = filtered_orders["gmv"].sum()

    refund_rate = (
        refund_total / original_gmv * 100
        if original_gmv else 0
    )

    night_source = filtered_orders[
        filtered_orders["order_hour_ist"].between(0, 3)
    ]

    day_source = filtered_orders[
        ~filtered_orders["order_hour_ist"].between(0, 3)
    ]

    def delivery_stats(frame):
        valid = frame.dropna(
            subset=["promised_minutes", "delivered_minutes"]
        ).copy()

        if valid.empty:
            return 0, 0, 0

        on_time = (
            valid["delivered_minutes"] <= valid["promised_minutes"]
        ).sum()

        return len(valid), on_time, on_time / len(valid) * 100

    n_total, n_ontime, n_rate = delivery_stats(night_source)
    d_total, d_ontime, d_rate = delivery_stats(day_source)

    metric_row([
        ("Refunded GMV", inr(refund_total), None),
        ("Refund Rate", f"{refund_rate:.2f}%", None),
        ("Night On-Time Rate", f"{n_rate:.2f}%", None),
        ("Day On-Time Rate", f"{d_rate:.2f}%", None)
    ])

    delivery_comparison = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Orders with Timing Data": [n_total, d_total],
        "On-Time Deliveries": [n_ontime, d_ontime],
        "On-Time Rate (%)": [n_rate, d_rate]
    })

    fig = px.bar(
        delivery_comparison,
        x="Period",
        y="On-Time Rate (%)",
        color="Period",
        title="On-Time Delivery Performance",
        color_discrete_map={
            "Night": COLORS["violet"],
            "Day": COLORS["cyan"]
        },
        text="On-Time Rate (%)"
    )
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    fig.update_layout(showlegend=False)
    st.plotly_chart(make_chart(fig), use_container_width=True)

    st.markdown("### Refund Comparison")

    refund_comparison = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Original GMV": [
            night_source["gmv"].sum(),
            day_source["gmv"].sum()
        ],
        "Refunded GMV": [
            night_source["refund_gmv"].sum(),
            day_source["refund_gmv"].sum()
        ]
    })

    refund_comparison["Refund Rate (%)"] = np.where(
        refund_comparison["Original GMV"] > 0,
        refund_comparison["Refunded GMV"]
        / refund_comparison["Original GMV"] * 100,
        0
    )

    st.dataframe(
        refund_comparison,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Refund rate is calculated as linked refunded GMV divided by "
        "original GMV. Delivery performance uses orders with valid "
        "promised and delivered minute values."
    )


# =========================================================
# TAB 6 — EXPERIMENT RESULTS
# =========================================================

with tabs[5]:

    st.subheader("Free Delivery Experiment")
    st.caption("Customer-level comparison: Free Delivery vs Control")

    control = experiment[
        experiment["experiment_group"].str.lower() == "control"
    ]

    treatment = experiment[
        experiment["experiment_group"].str.lower() == "free_delivery"
    ]

    if not control.empty and not treatment.empty:

        c = control.iloc[0]
        t = treatment.iloc[0]

        orders_lift = (
            (t["night_orders_per_assigned_user"]
             / c["night_orders_per_assigned_user"] - 1) * 100
            if c["night_orders_per_assigned_user"] else 0
        )

        contribution_change = (
            t["contribution_per_assigned_user"]
            - c["contribution_per_assigned_user"]
        )

        metric_row([
            ("Assigned Users", f"{int(experiment['assigned_users'].sum()):,}", None),
            ("Night Orders Lift", f"+{orders_lift:.2f}%", None),
            ("Control Contribution / User",
             inr(c["contribution_per_assigned_user"], 2), None),
            ("Free Delivery Contribution / User",
             inr(t["contribution_per_assigned_user"], 2), None)
        ])

        left, right = st.columns(2)

        with left:
            fig = px.bar(
                experiment,
                x="experiment_group",
                y="night_orders_per_assigned_user",
                color="experiment_group",
                title="Night Orders per Assigned User",
                labels={
                    "experiment_group": "Experiment Group",
                    "night_orders_per_assigned_user": "Orders / User"
                },
                color_discrete_map={
                    "control": COLORS["cyan"],
                    "free_delivery": COLORS["violet"]
                }
            )
            st.plotly_chart(make_chart(fig), use_container_width=True)

        with right:
            fig = px.bar(
                experiment,
                x="experiment_group",
                y="contribution_per_assigned_user",
                color="experiment_group",
                title="Contribution per Assigned User",
                labels={
                    "experiment_group": "Experiment Group",
                    "contribution_per_assigned_user": "Contribution (₹)"
                },
                color_discrete_map={
                    "control": COLORS["green"],
                    "free_delivery": COLORS["red"]
                }
            )
            st.plotly_chart(make_chart(fig), use_container_width=True)

        st.markdown("### Experiment Group Summary")

        st.dataframe(
            experiment,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### Statistical Significance")

        if not stat_tests.empty:
            display_tests = stat_tests.copy()

            display_tests["welch_p_value"] = display_tests[
                "welch_p_value"
            ].apply(lambda x: f"{x:.4g}")

            display_tests["mann_whitney_p_value"] = display_tests[
                "mann_whitney_p_value"
            ].apply(lambda x: f"{x:.4g}")

            st.dataframe(
                display_tests,
                use_container_width=True,
                hide_index=True
            )

        st.markdown("### Business Interpretation")

        st.markdown(f"""
        <div class="insight">
            Free delivery increased night orders per assigned user by
            <span class="positive">{orders_lift:.2f}%</span>.
            However, contribution per assigned user changed by
            <span class="negative">{inr(contribution_change, 2)}</span>.
            <br><br>
            <b>Recommendation:</b> Do not scale free delivery based on
            order growth alone. The observed order lift did not translate
            into better contribution per assigned user.
        </div>
        """, unsafe_allow_html=True)

        st.caption(
            "Statistical tests use customer-level outcomes. "
            "A displayed p-value of 0.000000 should be interpreted "
            "as a very small p-value, not exactly zero. "
            "Experiment contribution is before shared fixed night-store costs."
        )

    else:
        st.warning(
            "Could not find both control and free_delivery experiment groups."
        )


# =========================================================
# TAB 7 — DATA QUALITY
# =========================================================

with tabs[6]:

    st.subheader("Data Quality & Reconciliation")
    st.caption("Transparency behind the business analysis")

    if not reconciliation.empty:

        st.markdown("### Transaction Reconciliation")

        st.dataframe(
            reconciliation,
            use_container_width=True,
            hide_index=True
        )

    st.markdown("### Data Coverage")

    metric_row([
        ("Filtered Delivered Orders", f"{len(filtered_orders):,}", None),
        ("Unique Order IDs", f"{filtered_orders['order_id'].nunique():,}", None),
        ("Cities Selected", str(len(selected_cities)), None),
        ("Night Store-Night Records", f"{len(store_nights):,}", None)
    ])

    if not store_nights.empty:

        zero_nights = store_nights[
            store_nights["is_zero_order_night"] == True
        ]

        st.markdown("### Night Store Cost Coverage")

        metric_row([
            ("Store-Night Records", f"{len(store_nights):,}", None),
            ("Zero-Order Store-Nights", f"{len(zero_nights):,}", None),
            ("Fixed Cost per Store-Night",
             inr(store_nights["fixed_store_cost"].iloc[0]), None)
        ])

    st.info(
        "This dashboard uses cleaned delivered orders and linked refunds. "
        "Historical cancelled and other-status transactions are not counted "
        "as delivered orders. Experiment results are shown separately."
    )


# ------------------------- FOOTER -------------------------

st.markdown("---")

st.markdown("""
<div style="text-align:center; color:#A7AEC4; padding:10px;">
    <b style="color:#22D3EE;">NIGHTOWL AI</b>
    | Midnight Commerce Intelligence Platform
    <br>
    <span class="muted">
        Beyond Orders. Into Midnight Profit. | Built with Python, Streamlit & Plotly
    </span>
</div>
""", unsafe_allow_html=True)
