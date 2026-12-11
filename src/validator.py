import duckdb
import pandas as pd
from datetime import datetime, timezone

# PII columns strictly excluded per governance policy
PII_COLUMNS = {"CUST_NAME", "PHONE", "CUSTOMER_NAME", "MOBILE", "PHONE_NUMBER"}

# Valid canonical issue groups (including legacy pre-Feb mapping)
LEGACY_ISSUE_GROUP_MAP = {
    "NET_DOWN": "CONNECTIVITY_OUTAGE",
    "SLOW_SPEED": "SPEED_DEGRADATION",
    "BILL_ERR": "BILLING_DISPUTE",
    "ROUTER_CFG": "HARDWARE_CPE",
}


def _first_present(row: pd.Series, *keys: str):
    """Return the first non-null value among candidate column names."""
    for key in keys:
        if key in row.index and pd.notna(row[key]) and str(row[key]).strip() != "":
            return row[key]
    return None


def _parse_ts(val) -> pd.Timestamp:
    """Parse both ISO (YYYY-MM-DD...) and day-first (DD-MM-YYYY...) timestamps safely."""
    if val is None or pd.isna(val):
        return pd.NaT
    text = str(val).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        return pd.NaT
    if len(text) >= 10 and text[4] == "-" and text[:4].isdigit():
        return pd.to_datetime(text, format="mixed", dayfirst=False, errors="coerce")
    return pd.to_datetime(text, format="mixed", dayfirst=True, errors="coerce")


def initialize_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Create staging, rejects, and run log tables if they do not exist."""
    con.execute("""
        CREATE TABLE IF NOT EXISTS stg_tickets_clean (
            ticket_id VARCHAR PRIMARY KEY,
            cust_id VARCHAR,
            created_at TIMESTAMP,
            resolved_at TIMESTAMP,
            closed_at TIMESTAMP,
            status VARCHAR,
            issue_group VARCHAR,
            region VARCHAR,
            via VARCHAR,
            plan VARCHAR,
            sla_hours DOUBLE,
            awaiting_customer_flag BOOLEAN,
            source_file VARCHAR,
            loaded_at TIMESTAMP
        );
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS stg_tickets_rejects (
            reject_id VARCHAR,
            source_file VARCHAR,
            raw_row_index INTEGER,
            ticket_id VARCHAR,
            reason_code VARCHAR,
            reason_detail VARCHAR,
            raw_payload JSON,
            rejected_at TIMESTAMP
        );
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS etl_run_log (
            run_id VARCHAR PRIMARY KEY,
            source_file VARCHAR,
            rows_read INTEGER,
            rows_loaded INTEGER,
            rows_set_aside INTEGER,
            run_timestamp TIMESTAMP
        );
    """)


def evaluate_row(row: pd.Series, is_october_2026: bool) -> tuple[bool, str, str, dict]:
    """
    Validate a single raw ticket record without altering or dropping failing rows.
    Returns: (is_valid, reason_code, reason_detail, cleaned_record)
    """
    ticket_id = str(row.get("TICKET_ID", "")).strip()

    # 1. Missing primary key check
    if not ticket_id or ticket_id.lower() in {"nan", "none", "null"}:
        return False, "ERR_MISSING_TICKET_ID", "TICKET_ID is null or empty", {}

    # 2. Required timestamp parsing (supports both CREATED_AT and CREATED)
    raw_created_val = _first_present(row, "CREATED_AT", "CREATED")
    raw_created = _parse_ts(raw_created_val)
    if pd.isna(raw_created):
        return False, "ERR_INVALID_CREATED_TS", f"Unparseable CREATED_AT/CREATED: {raw_created_val}", {}

    raw_resolved = _parse_ts(_first_present(row, "RESOLVED_AT", "RESOLVED"))
    raw_closed = _parse_ts(_first_present(row, "CLOSED_AT", "CLOSED"))

    # Apply +05:30 UTC offset adjustment exclusively to October 2026 files
    if is_october_2026:
        offset = pd.Timedelta(hours=5, minutes=30)
        raw_created = raw_created + offset
        if pd.notna(raw_resolved):
            raw_resolved = raw_resolved + offset
        if pd.notna(raw_closed):
            raw_closed = raw_closed + offset

    # 3. Chronological consistency check (resolved/closed cannot precede creation)
    if pd.notna(raw_resolved) and raw_resolved < raw_created:
        return False, "ERR_NEGATIVE_DURATION", "RESOLVED_AT precedes CREATED_AT", {}
    if pd.notna(raw_closed) and raw_closed < raw_created:
        return False, "ERR_NEGATIVE_DURATION", "CLOSED_AT precedes CREATED_AT", {}

    # 4. Status & SLA resolution clock check (supports both STATUS and STATE)
    raw_status = _first_present(row, "STATUS", "STATE")
    status = str(raw_status).strip().upper() if raw_status is not None else ""
    if not status or status in {"NAN", "NONE", "NULL"}:
        return False, "ERR_MISSING_STATUS", "Ticket STATUS/STATE is missing", {}

    awaiting_customer = status == "AWAITING_CUSTOMER"
    sla_hours = None

    if pd.notna(raw_resolved):
        sla_hours = round((raw_resolved - raw_created).total_seconds() / 3600.0, 2)
    elif status == "CLOSED" and pd.notna(raw_closed):
        raw_diff = (raw_closed - raw_created).total_seconds() / 3600.0
        sla_hours = max(0.0, round(raw_diff - 48.0, 2))
    elif status in {"RESOLVED", "CLOSED"} and pd.isna(raw_resolved) and pd.isna(raw_closed):
        return False, "ERR_MISSING_RESOLUTION_TS", f"Status is {status} without RESOLVED_AT or CLOSED_AT", {}

    # 5. Issue group normalization (supports both ISSUE_GROUP and ISSUE)
    raw_group_val = _first_present(row, "ISSUE_GROUP", "ISSUE")
    raw_group = str(raw_group_val).strip().upper() if raw_group_val is not None else ""
    if not raw_group or raw_group in {"NAN", "NONE", "NULL"}:
        return False, "ERR_MISSING_ISSUE_GROUP", "ISSUE_GROUP/ISSUE is missing", {}
    canonical_group = LEGACY_ISSUE_GROUP_MAP.get(raw_group, raw_group)

    # 6. Region/Area normalization (supports both REGION and AREA)
    raw_region = _first_present(row, "REGION", "AREA")
    region = str(raw_region).strip().upper() if raw_region is not None else "UNKNOWN"

    # 7. Non-PII customer/channel/plan attributes for fact_tickets & repeat tracking
    raw_cust = _first_present(row, "CUST_ID")
    cust_id = str(raw_cust).strip() if raw_cust is not None else None

    raw_via = _first_present(row, "VIA")
    via = str(raw_via).strip() if raw_via is not None else None

    raw_plan = _first_present(row, "PLAN")
    plan = str(raw_plan).strip() if raw_plan is not None else None

    cleaned = {
        "ticket_id": ticket_id,
        "cust_id": cust_id,
        "created_at": raw_created.to_pydatetime(),
        "resolved_at": raw_resolved.to_pydatetime() if pd.notna(raw_resolved) else None,
        "closed_at": raw_closed.to_pydatetime() if pd.notna(raw_closed) else None,
        "status": status,
        "issue_group": canonical_group,
        "region": region,
        "via": via,
        "plan": plan,
        "sla_hours": sla_hours,
        "awaiting_customer_flag": awaiting_customer,
    }
    return True, "OK", "", cleaned


def process_and_quarantine(db_path: str, file_path: str, is_october_2026: bool = False) -> dict:
    """
    Read a raw CSV/Parquet file, strip PII, route failing/duplicate rows to stg_tickets_rejects
    without altering or dropping them, and insert valid unique rows idempotently.
    """
    con = duckdb.connect(db_path)
    initialize_tables(con)

    df = pd.read_csv(file_path) if file_path.endswith(".csv") else pd.read_parquet(file_path)
    rows_read = len(df)

    # Strip PII columns immediately on read so PII never enters clean OR reject tables
    safe_cols = [c for c in df.columns if c.strip().upper() not in PII_COLUMNS]
    df_safe = df[safe_cols].copy()

    existing_ids = {
        r[0] for r in con.execute("SELECT ticket_id FROM stg_tickets_clean").fetchall()
    }
    seen_in_batch = set()

    valid_rows = []
    reject_rows = []
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    for idx, row in df_safe.iterrows():
        is_valid, reason_code, reason_detail, cleaned = evaluate_row(row, is_october_2026)
        if is_valid:
            tid = cleaned["ticket_id"]
            if tid in seen_in_batch:
                reject_rows.append({
                    "reject_id": f"{file_path}::row_{idx}",
                    "source_file": file_path,
                    "raw_row_index": int(idx),
                    "ticket_id": tid,
                    "reason_code": "ERR_DUPLICATE_TICKET_ID",
                    "reason_detail": f"Duplicate TICKET_ID {tid} within {file_path}",
                    "raw_payload": row.where(pd.notna(row), None).to_json(),
                    "rejected_at": now_utc,
                })
            elif tid in existing_ids:
                # Already loaded from a prior run or earlier monthly file (idempotent skip)
                pass
            else:
                seen_in_batch.add(tid)
                cleaned["source_file"] = file_path
                cleaned["loaded_at"] = now_utc
                valid_rows.append(cleaned)
        else:
            reject_rows.append({
                "reject_id": f"{file_path}::row_{idx}",
                "source_file": file_path,
                "raw_row_index": int(idx),
                "ticket_id": str(row.get("TICKET_ID", "")),
                "reason_code": reason_code,
                "reason_detail": reason_detail,
                "raw_payload": row.where(pd.notna(row), None).to_json(),
                "rejected_at": now_utc,
            })

    if reject_rows:
        reject_df = pd.DataFrame(reject_rows)
        con.register("tmp_rejects", reject_df)
        con.execute("""
            INSERT INTO stg_tickets_rejects
            SELECT * FROM tmp_rejects
            WHERE reject_id NOT IN (SELECT reject_id FROM stg_tickets_rejects)
        """)

    if valid_rows:
        valid_df = pd.DataFrame(valid_rows)
        con.register("tmp_valid", valid_df)
        con.execute("""
            INSERT INTO stg_tickets_clean
            SELECT * FROM tmp_valid
        """)

    run_id = f"{file_path}_{now_utc.strftime('%Y%m%d%H%M%S%f')}"
    con.execute(
        "INSERT INTO etl_run_log VALUES (?, ?, ?, ?, ?, ?)",
        [run_id, file_path, rows_read, len(valid_rows), len(reject_rows), now_utc],
    )

    con.close()
    return {
        "file": file_path,
        "rows_read": rows_read,
        "rows_loaded": len(valid_rows),
        "rows_set_aside": len(reject_rows),
    }