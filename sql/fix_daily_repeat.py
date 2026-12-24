import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

con.execute("""
UPDATE daily_ticket_summary AS d
SET repeat_tickets = (
SELECT COUNT(*)
FROM fact_tickets AS f
WHERE f.is_repeat = TRUE
AND f.area_id = d.area_id
AND f.issue_code = d.issue_code
AND CAST(f.created_at AS DATE) = d.summary_date
)
""")

print("Daily repeat counts updated!")

print(con.execute("""
SELECT
SUM(repeat_tickets) AS total_repeat_tickets
FROM daily_ticket_summary
""").fetchdf().to_string(index=False))

con.close()