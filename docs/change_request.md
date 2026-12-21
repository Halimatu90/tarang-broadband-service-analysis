Prepared By:* Lisa  
*Date: 17th December, 2026  

## 1. What Changes
To apply the requested updates to our Tarang Broadband analytics pipeline:
* *Data Cleaning (src/validator.py):* Standardize incoming service zone names into our five main regions (Central, East, North, South, West) and map older pre-February issue labels (like NET DOWN) to standard categories (CONNECTIVITY OUTAGE).
* *KPI Rules (src/measures.py):* Exclude auto-closed tickets that do not have customer resolution confirmation from counting as First-Time Resolutions (has_ftr), ensuring SLA scores remain accurate.
* *Dashboard (app/dashboard.py):* No manual chart changes needed—the dashboard automatically updates once the pipeline recalculates the numbers.

## 2. Effort Required
* *Estimated Time:* About 3 to 4 hours total (half a working day).
* *Breakdown:*
  * Updating mapping and KPI rules in src/validator.py and src/measures.py (~2.5 hours)
  * Adding unit tests in tests/ to verify the new rules work properly (~1 hour)
  * Rebuilding the pipeline and checking the dashboard (~30 minutes)

## 3. Risks and How We Handle Them
* *Risk 1 — Unrecognized old labels:* If raw data contains a new or misspelled zone/category name, it could be left out of reports.  
  * How we prevent it: Our validator automatically logs unrecognized records in run_log instead of silently deleting them.
* *Risk 2 — Slight shift in past SLA percentages:* Changing how auto-closed tickets are counted may lower historical SLA numbers slightly.  
  * How we prevent it: We will note the rule update clearly in our findings report and recalculate all dates consistently using our one-command rebuild.
* *Risk 3 — Accidentally breaking working code:* Editing rules could affect  existing pipeline steps.  
  * How we prevent it: We run our automated pytest checks before merging any updates to make sure all tests pass.
