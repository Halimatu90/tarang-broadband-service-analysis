"""
CivicPulse Release 1.0 — Tarang Broadband Service Analytics Dashboard
Role: Dashboard & Executive Reporting (Halimatu Muhammad Nasir)

Governance & Business Rules Applied (per Client Clarifications):
- Strict PII Exclusion: CUST_NAME and PHONE are never ingested or displayed.
- SLA Resolution Clock: Stops at RESOLVED timestamp (48-hour auto-closure buffer subtracted).
- Legacy Pre-February Issue Groups: Retained without forced remapping.
- Awaiting-Customer Tickets: Tracked separately as excluded/unknown wait duration.
"""

from pathlib import Path
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# 1. Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Tarang Broadband | CivicPulse Service Analytics",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path("data/curated/tarang_analytics.duckdb")


# ---------------------------------------------------------------------------
# 2. Data Loading Layer (DuckDB with Safe Sample Fallback)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=300)
def load_dashboard_data() -> tuple[pd.DataFrame, bool]:
    """
    Loads curated ticket metrics from DuckDB if available.
    Falls back to representative governance-compliant sample data so the UI
    renders cleanly before the ETL pipeline runs on local datasets.
    """
    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
        try:
            tables = [row[0] for row in con.execute("SHOW TABLES").fetchall()]
            target_table = (
                "fact_service_tickets"
                if "fact_service_tickets" in tables
                else tables[0]
            )
            df = con.execute(f"SELECT * FROM {target_table}").df()
            # Enforce PII safeguard at the presentation layer as defense-in-depth
            pii_cols = [c for c in df.columns if c.upper() in {"CUST_NAME", "PHONE"}]
            if pii_cols:
                df = df.drop(columns=pii_cols)
            return df, False
        finally:
            con.close()

    # Representative fallback dataset matching curated schema (no PII)
    sample_data = pd.DataFrame(
        {
            "ticket_id": [f"TKT-{1001 + i}" for i in range(16)],
            "subscriber_id": [
                "SUB-01", "SUB-01", "SUB-02", "SUB-03",
                "SUB-04", "SUB-04", "SUB-04", "SUB-05",
                "SUB-06", "SUB-07", "SUB-08", "SUB-08",
                "SUB-09", "SUB-10", "SUB-11", "SUB-12",
            ],
            "area": [
                "North Zone", "North Zone", "South Zone", "East Zone",
                "West Zone", "West Zone", "West Zone", "Central Zone",
                "North Zone", "South Zone", "East Zone", "East Zone",
                "Central Zone", "West Zone", "North Zone", "South Zone",
            ],
            "issue_group": [
                "Fiber Cut / LOS", "Fiber Cut / LOS", "Slow Speed", "Router Hardware",
                "Frequent Disconnection", "Frequent Disconnection", "Billing Query", "Legacy_PreFeb_PPPoE",
                "Fiber Cut / LOS", "Slow Speed", "ONT Power Issue", "ONT Power Issue",
                "Legacy_PreFeb_LineDrop", "Slow Speed", "Router Hardware", "Billing Query",
            ],
            "ticket_status": [
                "RESOLVED", "RESOLVED", "RESOLVED", "AWAITING_CUSTOMER",
                "RESOLVED", "RESOLVED", "RESOLVED", "RESOLVED",
                "OPEN", "RESOLVED", "RESOLVED", "AWAITING_CUSTOMER",
                "RESOLVED", "RESOLVED", "OPEN", "RESOLVED",
            ],
            "is_repeat_complaint": [
                False, True, False, False,
                False, True, True, False,
                False, False, False, True,
                False, False, False, False,
            ],
            "technician_visit_required": [
                True, True, False, True,
                True, True, False, True,
                True, False, True, True,
                True, False, True, False,
            ],
            "effective_sla_hours": [
                18.5, 29.0, 6.2, None,
                22.0, 34.5, 4.0, 19.0,
                None, 8.5, 14.0, None,
                26.5, 5.5, None, 3.8,
            ],
            "sla_target_hours": [
                24.0, 24.0, 12.0, 24.0,
                24.0, 24.0, 12.0, 24.0,
                24.0, 12.0, 24.0, 24.0,
                24.0, 12.0, 24.0, 12.0,
            ],
        }
    )
    return sample_data, True


df, is_sample = load_dashboard_data()

# ---------------------------------------------------------------------------
# 3. Header & Governance Banner
# ---------------------------------------------------------------------------
st.title("📡 Tarang Broadband — Service Analytics Platform")
st.caption(
    "CivicPulse Release 1.0 | Repeat Complaints, SLA Resolution & Technician Dispatch Insights"
)

if is_sample:
    st.info(
        "**Preview Mode Active:** `data/curated/tarang_analytics.duckdb` was not found in this environment. "
        "Displaying governance-compliant schema sample data. Run the DuckDB ETL pipeline to populate live metrics."
    )

# ---------------------------------------------------------------------------
# 4. Sidebar Filters
# ---------------------------------------------------------------------------
st.sidebar.header("Filter Controls")

areas = sorted(df["area"].dropna().unique().tolist())
selected_areas = st.sidebar.multiselect(
    "Service Area / Zone", options=areas, default=areas
)

issue_groups = sorted(df["issue_group"].dropna().unique().tolist())
selected_issues = st.sidebar.multiselect(
    "Issue Group (incl. Legacy Pre-Feb)", options=issue_groups, default=issue_groups
)

filtered_df = df[
    df["area"].isin(selected_areas) & df["issue_group"].isin(selected_issues)
].copy()

# ---------------------------------------------------------------------------
# 5. Executive KPI Cards (Applying Anoop Menon's Business Rules)
# ---------------------------------------------------------------------------
resolved_df = filtered_df[
    (filtered_df["ticket_status"] == "RESOLVED")
    & (filtered_df["effective_sla_hours"].notna())
].copy()

if not resolved_df.empty:
    resolved_df["sla_met"] = (
        resolved_df["effective_sla_hours"] <= resolved_df["sla_target_hours"]
    )
    sla_compliance_pct = resolved_df["sla_met"].mean() * 100
    avg_resolution_hrs = resolved_df["effective_sla_hours"].mean()
else:
    sla_compliance_pct = 0.0
    avg_resolution_hrs = 0.0

total_tickets = len(filtered_df)
repeat_rate_pct = (
    (filtered_df["is_repeat_complaint"].mean() * 100) if total_tickets > 0 else 0.0
)
awaiting_cust_count = int((filtered_df["ticket_status"] == "AWAITING_CUSTOMER").sum())
tech_visit_rate_pct = (
    (filtered_df["technician_visit_required"].mean() * 100) if total_tickets > 0 else 0.0
)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Tickets", f"{total_tickets:,}")
col2.metric("Repeat Complaint Rate", f"{repeat_rate_pct:.1f}%")
col3.metric(
    "SLA Compliance (Resolved)",
    f"{sla_compliance_pct:.1f}%",
    help="Clock stops at RESOLVED timestamp minus 48h auto-closure buffer.",
)
col4.metric("Avg Resolution Time", f"{avg_resolution_hrs:.1f} hrs")
col5.metric(
    "Awaiting Customer (Excluded)",
    f"{awaiting_cust_count:,}",
    help="Reported separately with unknown wait duration per client specification.",
)

st.divider()

# ---------------------------------------------------------------------------
# 6. Core Analytical Visualizations
# ---------------------------------------------------------------------------
left_chart, right_chart = st.columns(2)

with left_chart:
    st.subheader("Repeat Complaints by Service Area")
    if not filtered_df.empty:
        area_summary = (
            filtered_df.groupby("area", as_index=False)
            .agg(
                total_tickets=("ticket_id", "count"),
                repeat_tickets=("is_repeat_complaint", "sum"),
            )
        )
        area_summary["repeat_rate_pct"] = (
            area_summary["repeat_tickets"] / area_summary["total_tickets"] * 100
        ).round(1)

        fig_area = px.bar(
            area_summary.sort_values("repeat_tickets", ascending=False),
            x="area",
            y=["total_tickets", "repeat_tickets"],
            barmode="group",
            labels={"value": "Ticket Count", "area": "Service Area", "variable": "Metric"},
            color_discrete_sequence=["#1f77b4", "#ff7f0e"],
        )
        st.plotly_chart(fig_area, use_container_width=True)
    else:
        st.warning("No records match the current filter selection.")

with right_chart:
    st.subheader("Effective SLA Resolution Hours by Issue Group")
    if not resolved_df.empty:
        issue_sla = (
            resolved_df.groupby("issue_group", as_index=False)
            .agg(
                avg_effective_hours=("effective_sla_hours", "mean"),
                resolved_count=("ticket_id", "count"),
            )
            .sort_values("avg_effective_hours", ascending=True)
        )
        fig_sla = px.bar(
            issue_sla,
            x="avg_effective_hours",
            y="issue_group",
            orientation="h",
            text=issue_sla["avg_effective_hours"].round(1),
            labels={
                "avg_effective_hours": "Avg Effective Resolution Hours",
                "issue_group": "Issue Group",
            },
            color="avg_effective_hours",
            color_continuous_scale="Blues",
        )
        fig_sla.update_layout(showlegend=False, coloraxis_showscale=False)
        st.plotly_chart(fig_sla, use_container_width=True)
    else:
        st.warning("No resolved tickets available for SLA breakdown.")

# ---------------------------------------------------------------------------
# 7. Technician Visit Impact & Governance Audit Table
# ---------------------------------------------------------------------------
st.subheader("Technician Visit Impact on Resolution & Repeat Volume")
if not filtered_df.empty:
    tech_summary = (
        filtered_df.groupby(["technician_visit_required", "ticket_status"], as_index=False)
        .agg(
            ticket_count=("ticket_id", "count"),
            repeat_tickets=("is_repeat_complaint", "sum"),
            avg_sla_hours=("effective_sla_hours", "mean"),
        )
    )
    tech_summary["avg_sla_hours"] = tech_summary["avg_sla_hours"].round(2)
    st.dataframe(tech_summary, use_container_width=True, hide_index=True)

st.caption(
    "Governance Notice: Subscriber PII (CUST_NAME, PHONE) is strictly excluded from all analytics tables and views."
)
