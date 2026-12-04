import glob
import os
from src.validator import process_and_quarantine

ticket_files = sorted(glob.glob("data/raw/TB_tickets_20*.csv"))

if not ticket_files:
    print("No monthly TB_tickets_20*.csv files found in data/raw/.")
else:
    for file_path in ticket_files:
        filename = os.path.basename(file_path)
        is_october = "2026_10" in filename
        result = process_and_quarantine(
            db_path="data/tarang_service.duckdb",
            file_path=file_path,
            is_october_2026=is_october,
        )
        print(f"Processed {filename}: {result}")
