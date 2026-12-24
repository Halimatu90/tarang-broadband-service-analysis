import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

result = con.execute("""
    SELECT
        r.ticket_id AS repeat_ticket,
        p.ticket_id AS parent_ticket,
        r.cust_id,
        r.issue_group,
        p.created_at AS parent_date,
        r.created_at AS repeat_date,
        DATE_DIFF('hour', p.created_at, r.created_at) / 24.0
            AS days_difference
    FROM fact_tickets r
    JOIN fact_tickets p
        ON r.parent_ticket_id = p.ticket_id
    WHERE r.is_repeat = TRUE
    ORDER BY r.created_at
    LIMIT 10
""").fetchdf()

print(result.to_string(index=False))

con.close()