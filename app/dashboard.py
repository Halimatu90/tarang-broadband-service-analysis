
"""
CivicPulse Release 1.0 — Tarang Broadband Service Analytics Dashboard
Role: Dashboard & Executive Reporting (Halimatu Muhammad Nasir)

Governance:
- PII columns CUST_NAME and PHONE are excluded.
- Resolution time uses resolution_hours.
- SLA target uses sla_hours / sla_target_hours.
- Awaiting-customer tickets are tracked separately.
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

from src.measures import (
    total_ticket_count,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog as calculate_open_backlog,
    share_closed_within_sla,
)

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
# 2. Data Normalization
# ---------------------------------------------------------------------------

def _to_nullable_bool(series):
    """Convert common boolean representations while preserving unknown values."""
    true_values = {"true", "1", "yes", "y"}
    false_values = {"false", "0", "no", "n"}

    def convert(value):
        if pd.isna(value):
            return pd.NA
        if isinstance(value, (bool, np.bool_)):
            return bool(value)

        text = str(value).strip().lower()
        if text in true_values:
            return True
        if text in false_values:
            return False
        return pd.NA

    return series.map(convert).astype("boolean")


def _normalize_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize source columns without confusing SLA targets with resolution time."""

    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    # Strict PII exclusion
    pii_cols = [
        c for c in df.columns
        if c.upper() in {"CUST_NAME", "PHONE"}
    ]
    if pii_cols:
        df = df.drop(columns=pii_cols)

    # Standardize common source column names
    aliases = {
        "region": "area",
        "status": "state",
        "ticket_status": "state",
        "sla_target_hours": "sla_hours",
        "awaiting_customer_flag": "awaiting_customer",
        "is_repeat": "is_repeat_complaint",
    }

    for old_name, new_name in aliases.items():
        if old_name in df.columns and new_name not in df.columns:
            df = df.rename(columns={old_name: new_name})

    # Ticket date
    if "created_at" in df.columns:
        df["ticket_date"] = pd.to_datetime(
            df["created_at"], errors="coerce"
        )
    elif "ticket_date" in df.columns:
        df["ticket_date"] = pd.to_datetime(
            df["ticket_date"], errors="coerce"
        )
    else:
        df["ticket_date"] = pd.date_range(
            "2026-01-01", periods=len(df), freq="D"
        )

    # Ensure ticket IDs exist for dashboard measures
    if "ticket_id" not in df.columns:
        df["ticket_id"] = [
            f"UNKNOWN-{i}" for i in range(len(df))
        ]

    # Area and category
    if "area" not in df.columns:
        df["area"] = "Unknown"
    df["area"] = df["area"].fillna("Unknown").astype(str)

    if "issue_group" not in df.columns:
        df["issue_group"] = "General"
    df["issue_group"] = (
        df["issue_group"].fillna("General").astype(str)
    )

    # Normalize ticket states
    if "state" not in df.columns:
        df["state"] = "OPEN"

    df["state"] = (
        df["state"]
        .fillna("OPEN")
        .astype(str)
        .str.strip()
        .str.upper()
        .str.replace("_", " ", regex=False)
    )

    df["ticket_status"] = df["state"]

    # Actual resolution duration: never substitute SLA target here
    if "resolution_hours" not in df.columns:
        df["resolution_hours"] = np.nan

    df["resolution_hours"] = pd.to_numeric(
        df["resolution_hours"], errors="coerce"
    )

    # Keep legacy chart field aligned with actual resolution duration
    df["effective_sla_hours"] = df["resolution_hours"]

    # SLA target hours
    if "sla_hours" in df.columns:
        df["sla_target_hours"] = pd.to_numeric(
            df["sla_hours"], errors="coerce"
        )
    elif "sla_target_hours" not in df.columns:
        df["sla_target_hours"] = np.nan

    if df["sla_target_hours"].isna().all() and TARGETS_PATH.exists():
        targets = pd.read_csv(TARGETS_PATH)
        targets.columns = [
            str(c).strip().lower() for c in targets.columns
        ]

        group_col = next(
            (c for c in targets.columns if "issue" in c or "group" in c),
            None,
        )
        target_col = next(
            (c for c in targets.columns if "target" in c or "sla" in c or "hour" in c),
            None,
        )

        if group_col and target_col:
            target_lookup = dict(
                zip(
                    targets[group_col].astype(str).str.upper(),
                    pd.to_numeric(targets[target_col], errors="coerce"),
                )
            )
            mapped_targets = df["issue_group"].str.upper().map(
                target_lookup
            )
            df["sla_target_hours"] = (
                df["sla_target_hours"].fillna(mapped_targets)
            )

    # Use the existing within_sla value where available.
    # Otherwise calculate it only when both actual and target hours exist.
    if "within_sla" in df.columns:
        df["within_sla"] = _to_nullable_bool(df["within_sla"])
    else:
        df["within_sla"] = pd.Series(
            pd.NA, index=df.index, dtype="boolean"
        )

    can_calculate_sla = (
        df["resolution_hours"].notna()
        & df["sla_target_hours"].notna()
    )

    calculated_sla = (
        df["resolution_hours"] <= df["sla_target_hours"]
    )

    df.loc[can_calculate_sla, "within_sla"] = (
        calculated_sla.loc[can_calculate_sla].astype("boolean")
    )

    # Repeat complaint flag
    if "is_repeat_complaint" in df.columns:
        df["is_repeat_complaint"] = (
            _to_nullable_bool(df["is_repeat_complaint"])
            .fillna(False)
            .astype(bool)
        )
    elif "is_repeat" in df.columns:
        df["is_repeat_complaint"] = (
            _to_nullable_bool(df["is_repeat"])
            .fillna(False)
            .astype(bool)
        )
    elif "subscriber_id" in df.columns:
        df = df.sort_values(
            ["subscriber_id", "ticket_date"]
        )
        days_diff = (
            df.groupby("subscriber_id")["ticket_date"]
            .diff()
            .dt.days
        )
        df["is_repeat_complaint"] = (
            days_diff.le(7).fillna(False)
        )
    else:
        df["is_repeat_complaint"] = False

    # Awaiting-customer flag
    if "awaiting_customer" in df.columns:
        df["awaiting_customer"] = (
            _to_nullable_bool(df["awaiting_customer"])
            .fillna(False)
            .astype(bool)
        )
    else:
        df["awaiting_customer"] = (
            df["state"] == "AWAITING CUSTOMER"
        )

    return df


# ---------------------------------------------------------------------------
# 3. Data Loading Layer
# ---------------------------------------------------------------------------

@st.cache_data(ttl=300)
def load_dashboard_data() -> tuple[pd.DataFrame, str]:
    """Load curated data, then raw ETL data, then a sample preview."""

    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
        try:
            tables = [
                row[0]
                for row in con.execute("SHOW TABLES").fetchall()
            ]

            for candidate in (
                "fact_tickets",
                "fact_service_tickets",
                "stg_tickets_clean",
            ):
                if candidate in tables:
                    df = con.execute(
                        f"SELECT * FROM {candidate}"
                    ).df()

                    if not df.empty:
                        return (
                            _normalize_schema(df),
                            f"DuckDB ({candidate})",
                        )
        finally:
            con.close()

    raw_files = sorted(glob.glob(RAW_GLOB))

    if raw_files:
        try:
            from src.validator import process_and_quarantine

            DB_PATH.parent.mkdir(parents=True, exist_ok=True)

            for filepath in raw_files:
                filename = Path(filepath).name.lower()

                is_october_2026 = (
                    "202610" in filename
                    or "2026-10" in filename
                    or "october" in filename
                )

                process_and_quarantine(
                    str(DB_PATH),
                    filepath,
                    is_october_2026=is_october_2026,
                )

            con = duckdb.connect(str(DB_PATH), read_only=True)
            try:
                df = con.execute(
                    "SELECT * FROM stg_tickets_clean"
                ).df()
            finally:
                con.close()

            if not df.empty:
                return (
                    _normalize_schema(df),
                    f"Live ETL Pipeline ({len(raw_files)} monthly files)",
                )

        except Exception as exc:
            st.warning(
                f"Raw ETL data could not be loaded: {exc}"
            )


    # Representative fallback dataset — no PII
    dates = pd.date_range(
        "2026-01-05", periods=24, freq="14D"
    )

    sample_data = pd.DataFrame(
        {
            "ticket_id": [
                f"TKT-{1001 + i}" for i in range(24)
            ],
            "ticket_date": dates,
            "area": (
                [
                    "North Zone",
                    "South Zone",
                    "East Zone",
                    "West Zone",
                    "Central Zone",
                    "North Zone",
                ] * 4
            ),
            "issue_group": (
                [
                    "Fiber Cut / LOS",
                    "Slow Speed",
                    "Router Hardware",
                    "Frequent Disconnection",
                    "Legacy_PreFeb_PPPoE",
                    "Billing Query",
                ] * 4
            ),
            "state": (
                [
                    "RESOLVED",
                    "RESOLVED",
                    "RESOLVED",
                    "AWAITING CUSTOMER",
                    "RESOLVED",
                    "OPEN",
                ] * 4
            ),
            "is_repeat_complaint": (
                [False, True, False, False, True, False] * 4
            ),
            "resolution_hours": (
                [18.5, 6.2, 14.0, np.nan, 29.0, np.nan] * 4
            ),
            "sla_hours": (
                [24.0, 12.0, 24.0, 24.0, 24.0, 12.0] * 4
            ),
        }
    )

    return (
        _normalize_schema(sample_data),
        "Preview Sample Dataset",
    )


df, data_source_label = load_dashboard_data()


# ---------------------------------------------------------------------------
# 4. Header and Data Source Indicator
# ---------------------------------------------------------------------------

st.title("📡 Tarang Broadband — Service Analytics Platform")

st.caption(
    f"CivicPulse Release 1.0 | Source: {data_source_label} "
    "| PII Excluded (CUST_NAME, PHONE)"
)


# ---------------------------------------------------------------------------
# 5. Sidebar Filters
# ---------------------------------------------------------------------------

st.sidebar.header("Filter Controls")

valid_dates = df["ticket_date"].dropna()

min_date = (
    valid_dates.min().date()
    if not valid_dates.empty
    else pd.Timestamp("2026-01-01").date()
)

max_date = (
    valid_dates.max().date()
    if not valid_dates.empty
    else pd.Timestamp("2026-12-31").date()
)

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

categories = sorted(
    df["issue_group"].dropna().unique().tolist()
)

selected_categories = st.sidebar.multiselect(
    "Category / Issue Group",
    options=categories,
    default=categories,
)

areas = sorted(
    df["area"].dropna().unique().tolist()
)

selected_areas = st.sidebar.multiselect(
    "Service Area / Region",
    options=areas,
    default=areas,
)

filtered_df = df[
    (df["ticket_date"].dt.date >= start_date)
    & (df["ticket_date"].dt.date <= end_date)
    & (df["issue_group"].isin(selected_categories))
    & (df["area"].isin(selected_areas))
].copy()


# ---------------------------------------------------------------------------
# 6. Executive KPI Cards — Centralized Measures
# ---------------------------------------------------------------------------

# The filtered dataframe is passed to every centralized KPI function.
total_tickets = total_ticket_count(filtered_df)

median_res_hrs = median_time_to_close(filtered_df)

p90_res_hrs = percentile_90_time_to_close(filtered_df)

backlog_count = calculate_open_backlog(filtered_df)

sla_compliance_pct = share_closed_within_sla(filtered_df)

awaiting_cust_count = int(
    filtered_df["awaiting_customer"].sum()
)

median_display = (
    f"{median_res_hrs:.1f} hrs"
    if median_res_hrs is not None
    else "N/A"
)

p90_display = (
    f"{p90_res_hrs:.1f} hrs"
    if p90_res_hrs is not None
    else "N/A"
)

sla_display = (
    f"{sla_compliance_pct:.1f}%"
    if sla_compliance_pct is not None
    else "N/A"
)

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Ticket Volume",
    f"{total_tickets:,}",
)

col2.metric(
    "Median Time to Close",
    median_display,
)

col3.metric(
    "P90 Time to Close",
    p90_display,
)

col4.metric(
    "Closed Within SLA",
    sla_display,
)

col5.metric(
    "Open Backlog / Awaiting Cust.",
    f"{backlog_count:,} ({awaiting_cust_count:,} waiting)",
)

st.divider()


# ---------------------------------------------------------------------------
# 7. Dynamic Trend Chart
# ---------------------------------------------------------------------------

st.subheader(
    "📈 Service Ticket & Resolution Trend Over Time"
)

if not filtered_df.empty:

    span_days = (end_date - start_date).days

    freq = (
        "D"
        if span_days <= 45
        else ("W-MON" if span_days <= 180 else "MS")
    )

    freq_label = (
        "Daily"
        if freq == "D"
        else ("Weekly" if freq == "W-MON" else "Monthly")
    )

    trend_df = (
        filtered_df.set_index("ticket_date")
        .resample(freq)
        .agg(
            ticket_volume=("ticket_id", "count"),
            median_resolution_hours=(
                "resolution_hours", "median"
            ),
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
        title=(
            f"{freq_label} Ticket Volume Trend "
            f"({start_date} to {end_date})"
        ),
    )

    fig_trend.update_traces(
        line_color="#1f77b4",
        line_width=2.5,
    )

    st.plotly_chart(
        fig_trend,
        use_container_width=True,
    )

else:
    st.warning(
        "No tickets match the selected Date, Category, and Area filters."
    )


# ---------------------------------------------------------------------------
# 8. Dynamic Ranked Performance Table
# ---------------------------------------------------------------------------

st.subheader(
    "🏆 Ranked Performance by Service Area & Category"
)

if not filtered_df.empty:

    rank_by = st.radio(
        "Rank areas and categories by:",
        options=[
            "Ticket Volume",
            "Median Resolution Hours",
            "SLA Compliance (%)",
        ],
        horizontal=True,
    )

    ranked_source = filtered_df.copy()

    ranked_source["is_resolved"] = (
        ranked_source["state"].isin(
            ["RESOLVED", "CLOSED"]
        )
    )

    ranked_source["known_sla"] = (
        ranked_source["is_resolved"]
        & ranked_source["within_sla"].notna()
    )

    ranked_source["within_sla_count"] = (
        ranked_source["within_sla"]
        .fillna(False)
        .astype(bool)
    )

    ranked_df = (
        ranked_source
        .groupby(
            ["area", "issue_group"],
            as_index=False,
        )
        .agg(
            ticket_volume=("ticket_id", "nunique"),
            resolved_tickets=("is_resolved", "sum"),
            known_sla_tickets=("known_sla", "sum"),
            within_sla_tickets=("within_sla_count", "sum"),
            median_close_hrs=("resolution_hours", "median"),
            p90_close_hrs=(
                "resolution_hours",
                lambda s: (
                    s.dropna().quantile(0.90)
                    if s.notna().any()
                    else np.nan
                ),
            ),
        )
    )

    ranked_df["sla_compliance_pct"] = np.where(
        ranked_df["known_sla_tickets"] > 0,
        (
            ranked_df["within_sla_tickets"]
            / ranked_df["known_sla_tickets"]
            * 100
        ),
        np.nan,
    )

    ranked_df["median_close_hrs"] = (
        ranked_df["median_close_hrs"].round(1)
    )

    ranked_df["p90_close_hrs"] = (
        ranked_df["p90_close_hrs"].round(1)
    )

    ranked_df["sla_compliance_pct"] = (
        ranked_df["sla_compliance_pct"].round(1)
    )

    sort_col_map = {
        "Ticket Volume": ("ticket_volume", False),
        "Median Resolution Hours": ("median_close_hrs", True),
        "SLA Compliance (%)": ("sla_compliance_pct", False),
    }

    sort_col, ascending = sort_col_map[rank_by]

    ranked_df = (
        ranked_df.sort_values(
            sort_col,
            ascending=ascending,
            na_position="last",
        )
        .reset_index(drop=True)
    )

    ranked_df.insert(
        0,
        "Rank",
        ranked_df.index + 1,
    )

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

    st.dataframe(
        display_table,
        use_container_width=True,
        hide_index=True,
    )

else:
    st.info(
        "Adjust your sidebar filters to display the ranked table."
    )


# ---------------------------------------------------------------------------
# 9. Governance Notice
# ---------------------------------------------------------------------------

st.caption(
    "Governance Notice: Subscriber PII (CUST_NAME, PHONE) is strictly "
    "excluded. Resolution time is measured using resolution_hours; "
    "SLA target is stored separately in sla_hours."
)
