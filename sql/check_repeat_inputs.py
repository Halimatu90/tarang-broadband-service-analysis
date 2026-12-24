import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

query = """
SELECT
    COUNT(*) AS total_tickets,
    COUNT(DISTINCT cust_id) AS unique_customers,
    COUNT(*) FILTER (
        WHERE cust_id IS NULL OR TRIM(cust_id) = ''
    ) AS missing_customer_ids,
    COUNT(*) FILTER (
        WHERE issue_group IS NULL OR TRIM(issue_group) = ''
    ) AS missing_issue_groups
FROM stg_tickets_clean;
"""

result = con.execute(query).fetchdf()
print(result.to_string(index=False))

print("\nTop 10 customers by ticket count:")

result = con.execute("""
    SELECT
        cust_id,
        issue_group,
        COUNT(*) AS ticket_count
    FROM stg_tickets_clean
    WHERE cust_id IS NOT NULL
      AND TRIM(cust_id) <> ''
    GROUP BY cust_id, issue_group
    HAVING COUNT(*) > 1
    ORDER BY ticket_count DESC
    LIMIT 10
""").fetchdf()

print(result.to_string(index=False))

con.close()