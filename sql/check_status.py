import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

result = con.execute("""
    SELECT
        COALESCE(NULLIF(TRIM(status), ''), 'NULL/BLANK') AS status,
        COUNT(*) AS total
    FROM stg_tickets_clean
    GROUP BY 1
    ORDER BY 1
""").fetchdf()

print(result.to_string(index=False))

con.close()