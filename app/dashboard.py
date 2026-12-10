"""
CivicPulse Release 1.0 — Tarang Broadband Service Analytics Dashboard
Role: Dashboard & Executive Reporting (Halimatu Muhammad Nasir)

Governance & Business Rules Applied:
- Strict PII Exclusion: CUST_NAME and PHONE are never ingested or displayed.
- SLA Resolution Clock: Stops at RESOLVED timestamp (48-hour auto-closure buffer subtracted).
- Legacy Pre-February Issue Groups: Retained without forced remapping.
- Awaiting-Customer Tickets: Tracked separately as excluded/unknown wait duration.
"""

import glob
from pathlib import Path
import sys

import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# Ensure root repository path is importable on Streamlit Cloud
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# ---------------------------------------------------------------------------
# 1. Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Tarang Broadband | CivicPulse Service Analytics",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = ROOT_DIR / "data" / "curated" / "tarang_analytics.duckdb"
RAW_GLOB = str(ROOT_DIR / "data" / "raw" / "TB_tickets_20*.csv")
TARGETS_PATH = ROOT_DIR / "data" / "raw" / "TB_tickets_targets.csv"


# ---------------------------------------------------------------------------
# 2. Data Loading Layer (DuckDB -> Live Raw ETL -> Sample Fallback)
# ---------------------------------------------------------------------------
def _normalize_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Standardizes column names across stg_tickets_clean, fact tables, or sample data."""
    pii_cols = [c for c in df.columns if c.upper() in {"CUST_NAME", "PHONE"}]
    if pii_cols:
        df = df.drop(columns=pii_cols)

    rename_map = {
        "region": "area",
        "status": "ticket_status",
        "sla_hours": "effective_sla_hours",
        "awaiting_customer_flag": "awaiting_customer",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    if "created_at" in df.columns:
        df["ticket_date"] = pd.to_datetime(df["created_at"], errors="coerce")
    elif "ticket_date" in df.columns:
        df["ticket_date"] = pd.to_datetime(df["ticket_date"], errors="coerce")
    else:
        df["ticket_date"] = pd.date_range("2026-01-01", periods=len(df), freq="D")

    if "area" not in df.columns:
        df["area"] = "Unknown"
    df["area"] = df["area"].fillna("Unknown").astype(str)

    if "issue_group" not in df.columns:
        df["issue_group"] = "General"
    df["issue_group"] = df["issue_group"].fillna("General").astype(str)

    if "ticket_status" not in df.columns:
        df["ticket_status"] = "RESOLVED"
    df["ticket_status"] = df["ticket_status"].fillna("OPEN").astype(str).str.upper()

    if "effective_sla_hours" not in df.columns:
        df["effective_sla_hours"] = np.nan
    df["effective_sla_hours"] = pd.to_numeric(df["effective_sla_hours"], errors="coerce")

    if "sla_target_hours" not in df.columns:
        if TARGETS_PATH.exists():
            targets = pd.read_csv(TARGETS_PATH)
            targets.columns = [c.strip().lower() for c in targets.columns]
            group_col = next((c for c in targets.columns if "issue" in c or "group" in c), None)
            target_col = next((c for c in targets.columns if "target" in c or "sla" in c or "hour" in c), None)
            if group_col and target_col:
                target_lookup = dict(zip(targets[group_col].astype(str), pd.to_numeric(targets[target_col], errors="coerce")))
                df["sla_target_hours"] = df["issue_group"].map(target_lookup).fillna(24.0)
            else:
                df["sla_target_hours"] = 24.0
        else:
            df["sla_target_hours"] = 24.0

    if "is_repeat_complaint" not in df.columns:
        if "subscriber_id" in df.columns:
            df = df.sort_values(["subscriber_id", "ticket_date"])
            days_diff = df.groupby("subscriber_id")["ticket_date"].diff().dt.days
            df["is_repeat_complaint"] = (days_diff <= 14).fillna(False)
        else:
            df["is_repeat_complaint"] = False

    if "awaiting_customer" not in df.columns:
        df["awaiting_customer"] = df["ticket_status"].str.contains("AWAITING", na=False)

    return df


@st.cache_data(ttl=300)
def load_dashboard_data() -> tuple[pd.DataFrame, str]:
    """
    1. Reads curated DuckDB database if present on disk.
    2. Otherwise runs the project's DuckDB validator over committed raw CSV files.
    3. Falls back to representative sample data only if no CSVs exist.
    """
    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
        try:
            tables = [row[0] for row in con.execute("SHOW TABLES").fetchall()]
            for candidate in ("fact_service_tickets", "stg_tickets_clean"):
                if candidate in tables:
                    df = con.execute(f"SELECT * FROM {candidate}").df()
                    if not df.empty:
                        return _normalize_schema(df), f"DuckDB ({candidate})"
        finally:
            con.close()

    raw_files = sorted(glob.glob(RAW_GLOB))
    if raw_files:
        try:
            from src.validator import process_and_quarantine

            con = duckdb.connect(":memory:")
            try:
                for idx, fp in enumerate(raw_files):
                    process_and_quarantine(con, fp, run_id=f"streamlit_boot_{idx}")
                df = con.execute("SELECT * FROM stg_tickets_clean").df()
                if not df.empty:
                    return _normalize_schema(df), f"Live ETL Pipeline ({len(raw_files)} monthly files)"
            finally:
                con.close()
        except Exception:
            pass

    # Representative fallback dataset (no PII)
    dates = pd.date_range("2026-01-05", periods=24, freq="14D")
    sample_data = pd.DataFrame(
        {
            "ticket_id": [f"TKT-{1001 + i}" for i in range(24)],
            "ticket_date": dates,
            "area": (["North Zone", "South Zone", "East Zone", "West Zone", "Central Zone", "North Zone"] * 4),
            "issue_group": (
                [
                    "Fiber Cut / LOS",
                    "Slow Speed",
                    "Router Hardware",
                    "Frequent Disconnection",
                    "Legacy_PreFeb_PPPoE",
                    "Billing Query",
                ]
                * 4
            ),
            "ticket_status": (["RESOLVED", "RESOLVED", "RESOLVED", "AWAITING_CUSTOMER", "RESOLVED", "OPEN"] * 4),
            "is_repeat_complaint": ([False, True, False, False, True, False] * 4),
            "effective_sla_hours": ([18.5, 6.2, 14.0, np.nan, 29.0, np.nan] * 4),
            "sla_target_hours": ([24.0, 12.0, 24.0, 24.0, 24.0, 12.0] * 4),
        }
    )
    return _normalize_schema(sample_data), "Preview Sample Dataset"


df, data_source_label = load_dashboard_data()

# ---------------------------------------------------------------------------
# 3. Header & Data Source Indicator
# ---------------------------------------------------------------------------
st.title("📡 Tarang Broadband — Service Analytics Platform")
st.caption(
    f"CivicPulse Release 1.0 | Source: {data_source_label} | PII Excluded (CUST_NAME, PHONE)"
)

# ---------------------------------------------------------------------------
# 4. Sidebar Filters (Date, Category, and Area)
# ---------------------------------------------------------------------------
st.sidebar.header("Filter Controls")

valid_dates = df["ticket_date"].dropna()
min_date = valid_dates.min().date() if not valid_dates.empty else pd.Timestamp("2026-01-01").date()
max_date = valid_dates.max().date() if not valid_dates.empty else pd.Timestamp("2026-12-31").date()

date_selection = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_selection, tuple) and len(date_selection) == 2:
    start_date, end_date = date_selection
elif isinstance(date_selection, tuple) and len(date_selection) == 1:
    start_date = end_date = date_selection[0]
else:
    start_date = end_date = date_selection

categories = sorted(df["issue_group"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Category / Issue Group", options=categories, default=categories
)

areas = sorted(df["area"].dropna().unique().tolist())
selected_areas = st.sidebar.multiselect(
    "Service Area / Region", options=areas, default=areas
)

filtered_df = df[
    (df["ticket_date"].dt.date >= start_date)
    & (df["ticket_date"].dt.date <= end_date)
    & (df["issue_group"].isin(selected_categories))
    & (df["area"].isin(selected_areas))
].copy()

# ---------------------------------------------------------------------------
# 5. Executive KPI Cards
# ---------------------------------------------------------------------------
resolved_df = filtered_df[
    (filtered_df["ticket_status"] == "RESOLVED")
    & (filtered_df["effective_sla_hours"].notna())
].copy()

total_tickets = len(filtered_df)
open_backlog = int((~filtered_df["ticket_status"].isin(["RESOLVED", "CLOSED"])).sum())
awaiting_cust_count = int(filtered_df["awaiting_customer"].sum())

if not resolved_df.empty:
    resolved_df["sla_met"] = (
        resolved_df["effective_sla_hours"] <= resolved_df["sla_target_hours"]
    )
    sla_compliance_pct = resolved_df["sla_met"].mean() * 100
    median_res_hrs = float(resolved_df["effective_sla_hours"].median())
    p90_res_hrs = float(np.percentile(resolved_df["effective_sla_hours"], 90))
else:
    sla_compliance_pct = 0.0
    median_res_hrs = 0.0
    p90_res_hrs = 0.0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Ticket Volume", f"{total_tickets:,}")
col2.metric("Median Time to Close", f"{median_res_hrs:.1f} hrs")
col3.metric("P90 Time to Close", f"{p90_res_hrs:.1f} hrs")
col4.metric("Closed Within SLA", f"{sla_compliance_pct:.1f}%")
col5.metric(
    "Open Backlog / Awaiting Cust.",
    f"{open_backlog:,} ({awaiting_cust_count:,} waiting)",
)

st.divider()

# ---------------------------------------------------------------------------
# 6. Dynamic Trend Chart (Updates with Date, Category, and Area Filters)
# ---------------------------------------------------------------------------
st.subheader("📈 Service Ticket & Resolution Trend Over Time")

if not filtered_df.empty:
    span_days = (end_date - start_date).days
    freq = "D" if span_days <= 45 else ("W-MON" if span_days <= 180 else "MS")
    freq_label = "Daily" if freq == "D" else ("Weekly" if freq == "W-MON" else "Monthly")

    trend_df = (
        filtered_df.set_index("ticket_date")
        .resample(freq)
        .agg(
            ticket_volume=("ticket_id", "count"),
            median_sla_hours=("effective_sla_hours", "median"),
        )
        .reset_index()
    )

    fig_trend = px.line(
        trend_df,
        x="ticket_date",
        y="ticket_volume",
        markers=True,
        labels={
            "ticket_date": f"Date ({freq_label} Buckets)",
            "ticket_volume": "Ticket Volume",
        },
        title=f"{freq_label} Ticket Volume Trend ({start_date} to {end_date})",
    )
    fig_trend.update_traces(line_color="#1f77b4", line_width=2.5)
    st.plotly_chart(fig_trend, use_container_width=True)
else:
    st.warning("No tickets match the selected Date, Category, and Area filters.")

# ---------------------------------------------------------------------------
# 7. Dynamic Ranked Performance Table (Updates with Filters)
# ---------------------------------------------------------------------------
st.subheader("🏆 Ranked Performance by Service Area & Category")

if not filtered_df.empty:
    rank_by = st.radio(
        "Rank areas and categories by:",
        options=["Ticket Volume", "Median Resolution Hours", "SLA Compliance (%)"],
        horizontal=True,
    )

    ranked_df = (
        filtered_df.assign(
            within_sla=lambda d: (
                (d["ticket_status"] == "RESOLVED")
                & (d["effective_sla_hours"] <= d["sla_target_hours"])
            ),
            is_resolved=lambda d: d["ticket_status"] == "RESOLVED",
        )
        .groupby(["area", "issue_group"], as_index=False)
        .agg(
            ticket_volume=("ticket_id", "count"),
            resolved_tickets=("is_resolved", "sum"),
            within_sla_tickets=("within_sla", "sum"),
            median_close_hrs=("effective_sla_hours", "median"),
            p90_close_hrs=("effective_sla_hours", lambda s: np.nanpercentile(s.dropna(), 90) if s.notna().any() else np.nan),
        )
    )

    ranked_df["sla_compliance_pct"] = np.where(
        ranked_df["resolved_tickets"] > 0,
        (ranked_df["within_sla_tickets"] / ranked_df["resolved_tickets"] * 100),
        0.0,
    ).round(1)
    ranked_df["median_close_hrs"] = ranked_df["median_close_hrs"].round(1)
    ranked_df["p90_close_hrs"] = ranked_df["p90_close_hrs"].round(1)

    sort_col_map = {
        "Ticket Volume": ("ticket_volume", False),
        "Median Resolution Hours": ("median_close_hrs", True),
        "SLA Compliance (%)": ("sla_compliance_pct", False),
    }
    sort_col, ascending = sort_col_map[rank_by]
    ranked_df = ranked_df.sort_values(sort_col, ascending=ascending, na_position="last").reset_index(drop=True)
    ranked_df.insert(0, "Rank", ranked_df.index + 1)

    display_table = ranked_df[
        [
            "Rank",
            "area",
            "issue_group",
            "ticket_volume",
            "median_close_hrs",
            "p90_close_hrs",
            "sla_compliance_pct",
        ]
    ].rename(
        columns={
            "area": "Service Area",
            "issue_group": "Category",
            "ticket_volume": "Ticket Volume",
            "median_close_hrs": "Median Close (hrs)",
            "p90_close_hrs": "P90 Close (hrs)",
            "sla_compliance_pct": "Closed Within SLA (%)",
        }
    )

    st.dataframe(display_table, use_container_width=True, hide_index=True)
else:
    st.info("Adjust your sidebar filters to display the ranked table.")

st.caption(
    "Governance Notice: Subscriber PII (CUST_NAME, PHONE) is strictly excluded. "
    "SLA clock stops at RESOLVED timestamp minus 48-hour auto-closure buffer."
)