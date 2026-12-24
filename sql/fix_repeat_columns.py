import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

con.execute("""
    ALTER TABLE fact_tickets
    ALTER COLUMN parent_ticket_id
    SET DATA TYPE VARCHAR
""")

con.execute("""
    ALTER TABLE fact_tickets
    ALTER COLUMN chain_root_id
    SET DATA TYPE VARCHAR
""")

print(
    con.execute("DESCRIBE fact_tickets")
    .fetchdf()
    .to_string(index=False)
)

con.close()