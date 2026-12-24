-- Builds fact_tickets from validated staging data.
-- Grain: One row per deduplicated in-scope fault ticket (ticket_id).

CREATE OR REPLACE TABLE fact_tickets AS

SELECT
    s.ticket_id,
    s.cust_id,
    a.area_id,
    c.issue_code,
    s.issue_group,

    CASE
        WHEN UPPER(TRIM(s.plan)) IN ('BIZ', 'BUSINESS')
            THEN 'BUSINESS'
        WHEN UPPER(TRIM(s.plan)) IN ('HOME', 'HOME 300', 'HOME 100')
            THEN 'HOME'
        ELSE 'UNKNOWN'
    END AS plan_type,

    UPPER(TRIM(s.status)) AS state,
    s.via,
    s.created_at,
    s.closed_at,

    CASE
        WHEN UPPER(TRIM(s.status)) = 'CLOSED'
            THEN s.sla_hours
        ELSE NULL
    END AS resolution_hours,

    CASE
        WHEN UPPER(TRIM(s.plan)) IN ('BIZ', 'BUSINESS')
            THEN c.sla_hours_biz
        WHEN UPPER(TRIM(s.plan)) IN ('HOME', 'HOME 300', 'HOME 100')
            THEN c.sla_hours_home
        ELSE NULL
    END AS sla_hours,

    CASE
        WHEN UPPER(TRIM(s.status)) <> 'CLOSED'
            THEN NULL
        WHEN s.sla_hours IS NULL
            THEN NULL
        WHEN UPPER(TRIM(s.plan)) IN ('BIZ', 'BUSINESS')
             AND c.sla_hours_biz IS NOT NULL
            THEN s.sla_hours <= c.sla_hours_biz
        WHEN UPPER(TRIM(s.plan)) IN ('HOME', 'HOME 300', 'HOME 100')
             AND c.sla_hours_home IS NOT NULL
            THEN s.sla_hours <= c.sla_hours_home
        ELSE NULL
    END AS within_sla,

    NULL AS parent_ticket_id,
    NULL AS chain_root_id,
    FALSE AS is_repeat,
    NULL AS has_ftr

FROM stg_tickets_clean s

JOIN dim_category c
    ON UPPER(TRIM(s.issue_group)) = c.issue_code

LEFT JOIN dim_area a
    ON a.area_name =
        CASE
            WHEN UPPER(TRIM(s.region)) IN (
                'ALUMA',
                'ALWAVE',
                'KKD',
                'STC',
                'UNKNOWN'
            )
                THEN 'UNKNOWN/UNMAPPED'

            WHEN UPPER(TRIM(s.region)) IN (
                'EDAPALLY',
                'EDAPPALLY'
            )
                THEN 'EDAPPALLY'

            ELSE UPPER(TRIM(s.region))
        END

WHERE c.is_in_scope = TRUE;