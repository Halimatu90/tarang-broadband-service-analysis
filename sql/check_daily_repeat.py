import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

result = con.execute("""
    SELECT
        f.ticket_id,
        CAST(f.created_at AS DATE) AS ticket_date,
        f.area_id,
        f.issue_code,
        f.is_repeat,
        d.summary_date,
        d.area_id AS daily_area_id,
        d.issue_code AS daily_issue_code
    FROM fact_tickets f
    LEFT JOIN daily_ticket_summary d
        ON f.area_id = d.area_id
       AND f.issue_code = d.issue_code
       AND CAST(f.created_at AS DATE) = d.summary_date
    WHERE f.is_repeat = TRUE
    LIMIT 10
""").fetchdf()

print(result.to_string(index=False))

con.close()