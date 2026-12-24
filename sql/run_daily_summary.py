import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

con.execute("""
    -- इथे daily_ticket_summary.sql मधील पूर्ण SQL code paste करायचा आहे.
""")

print("Daily summary table created successfully!")

print(con.execute("""
    SELECT
        COUNT(*) AS total_rows,
        SUM(repeat_tickets) AS total_repeat_tickets
    FROM daily_ticket_summary
""").fetchdf())

con.close()