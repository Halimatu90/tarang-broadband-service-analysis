import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

print("\n===== FINAL TABLE VALIDATION =====")

print("dim_category:", con.execute("SELECT COUNT() FROM dim_category").fetchone()[0])
print("dim_area:", con.execute("SELECT COUNT() FROM dim_area").fetchone()[0])
print("dim_calendar:", con.execute("SELECT COUNT() FROM dim_calendar").fetchone()[0])
print("fact_tickets:", con.execute("SELECT COUNT() FROM fact_tickets").fetchone()[0])
print("daily_ticket_summary:", con.execute("SELECT COUNT(*) FROM daily_ticket_summary").fetchone()[0])

print("\n===== FACT TABLE CHECKS =====")

print(con.execute("""
SELECT
COUNT() AS total_tickets,
COUNT(DISTINCT ticket_id) AS unique_tickets,
COUNT() FILTER (WHERE is_repeat = TRUE) AS repeat_tickets,
COUNT(*) FILTER (WHERE area_id IS NULL) AS missing_area
FROM fact_tickets
""").fetchdf().to_string(index=False))

print("\n===== DAILY SUMMARY CHECKS =====")

print(con.execute("""
SELECT
SUM(tickets_opened) AS total_opened,
SUM(tickets_closed) AS total_closed,
SUM(repeat_tickets) AS total_repeats
FROM daily_ticket_summary
""").fetchdf().to_string(index=False))

con.close()