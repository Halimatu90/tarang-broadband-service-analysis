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
            "CUST_NAME": "TEST_USER_002",
            "PHONE": "000-000-0000",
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
                "CUST_NAME": "TEST_USER_002",
                "PHONE": "000-000-0000",
            },
            {
                "TICKET_ID": "T-1002",
                "CREATED_AT": "",
                "RESOLVED_AT": "2026-10-05 14:00:00+05:30",
                "CLOSED_AT": "",
                "STATUS": "RESOLVED",
                "ISSUE_GROUP": "BILL_ERR",
                "REGION": "South",
                "CUST_NAME": "TEST_USER_001",
                "PHONE": "000-000-0000",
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
    def test_stg_tickets_clean_has_new_columns_and_excludes_pii(tmp_path):
    """Verify cust_id, via, and plan are exposed while PII stays stripped."""
    import duckdb
    from src.validator import process_and_quarantine

    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(
        "TICKET_ID,CUST_ID,CUST_NAME,PHONE,AREA,CATEGORY,VIA,PLAN,STATUS,CREATED_AT,RESOLVED_AT,CLOSED_AT\n"
        "T-901,C-101,Test User,9876543210,ALUVA,BILLING,APP,FIBER-100,OPEN,2026-10-01 10:00:00,,\n",
        encoding="utf-8",
    )
    db_file = tmp_path / "test.duckdb"
    process_and_quarantine(str(db_file), str(csv_file))

    con = duckdb.connect(str(db_file))
    cols = [row[1] for row in con.execute("PRAGMA table_info('stg_tickets_clean')").fetchall()]
    con.close()

    for expected in ("cust_id", "via", "plan"):
        assert expected in cols
    for pii in ("CUST_NAME", "PHONE", "cust_name", "phone"):
        assert pii not in colsdef test_stg_tickets_clean_has_new_columns_and_excludes_pii(tmp_path):
    """Verify cust_id, via, and plan are exposed while PII stays stripped."""
    import duckdb
    from src.validator import process_and_quarantine

    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(
        "TICKET_ID,CUST_ID,CUST_NAME,PHONE,AREA,CATEGORY,VIA,PLAN,STATUS,CREATED_AT,RESOLVED_AT,CLOSED_AT\n"
        "T-901,C-101,Test User,9876543210,ALUVA,BILLING,APP,FIBER-100,OPEN,2026-10-01 10:00:00,,\n",
        encoding="utf-8",
    )
    db_file = tmp_path / "test.duckdb"
    process_and_quarantine(str(db_file), str(csv_file))

    con = duckdb.connect(str(db_file))
    cols = [row[1] for row in con.execute("PRAGMA table_info('stg_tickets_clean')").fetchall()]
    con.close()

    for expected in ("cust_id", "via", "plan"):
        assert expected in cols
    for pii in ("CUST_NAME", "PHONE", "cust_name", "phone"):
        assert pii not in cols