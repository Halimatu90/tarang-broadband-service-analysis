import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

result = con.execute("""
    SELECT
        COUNT(*) AS total_dates,
        MIN(calendar_date) AS first_date,
        MAX(calendar_date) AS last_date,
        COUNT(DISTINCT year_month) AS total_months
    FROM dim_calendar
""").fetchdf()

print(result.to_string(index=False))

print("\nFirst 5 dates:")
print(con.execute("""
    SELECT * FROM dim_calendar
    ORDER BY calendar_date
    LIMIT 5
""").fetchdf().to_string(index=False))

con.close()