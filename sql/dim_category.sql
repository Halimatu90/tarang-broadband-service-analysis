-- Builds dim_category from validated ticket data and SLA targets.
-- Grain: One row per distinct issue category (issue_code).

CREATE OR REPLACE TABLE dim_category AS

WITH target_categories AS (
    SELECT
        UPPER(TRIM(ISSUE)) AS issue_code,
        CAST(HOME_HRS AS DOUBLE) AS sla_hours_home,
        CAST(BUSINESS_HRS AS DOUBLE) AS sla_hours_biz
    FROM read_csv_auto('data/TB_tickets_targets.csv')
),

staging_categories AS (
    SELECT DISTINCT
        UPPER(TRIM(issue_group)) AS issue_code
    FROM stg_tickets_clean
    WHERE issue_group IS NOT NULL
      AND TRIM(issue_group) <> ''
),

all_categories AS (
    SELECT issue_code FROM target_categories
    UNION
    SELECT issue_code FROM staging_categories
)

SELECT
    c.issue_code,
    c.issue_code AS issue_group,

    CASE
        WHEN c.issue_code IN ('INSTALLATION', 'BILLING', 'TEST')
        THEN FALSE
        ELSE TRUE
    END AS is_in_scope,

    t.sla_hours_home,
    t.sla_hours_biz

FROM all_categories c

LEFT JOIN target_categories t
    ON c.issue_code = t.issue_code;