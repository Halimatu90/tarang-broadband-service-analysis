# Tarang Broadband – Findings Report

## CivicPulse Release 1.0

## 1. Executive Summary

This report analyses repeat complaints in Tarang Broadband's service-ticket data from November 2025 to October 2026.

The analysis focuses on identifying areas and issue types with high repeat complaints and estimating the potential reduction in repeat-ticket workload if the five worst-performing areas achieve the network-average repeat rate.

Final repeat counts and area-wise results must be taken from the validated `fact_tickets` table after the repeat-logic process has completed.

## 2. Client's Question and Direct Answer

The client wants to know:

- Which areas have the highest repeat-complaint rates?
- Which issue types generate the most repeat complaints?
- How many repeat-ticket cases per month could potentially be avoided if the five worst-performing areas matched the network average?

These questions are addressed through the area-wise and issue-wise repeat analysis in this report.

The final numerical results will be confirmed against the validated warehouse output before client sign-off.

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

Area-wise repeat performance is calculated using the validated area mapping in the warehouse.

The analysis identifies areas with higher repeat rates so that service-quality investigations can be prioritised.

The five highest-repeat-rate areas should be confirmed from the final `fact_tickets` output.

Tickets without a valid area mapping should be reported as Unallocated or UNKNOWN/UNMAPPED, as applicable.

## 5. Repeat Complaints by Issue Type

Issue-wise analysis identifies which fault categories contribute most to repeat complaints.

The report groups complaints using the normalized `issue_group` field.

Slow Speed, No Internet, WiFi Issue, Frequent Disconnection, Link Down and ONT Fault are among the issue categories to examine.

Final repeat counts and rates for each category must be taken from the validated warehouse results.

## 6. Estimated Technician Visits Saved

The potential reduction is estimated by comparing repeat complaints in the five worst-performing areas with the number expected if those areas achieved the overall network repeat rate.

Calculation:

- Expected repeat tickets = Eligible tickets in the five areas × Network repeat rate.
- Potential reduction = Actual repeat tickets − Expected repeat tickets.
- Monthly potential reduction = Annual potential reduction ÷ 12.

This is a repeat-ticket workload estimate, not a verified number of technician visits saved.

Actual technician visits saved must be confirmed using technician visit records. Some complaints may be resolved remotely, and one ticket does not necessarily represent one technician visit.

## 7. First-Time Resolution by Area and Month

First-Time Resolution (FTR) cannot be reliably calculated without a confirmed resolution timestamp and complete subsequent-resolution history.

The CLOSED timestamp must not automatically be treated as the actual RESOLVED timestamp.

FTR should remain unreported until the required resolution data and business rules are confirmed.

## 8. Resolution Time and Customer Waiting Time

Resolution time requires a reliable resolution timestamp.

Customer waiting time requires event history showing when a ticket entered and left the AWAITING CUSTOMER state.

The available source exports do not provide sufficient event history to separate these durations reliably.

These measures should remain unreported until the required data is available.

## 9. Key Findings and Limitations

The analysis is designed to identify:

1. The overall repeat-complaint rate.
2. Areas with the highest repeat rates.
3. Issue types contributing the most repeat complaints.
4. Potential repeat-ticket reduction if the five worst-performing areas reach the network average.

Limitations:

- Missing customer IDs prevent reliable repeat matching for those tickets.
- Issue-name normalization and area mapping must follow the approved warehouse rules.
- Actual technician visit records are not available in the current analysis.
- FTR and customer waiting duration cannot be reliably measured without additional event data.
- Final numerical results require validation against the completed repeat-logic pipeline.

## 10. Recommendations

1. Prioritise the five highest-repeat-rate areas for service-quality reviews.
2. Investigate issue categories with the highest repeat counts, especially recurring network and connectivity problems.
3. Improve first-time repair practices and perform root-cause analysis for repeated complaints.
4. Capture technician visit IDs and confirmed resolution timestamps.
5. Maintain complete customer-wait event history.
6. Confirm standard area and issue mappings before final client sign-off.

## 11. Data and Query References

- Source archive: `TB_tickets_Nov25_Oct26.zip`.
- Business requirements: `TarangBroadband-BRD-v1.0.pdf`.
- Main analytical table: `fact_tickets`.
- Repeat calculation logic: `update_repeat_logic.py`.
- Repeat validation: `check_repeat_results.py`.
- Calculation SQL: `sql/findings_report.sql`.
- Repeat rule: Same customer ID and same normalized issue group within seven inclusive calendar days.
- Customer names and phone numbers are excluded from reporting.

Final numerical findings should be updated after validation of the warehouse output.
