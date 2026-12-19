
-- CivicPulse Release 1.0
-- Findings Report: Repeat Complaints

-- 1. Overall repeat summary
SELECT
    COUNT(*) AS eligible_tickets,
    SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END) AS repeat_tickets,
    ROUND(
        100.0 * SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0), 2
    ) AS repeat_rate_pct
FROM fact_tickets
WHERE cust_id IS NOT NULL
  AND TRIM(CAST(cust_id AS VARCHAR)) <> '';

-- 2. Repeat complaints by area
SELECT
    area_id,
    COUNT(*) AS eligible_tickets,
    SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END) AS repeat_tickets,
    ROUND(
        100.0 * SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0), 2
    ) AS repeat_rate_pct
FROM fact_tickets
WHERE cust_id IS NOT NULL
  AND TRIM(CAST(cust_id AS VARCHAR)) <> ''
GROUP BY area_id
ORDER BY repeat_rate_pct DESC;

-- 3. Repeat complaints by issue type
SELECT
    issue_group,
    COUNT(*) AS eligible_tickets,
    SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END) AS repeat_tickets,
    ROUND(
        100.0 * SUM(CASE WHEN is_repeat THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0), 2
    ) AS repeat_rate_pct
FROM fact_tickets
WHERE cust_id IS NOT NULL
  AND TRIM(CAST(cust_id AS VARCHAR)) <> ''
GROUP BY issue_group
ORDER BY repeat_tickets DESC;
