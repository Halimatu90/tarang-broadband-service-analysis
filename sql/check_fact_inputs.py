import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

queries = {
    "Total tickets": "SELECT COUNT(*) FROM stg_tickets_clean",
    "Missing customer IDs": "SELECT COUNT(*) FROM stg_tickets_clean WHERE cust_id IS NULL OR TRIM(cust_id) = ''",
    "Missing created dates": "SELECT COUNT(*) FROM stg_tickets_clean WHERE created_at IS NULL",
    "Missing issue groups": "SELECT COUNT(*) FROM stg_tickets_clean WHERE issue_group IS NULL OR TRIM(issue_group) = ''",
    "Missing areas": "SELECT COUNT(*) FROM stg_tickets_clean WHERE region IS NULL OR TRIM(region) = ''",
    "Missing plans": "SELECT COUNT(*) FROM stg_tickets_clean WHERE plan IS NULL OR TRIM(plan) = ''"
}

for label, query in queries.items():
    count = con.execute(query).fetchone()[0]
    print(f"{label}: {count}")

con.close()