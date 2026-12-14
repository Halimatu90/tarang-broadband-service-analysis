# Service Analytics Platform — Design Document (Release 1.0)
**Client:** Tarang Broadband Private Limited | **Project:** CivicPulse

## Tables

* **raw_tickets** (Raw ingested ticket rows stored in Parquet/DuckDB without manual edits)
  * `ticket_id` (VARCHAR) — Help-desk ticket reference (`TICKET_ID`)
  * `created_raw` (VARCHAR) — Original creation timestamp string (`CREATED`)
  * `closed_raw` (VARCHAR) — Original closure timestamp string (`CLOSED`)
  * `issue_raw` (VARCHAR) — Original issue category (`ISSUE`)
  * `area_raw` (VARCHAR) — Original service area (`AREA`)
  * `state_raw` (VARCHAR) — Current ticket status (`STATE`)
  * `via` (VARCHAR) — Intake channel (`Phone`, `App`, `WhatsApp`)
  * `cust_id` (VARCHAR) — Customer connection identifier (`CUST_ID`; `CUST_NAME` and `PHONE` stripped at ingestion for privacy)
  * `plan_raw` (VARCHAR) — Customer plan string (`PLAN`)
  * `source_file` (VARCHAR) — Name of the monthly CSV file ingested
  * `run_id` (VARCHAR) — Foreign key linking row to `run_log`

* **rejects_tickets** (Quarantined rows set aside during validation with explicit reason codes)
  * `reject_id` (VARCHAR) — Unique identifier for the rejected record
  * `run_id` (VARCHAR) — Batch ID of the pipeline execution
  * `source_file` (VARCHAR) — Origin CSV file name
  * `ticket_id` (VARCHAR) — Ticket reference if present
  * `reason_code` (VARCHAR) — Standardized validation failure code
  * `reason_detail` (VARCHAR) — Specific column value or rule violated
  * `rejected_at` (TIMESTAMP) — Timestamp when the row was quarantined

* **run_log** (Audit log tracking every monthly file load for reconciliation)
  * `run_id` (VARCHAR) — Unique pipeline run identifier
  * `file_name` (VARCHAR) — Monthly CSV or target file processed
  * `loaded_at` (TIMESTAMP) — Timestamp of execution
  * `rows_read` (INTEGER) — Total rows read from the source CSV
  * `rows_loaded` (INTEGER) — Valid rows inserted/upserted into `fact_tickets`
  * `rows_set_aside` (INTEGER) — Invalid or out-of-scope rows written to `rejects_tickets` (`rows_read = rows_loaded + rows_set_aside`)
  * `duration_seconds` (DOUBLE) — Execution time in seconds

* **dim_area** (Standardized geographic service areas across Kochi, Thrissur, and Alappuzha)
  * `area_id` (VARCHAR) — Normalized area key (blank values mapped to `UNALLOCATED`)
  * `area_name` (VARCHAR) — Standardized display name (e.g., `Kakkanad`, `Edappally`, `Unallocated`)
  * `region` (VARCHAR) — District/region grouping

* **dim_category** (Standardized fault categories and SLA targets from `TB_tickets_targets.csv`)
  * `issue_code` (VARCHAR) — Normalized issue type key
  * `issue_group` (VARCHAR) — Canonical fault group used to link repeat complaints
  * `is_in_scope` (BOOLEAN) — `FALSE` for Installation and Billing tickets; `TRUE` for fault tickets
  * `sla_hours_home` (DOUBLE) — Target resolution hours for Home plans
  * `sla_hours_biz` (DOUBLE) — Target resolution hours for Business plans

* **dim_calendar** (Date spine for daily backlog and monthly reporting)
  * `calendar_date` (DATE) — Primary key date
  * `year_month` (VARCHAR) — Reporting month (`YYYY-MM`)
  * `week_ending` (DATE) — Weekly report cutoff date

* **fact_tickets** (Deduplicated, standardized, in-scope fault tickets with 7-day repeat linkage)
  * `ticket_id` (VARCHAR) — Primary key (deduplicated when logged via two channels within 1 hour)
  * `cust_id` (VARCHAR) — Customer connection ID
  * `area_id` (VARCHAR) — Foreign key to `dim_area`
  * `issue_code` (VARCHAR) — Foreign key to `dim_category`
  * `issue_group` (VARCHAR) — Canonical fault group for repeat matching
  * `plan_type` (VARCHAR) — Standardized plan (`HOME`, `BUSINESS`, or `UNKNOWN`)
  * `state` (VARCHAR) — Standardized uppercase status (`OPEN`, `RESOLVED`, `CLOSED`, `AWAITING CUSTOMER`)
  * `via` (VARCHAR) — Intake channel
  * `created_at` (TIMESTAMP) — Parsed creation timestamp
  * `closed_at` (TIMESTAMP) — Parsed closure timestamp (`NULL` if still open)
  * `resolution_hours` (DOUBLE) — Hours elapsed from `created_at` to clock stop
  * `sla_hours` (DOUBLE) — Applicable target hours based on `issue_code` and `plan_type`
  * `within_sla` (BOOLEAN) — Whether `resolution_hours <= sla_hours`
  * `parent_ticket_id` (VARCHAR) — Prior `ticket_id` for the same `cust_id` and `issue_group` within 7 days (`NULL` if initial ticket)
  * `chain_root_id` (VARCHAR) — Original `ticket_id` starting the repeat complaint chain
  * `is_repeat` (BOOLEAN) — `TRUE` if raised within 7 days inclusive of a prior ticket of the same issue group
  * `has_ftr` (BOOLEAN) — First-time resolution flag (`TRUE` if resolved and not followed by a repeat within 7 days)

* **daily_ticket_summary** (Pre-aggregated daily snapshot by area and category)
  * `summary_date` (DATE) — Foreign key to `dim_calendar`
  * `area_id` (VARCHAR) — Foreign key to `dim_area`
  * `issue_code` (VARCHAR) — Foreign key to `dim_category`
  * `tickets_opened` (INTEGER) — Tickets created on `summary_date`
  * `tickets_closed` (INTEGER) — Tickets closed on `summary_date`
  * `tickets_open_eod` (INTEGER) — Tickets still open at end of `summary_date`
  * `tickets_overdue_eod` (INTEGER) — Open tickets past `sla_hours` at end of `summary_date`
  * `repeat_tickets` (INTEGER) — Repeat tickets opened on `summary_date`

## Row-Check Reason Codes

* `TEST_RECORD` — Row has `ISSUE = 'TEST'` and is excluded as non-production test data.
* `OUT_OF_SCOPE_CATEGORY` — Ticket belongs to Installation or Billing, excluded per Section 5.2 and Rule 4.
* `DUPLICATE_MULTI_CHANNEL` — Duplicate `TICKET_ID` or same customer/fault logged across two channels within 1 hour (Rule 7).
* `MISSING_CUSTOMER_ID` — `CUST_ID` is null or blank (cannot evaluate repeat complaints).
* `INVALID_CREATED_DATE` — `CREATED` timestamp is null or fails parsing across all accepted date formats.
* `CLOSED_BEFORE_CREATED` — `CLOSED` timestamp is earlier than `CREATED` timestamp (Rule R4).
* `UNKNOWN_ISSUE_TYPE` — `ISSUE` value does not map to any known category in the issue mapping or targets file.
* `INVALID_STATE` — `STATE` value is not a recognized help-desk status.




## Client Clarifications & Business Rules (Confirmed with Anoop Menon)

1. **SLA Resolution Clock (`RESOLVED` vs. `CLOSED`):**
   - Resolution time stops at **`RESOLVED`**, not **`CLOSED`**.
   - Approximately 60% of tickets undergo automatic system closure exactly 48 hours after the resolved SMS. Whenever a ticket's closing timestamp falls exactly 48 hours after resolution, subtract 48 hours to recover the true resolution time (pending final system-rule confirmation from Ms. Pillai).
2. **Legacy Issue Group Mapping:**
   - Retain legacy/old issue group labels as-is for pre-February records until Ms. Nair provides the official mapping table to the new standardized issue groups.
3. **`AWAITING CUSTOMER` Duration:**
   - Waiting time spent in `AWAITING CUSTOMER` status cannot be measured from the current export files. Report tickets that ended in `AWAITING CUSTOMER` separately and explicitly state that waiting duration is unknown.
4. **October 2026 Timestamp Offset (UTC to Local Time):**
   - Due to a help-desk vendor export setting change in October 2026, timestamps in the October extract were exported in UTC. Add **5 hours and 30 minutes (`+05:30`)** to bring them to local time—apply this adjustment to the **October file only**.
   
   Pending Clarifications

First-Time Resolution ("has_ftr")

- The "resolved_at" field is currently NULL for all records in the available staging data.
- Therefore, a reliable First-Time Resolution (FTR) calculation cannot be performed at this stage.
- As agreed by the team, "has_ftr" will remain NULL until a reliable resolution timestamp or an approved business rule is available.
- No assumptions will be made using "closed_at" as a replacement for "resolved_at".
- This item is pending further clarification from the team/client.
## Open Business Rules & Assumptions (Pending Stakeholder Sign-Off)

The following items will remain open until finalized during Week 4 (Change Request & Release):

1. **Canonical Area Mapping (`dim_area`):** Retain trimmed and uppercase area names from `stg_tickets_clean`. Do not merge or rename areas without approved canonical mappings.

2. **First-Time Resolution (`has_ftr`):** Keep `has_ftr` as NULL until a reliable `resolved_at` timestamp or an approved business definition is available.

3. **Resolution Hours:** Keep `resolution_hours` as NULL when a reliable `RESOLVED` timestamp is missing. Display N/A on the dashboard instead of using `closed_at` or SLA target hours as a substitute.

These items will be reviewed and finalized during Week 4.
