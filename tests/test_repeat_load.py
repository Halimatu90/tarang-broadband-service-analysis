
import pandas as pd
import duckdb
from src.validator import process_and_quarantine


def test_repeat_load(tmp_path):
    db_path = str(tmp_path / "test.duckdb")
    file_path = str(tmp_path / "tickets.csv")

    data = {
        "TICKET_ID": ["T001", "T002"],
        "CREATED_AT": ["2026-01-01 10:00:00", "2026-01-02 11:00:00"],
        "RESOLVED_AT": ["2026-01-01 12:00:00", "2026-01-02 13:00:00"],
        "CLOSED_AT": [None, None],
        "STATUS": ["RESOLVED", "RESOLVED"],
        "ISSUE_GROUP": ["NET_DOWN", "SLOW_SPEED"],
        "REGION": ["KOCHI", "THRISSUR"],
    }

    pd.DataFrame(data).to_csv(file_path, index=False)

    process_and_quarantine(db_path, file_path)
    con = duckdb.connect(db_path)
    count_first = con.execute(
        "SELECT COUNT(*) FROM stg_tickets_clean"
    ).fetchone()[0]
    con.close()

    process_and_quarantine(db_path, file_path)
    con = duckdb.connect(db_path)
    count_second = con.execute(
        "SELECT COUNT(*) FROM stg_tickets_clean"
    ).fetchone()[0]
    con.close()

    print(f"First load: {count_first}")
    print(f"Second load: {count_second}")

    assert count_first == count_second
    assert count_first == 2
