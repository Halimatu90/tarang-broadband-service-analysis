from pathlib import Path
import sys
import subprocess
import duckdb

# Project root folder
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.validator import process_and_quarantine

DB_PATH = ROOT / "data" / "tarang_service.duckdb"


def run_script(script_path):
    subprocess.run(
        [sys.executable, str(ROOT / script_path)],
        cwd=ROOT,
        check=True
    )


def main():
    print("\n===== CIVICPULSE PIPELINE STARTED =====")

    # Step 1: Load raw CSV files
    ticket_files = sorted(
        (ROOT / "data" / "raw").glob("TB_tickets_20*.csv")
    )

    if not ticket_files:
        raise FileNotFoundError("No ticket CSV files found in data/raw")

    for file_path in ticket_files:
        relative_path = file_path.relative_to(ROOT)

        result = process_and_quarantine(
            db_path=str(DB_PATH),
            file_path=str(relative_path),
            is_october_2026="2026_10" in file_path.name,
        )

        print(f"Processed {file_path.name}: {result}")

    # Step 2: Create dimension and fact tables
    con = duckdb.connect(str(DB_PATH))

    sql_files = [
        "dim_category.sql",
        "dim_area.sql",
        "dim_calendar.sql",
        "fact_tickets.sql",
    ]

    for filename in sql_files:
        sql_path = ROOT / "sql" / filename
        con.execute(sql_path.read_text(encoding="utf-8"))
        print(f"Completed: {filename}")

    con.close()

    # Step 3: Prepare repeat columns and update repeat logic
    run_script("sql/fix_repeat_columns.py")
    run_script("sql/update_repeat_logic.py")

    # Step 4: Create daily summary
    con = duckdb.connect(str(DB_PATH))
    daily_sql = ROOT / "sql" / "daily_ticket_summary.sql"

    con.execute(daily_sql.read_text(encoding="utf-8"))
    con.close()

    print("Completed: daily_ticket_summary.sql")

    # Step 5: Update and validate daily repeat counts
    run_script("sql/fix_daily_repeat.py")

    # Step 6: Final validation
    run_script("sql/final_table_validation.py")

    print("\n===== PIPELINE COMPLETED SUCCESSFULLY =====")


if __name__ == "__main__":
    main()