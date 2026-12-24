import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

query = """
WITH previous_tickets AS (
    SELECT
        cust_id,
        issue_group,
        ticket_id,
        created_at,

        LAG(ticket_id) OVER (
            PARTITION BY cust_id, issue_group
            ORDER BY created_at, ticket_id
        ) AS parent_ticket_id,

        LAG(created_at) OVER (
            PARTITION BY cust_id, issue_group
            ORDER BY created_at, ticket_id
        ) AS previous_created_at

    FROM fact_tickets
    WHERE cust_id IS NOT NULL
      AND TRIM(cust_id) <> ''
)

SELECT
    cust_id,
    issue_group,
    ticket_id,
    parent_ticket_id,
    created_at,
    previous_created_at,

    ROUND(
        EPOCH(created_at - previous_created_at) / 86400,
        2
    ) AS days_since_previous,

    CASE
        WHEN previous_created_at IS NOT NULL
         AND created_at <= previous_created_at + INTERVAL '7 days'
        THEN TRUE
        ELSE FALSE
    END AS is_repeat

FROM previous_tickets
ORDER BY cust_id, issue_group, created_at;
"""

df = con.execute(query).fetchdf()

print(df.to_string(index=False))

print("\nTotal repeat tickets:", df["is_repeat"].sum())

con.close()