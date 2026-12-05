import duckdb
import pandas as pd
import pytest
from src.validator import evaluate_row, process_and_quarantine


def test_evaluate_row_flags_missing_created_at():
    row = pd.Series(
        {
            "TICKET_ID": "T-1002",
            "CREATED_AT": "",
            "RESOLVED_AT": "2026-10-05 14:00:00+05:30",
            "STATUS": "RESOLVED",
            "ISSUE_GROUP": "NET_DOWN",
            "REGION": "North",
            "CUST_NAME": "Priya Nair",
            "PHONE": "9123456789",
        }
    )
    is_valid, reason_code, _, _ = evaluate_row(row, is_october_2026=True)
    assert is_valid is False
    assert reason_code != ""


def test_process_and_quarantine_reconciles_counts_and_strips_pii(tmp_path):
    csv_path = tmp_path / "tickets_2026_10.csv"
    db_path = tmp_path / "test_tarang.duckdb"

    df = pd.DataFrame(
        [
            {
                "TICKET_ID": "T-1001",
                "CREATED_AT": "2026-10-05 09:30:00+05:30",
                "RESOLVED_AT": "2026-10-05 13:30:00+05:30",
                "CLOSED_AT": "2026-10-05 14:00:00+05:30",
                "STATUS": "CLOSED",
                "ISSUE_GROUP": "NET_DOWN",
                "REGION": "North",
                "CUST_NAME": "Aarav Sharma",
                "PHONE": "9876543210",
            },
            {
                "TICKET_ID": "T-1002",
                "CREATED_AT": "",
                "RESOLVED_AT": "2026-10-05 14:00:00+05:30",
                "CLOSED_AT": "",
                "STATUS": "RESOLVED",
                "ISSUE_GROUP": "BILL_ERR",
                "REGION": "South",
                "CUST_NAME": "Priya Nair",
                "PHONE": "9123456789",
            },
        ]
    )
    df.to_csv(csv_path, index=False)

    summary = process_and_quarantine(
        db_path=str(db_path),
        file_path=str(csv_path),
        is_october_2026=True,
    )

    con = duckdb.connect(str(db_path))
    clean_count = con.execute("SELECT COUNT(*) FROM stg_tickets_clean").fetchone()[0]
    reject_count = con.execute("SELECT COUNT(*) FROM stg_tickets_rejects").fetchone()[0]
    clean_cols = [col[0].upper() for col in con.execute("DESCRIBE stg_tickets_clean").fetchall()]
    reject_sample = con.execute("SELECT * FROM stg_tickets_rejects").fetchone()
    con.close()

    assert clean_count == 1
    assert reject_count == 1
    assert clean_count + reject_count == len(df)
    assert "CUST_NAME" not in clean_cols
    assert "PHONE" not in clean_cols
    assert "tickets_2026_10.csv" in str(reject_sample)
def test_run_log_records_correct_counts(tmp_path):
    csv_path = tmp_path / "run_log_tickets.csv"
    db_path = tmp_path / "run_log_test.duckdb"

    df = pd.DataFrame([
        {
            "TICKET_ID": "T-2001",
            "CREATED_AT": "2026-11-01 10:00:00",
            "RESOLVED_AT": "2026-11-01 12:00:00",
            "STATUS": "RESOLVED",
            "ISSUE_GROUP": "NET_DOWN",
            "REGION": "KOCHI",
        },
        {
            "TICKET_ID": "T-2002",
            "CREATED_AT": "",
            "RESOLVED_AT": "2026-11-01 14:00:00",
            "STATUS": "RESOLVED",
            "ISSUE_GROUP": "SLOW_SPEED",
            "REGION": "THRISSUR",
        },
    ])

    df.to_csv(csv_path, index=False)

    process_and_quarantine(
        db_path=str(db_path),
        file_path=str(csv_path),
    )

    con = duckdb.connect(str(db_path))

    log = con.execute("""
        SELECT rows_read, rows_loaded, rows_set_aside
        FROM etl_run_log
    """).fetchone()

    con.close()

    assert log == (2, 1, 1)
    assert log[0] == log[1] + log[2]