-- Builds daily_ticket_summary.
-- Grain: One row per date, area and issue category.

CREATE OR REPLACE TABLE daily_ticket_summary AS

WITH date_range AS (
    SELECT
        CAST(generate_series AS DATE) AS summary_date
    FROM GENERATE_SERIES(
        (SELECT MIN(CAST(created_at AS DATE)) FROM fact_tickets),
        (SELECT GREATEST(
            MAX(CAST(created_at AS DATE)),
            MAX(CAST(closed_at AS DATE))
        ) FROM fact_tickets),
        INTERVAL '1 day'
    )
),

area_categories AS (
    SELECT DISTINCT
        area_id,
        issue_code
    FROM fact_tickets
),

daily_grid AS (
    SELECT
        d.summary_date,
        a.area_id,
        a.issue_code
    FROM date_range d
    CROSS JOIN area_categories a
)

SELECT
    g.summary_date,
    g.area_id,
    g.issue_code,

    COUNT(*) FILTER (
        WHERE CAST(f.created_at AS DATE) = g.summary_date
    ) AS tickets_opened,

    COUNT(*) FILTER (
        WHERE CAST(f.closed_at AS DATE) = g.summary_date
    ) AS tickets_closed,

    COUNT(*) FILTER (
        WHERE f.created_at < g.summary_date + INTERVAL '1 day'
          AND (
              f.closed_at IS NULL
              OR f.closed_at >= g.summary_date + INTERVAL '1 day'
          )
    ) AS tickets_open_eod,

    COUNT(*) FILTER (
        WHERE f.created_at < g.summary_date + INTERVAL '1 day'
          AND (
              f.closed_at IS NULL
              OR f.closed_at >= g.summary_date + INTERVAL '1 day'
          )
          AND f.state = 'OPEN'
          AND f.sla_hours IS NOT NULL
          AND f.created_at + f.sla_hours * INTERVAL '1 hour'
              < g.summary_date + INTERVAL '1 day'
    ) AS tickets_overdue_eod,

    COUNT(*) FILTER (
        WHERE f.is_repeat = TRUE
          AND CAST(f.created_at AS DATE) = g.summary_date
    ) AS repeat_tickets

FROM daily_grid g

LEFT JOIN fact_tickets f
    ON f.area_id = g.area_id
    AND f.issue_code = g.issue_code
    AND f.created_at < g.summary_date + INTERVAL '1 day'

GROUP BY
    g.summary_date,
    g.area_id,
    g.issue_code

ORDER BY
    g.summary_date,
    g.area_id,
    g.issue_code;