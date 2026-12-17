PII and Pipeline Check

1. PII Audit

- Raw source CSV files are allowed to contain customer information.
- Customer names and phone numbers are excluded from staging outputs and dashboard data.
- Repository searches for PII-related column names found only intended governance references, exclusion logic, and synthetic test fixtures.
- Address and email field searches returned no matches.
- Dashboard visual inspection confirmed that customer names and phone numbers are not displayed.
- Test fixtures use synthetic customer names and phone values.
- No actual customer personal data is included in this audit note.

2. Pipeline Rebuild Test

Rebuild command:
"python src/run_all.py"

The original database was deleted before running the command. The pipeline successfully rebuilt the database.

Rebuild Results

- Rows read: 2,552
- Rows loaded: 2,469
- Rows set aside: 83
- Duplicate ticket IDs: 57
- Negative duration records: 26

Final Table Counts

Table| Rows
dim_category| 14
dim_area| 17
dim_calendar| 30
fact_tickets| 2,204
daily_ticket_summary| 8,957

Validation Results

- Unique tickets: 2,204
- Repeat tickets: 95
- Missing area IDs: 0
- Pytest result: 11 passed

3. Dashboard Check

- Dashboard launched successfully using Streamlit.
- Dashboard uses "data/tarang_service.duckdb".
- Dashboard charts and tables displayed successfully.
- Visual inspection found no customer names or phone numbers.

4. Conclusion

The clean database rebuild completed successfully with one command:

"python src/run_all.py"

The dashboard visual PII check passed. Repository search and automated test checks were also completed.