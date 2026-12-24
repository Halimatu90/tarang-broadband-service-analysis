import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

con.execute("""
CREATE OR REPLACE TEMP TABLE repeat_map AS

WITH previous_tickets AS (
    SELECT
        ticket_id,
        cust_id,
        issue_group,
        created_at,

        LAG(ticket_id) OVER (
            PARTITION BY cust_id, issue_group
            ORDER BY created_at, ticket_id
        ) AS previous_ticket_id,

        LAG(created_at) OVER (
            PARTITION BY cust_id, issue_group
            ORDER BY created_at, ticket_id
        ) AS previous_created_at

    FROM fact_tickets
),

repeat_flags AS (
    SELECT *,
        CASE
            WHEN cust_id IS NULL THEN FALSE
            WHEN previous_created_at IS NOT NULL
             AND created_at <= previous_created_at + INTERVAL '7 days'
                THEN TRUE
            ELSE FALSE
        END AS is_repeat
    FROM previous_tickets
),

chain_starts AS (
    SELECT *,
        CASE
            WHEN is_repeat THEN 0
            ELSE 1
        END AS new_chain
    FROM repeat_flags
),

chain_groups AS (
    SELECT *,
        SUM(new_chain) OVER (
            PARTITION BY cust_id, issue_group
            ORDER BY created_at, ticket_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS chain_group
    FROM chain_starts
),

final_mapping AS (
    SELECT *,
        FIRST_VALUE(ticket_id) OVER (
            PARTITION BY cust_id, issue_group, chain_group
            ORDER BY created_at, ticket_id
        ) AS root_ticket_id
    FROM chain_groups
)

SELECT
    ticket_id,
    CASE WHEN is_repeat THEN previous_ticket_id ELSE NULL END
        AS parent_ticket_id,
    root_ticket_id AS chain_root_id,
    is_repeat

FROM final_mapping;
""")

con.execute("""
UPDATE fact_tickets AS f
SET
    parent_ticket_id = r.parent_ticket_id,
    chain_root_id = r.chain_root_id,
    is_repeat = r.is_repeat
FROM repeat_map AS r
WHERE f.ticket_id = r.ticket_id;
""")

print("Repeat ticket logic updated successfully!")

print(con.execute("""
    SELECT
        COUNT(*) AS total_tickets,
        COUNT(*) FILTER (WHERE is_repeat = TRUE) AS repeat_tickets,
        COUNT(*) FILTER (WHERE is_repeat = FALSE) AS non_repeat_tickets
    FROM fact_tickets
""").fetchdf().to_string(index=False))

con.close()