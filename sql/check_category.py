import duckdb

con = duckdb.connect("data/tarang_service.duckdb")

result = con.execute("""
    SELECT
        issue_code,
        issue_group,
        is_in_scope,
        sla_hours_home,
        sla_hours_biz
    FROM dim_category
    ORDER BY issue_code
""").fetchdf()

print(result.to_string(index=False))

print("\nTotal categories:", len(result))
print("In-scope:", result["is_in_scope"].sum())
print("Out-of-scope:", (~result["is_in_scope"]).sum())

con.close()