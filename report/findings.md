# Tarang Broadband – Findings Report

## CivicPulse Release 1.0

## 1. Executive Summary

This report analyses repeat complaints in Tarang Broadband's service-ticket data from November 2025 to October 2026.

The finalized warehouse pipeline processed 2,204 fact tickets, of which 2,172 had non-null customer IDs and were eligible for repeat analysis.

The analysis identified 95 repeat tickets, resulting in an overall repeat rate of 4.37%.

The findings highlight areas and issue categories with higher repeat-complaint rates to support service-quality investigations and operational improvements.

These results are based on the latest successful pipeline run and validated `fact_tickets` table.

## 2. Client's Question and Direct Answer

The client wants to know:

- Which areas have the highest repeat-complaint rates?
- Which issue types generate the most repeat complaints?
- How many repeat-ticket cases per month could potentially be avoided if the five worst-performing areas matched the network average?

Based on the validated warehouse output:

- Total fact tickets: 2,204.
- Eligible tickets with non-null customer IDs: 2,172.
- Repeat tickets: 95.
- Overall repeat rate: 4.37%.

The area-wise and issue-wise findings are presented in the following sections.

The technician workload reduction estimate requires confirmation of the five highest-performing properly mapped areas before a reliable estimate can be reported.

## 3. Scope and Data Used

- Analysis period: November 2025 to October 2026.
- Source: 12 monthly ticket exports and the supplied targets file.
- Main analytical table: `fact_tickets`.
- Repeat matching uses the same customer ID and normalized issue group within seven inclusive calendar days.
- Duplicate channel records are handled during data preparation.
- Installation, billing and TEST records are excluded from in-scope fault analysis.
- Tickets with missing customer IDs cannot be reliably linked into repeat chains.
- Customer names and phone numbers are excluded from reporting.

## 4. Repeat Complaints by Area

Area-wise repeat performance was calculated using the validated `fact_tickets` table.

The five highest repeat-rate entries in the warehouse output are:

| Area | Eligible Tickets | Repeat Tickets | Repeat Rate |
|---|---:|---:|---:|
| CHERTHALA | 182 | 16 | 8.79% |
| ALUVA | 167 | 13 | 7.78% |
| OLLUR | 148 | 10 | 6.76% |
| UNKNOWN/UNMAPPED | 89 | 6 | 6.74% |
| FORT KOCHI | 154 | 10 | 6.49% |

CHERTHALA has the highest repeat-complaint rate at 8.79%, followed by ALUVA at 7.78%.

Note: `UNKNOWN/UNMAPPED` represents tickets without a confirmed area mapping. It is not an actual service area and should be investigated separately. Therefore, the output above contains four properly mapped service areas among its five entries.
## 5. Repeat Complaints by Issue Type

Issue-wise repeat performance was calculated using the normalized `issue_group` field in the validated `fact_tickets` table.

| Issue Group | Eligible Tickets | Repeat Tickets | Repeat Rate |
|---|---:|---:|---:|
| SLOW SPEED | 473 | 37 | 7.82% |
| FREQUENT DISCONNECTION | 339 | 18 | 5.31% |
| WIFI ISSUE | 273 | 12 | 4.40% |
| NO INTERNET | 520 | 20 | 3.85% |
| LINK DOWN | 139 | 5 | 3.60% |
| ONT FAULT | 161 | 3 | 1.86% |
| LOW SPEED | 63 | 0 | 0.00% |
| INTERNET DOWN | 70 | 0 | 0.00% |
| NO CONNECTIVITY | 65 | 0 | 0.00% |
| SPEED ISSUE | 46 | 0 | 0.00% |
| LOS / LINK DOWN | 23 | 0 | 0.00% |

SLOW SPEED has the highest repeat-complaint rate at 7.82%, with 37 repeat tickets.

NO INTERNET has the largest number of eligible tickets (520) and 20 repeat tickets.

These findings can help the operations team prioritize investigations into recurring service issues.
## 6. Estimated Technician Visits Saved

The client asked how many repeat-ticket cases per month could potentially be avoided if the five worst-performing service areas matched the network average.

A reliable estimate cannot yet be reported because the current top-five warehouse output includes `UNKNOWN/UNMAPPED`, which is not an actual service area. The next highest properly mapped service area must be identified before selecting five actual areas.

The estimate should be calculated using:

- Expected repeat tickets = Eligible tickets in the selected five areas × Network repeat rate.
- Potential repeat-ticket reduction = Actual repeat tickets in the selected five areas − Expected repeat tickets.
- Average monthly potential reduction = Annual potential reduction ÷ 12.

This is an estimate of potentially avoided repeat-ticket cases, not a verified count of technician visits. Actual technician visit records would be required to measure visits saved.
## 7. First-Time Resolution by Area and Month

First-Time Resolution (FTR) measures whether a customer's issue was resolved without a repeat complaint within the defined follow-up period.

The current dataset does not contain a sufficiently reliable resolution timestamp and complete resolution history to calculate FTR accurately.

A ticket's `CLOSED` timestamp cannot automatically be treated as its actual `RESOLVED` timestamp.

Therefore, FTR by area and month is not reported in this release. It can be calculated once reliable resolution timestamps and follow-up records are available.

## 8. Resolution Time and Customer Waiting Time

Accurate resolution-time analysis requires a reliable timestamp showing when each ticket was actually resolved.

Customer waiting time also requires a complete event history showing when a ticket entered and exited the `AWAITING CUSTOMER` status.

The current source data does not provide sufficient reliable information for these calculations.

Therefore:
- Median and 90th percentile resolution times are not reported.
- Customer waiting time is not reported.
- `CLOSED` timestamps are not substituted for actual resolution timestamps.

These measures can be added when the required event-level data becomes available.
## 9. Key Findings and Limitations

### Key Findings

- The finalized warehouse contains 2,204 fact tickets.
- 2,172 tickets were eligible for repeat analysis because they had non-null customer IDs.
- 95 repeat tickets were identified.
- The overall repeat-complaint rate is 4.37%.
- CHERTHALA has the highest mapped area repeat rate at 8.79%.
- SLOW SPEED has the highest issue-wise repeat rate at 7.82%.
- NO INTERNET has the highest eligible ticket volume, with 520 tickets.

### Limitations

- Tickets with missing customer IDs cannot be reliably linked for repeat analysis.
- `UNKNOWN/UNMAPPED` is not an actual service area.
- The five highest entries include an unmapped category; the fifth actual service area still needs to be identified.
- Technician visit records are unavailable, so actual visits saved cannot be measured.
- Reliable resolution timestamps and complete customer-wait event history are unavailable.
- FTR and resolution-time metrics are therefore not reported.

## 10. Recommendations

Based on the validated findings, the following actions are recommended:

1. Prioritize CHERTHALA, ALUVA, OLLUR and FORT KOCHI for repeat-complaint investigation.
2. Investigate recurring SLOW SPEED complaints because this issue group has the highest repeat rate.
3. Review NO INTERNET complaints because they have the largest eligible ticket volume.
4. Investigate root causes of frequent disconnections and WiFi issues.
5. Review the `UNKNOWN/UNMAPPED` tickets and improve area mapping.
6. Maintain reliable resolution timestamps and complete ticket-status history to support FTR and resolution-time analysis.
7. Capture technician visit records to measure actual repeat visits and operational savings.
8. Monitor repeat-complaint rates regularly to evaluate service-quality improvements.

## 11. Data and Query References

The analysis is based on the following project resources:

- Source data: `TB_tickets_Nov25_Oct26.zip`
- Business Requirements Document (BRD)
- Finalized warehouse table: `fact_tickets`
- Repeat logic implementation: `update_repeat_logic.py`
- Repeat validation script: `check_repeat_results.py`
- Findings report SQL: `sql/findings_report.sql`

### Repeat Complaint Definition

A repeat complaint is identified when the same customer (`cust_id`) reports the same normalized issue group (`issue_group`) again within seven inclusive calendar days.

### Data Handling

- Duplicate channel records are handled during data preparation.
- Tickets without customer IDs are excluded from repeat-rate eligibility.
- Personally identifiable information (PII), including customer names and phone numbers, is excluded from analytical reporting.
- Area and issue categories use standardized warehouse mappings.
