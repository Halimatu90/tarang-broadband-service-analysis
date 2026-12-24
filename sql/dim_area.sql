-- Builds dim_area with standardized area names.
-- Unconfirmed area mappings are marked UNKNOWN/UNMAPPED.
-- Region mapping is pending confirmation, so region remains NULL.
-- Grain: One row per standardized service area (area_name).

CREATE OR REPLACE TABLE dim_area AS

WITH normalized_areas AS (
    SELECT DISTINCT
        CASE
            WHEN UPPER(TRIM(region)) IN (
                'ALUMA',
                'ALWAVE',
                'KKD',
                'STC',
                'UNKNOWN'
            )
                THEN 'UNKNOWN/UNMAPPED'

            WHEN UPPER(TRIM(region)) IN (
                'EDAPALLY',
                'EDAPPALLY'
            )
                THEN 'EDAPPALLY'

            ELSE UPPER(TRIM(region))
        END AS area_name

    FROM stg_tickets_clean

    WHERE region IS NOT NULL
      AND TRIM(region) <> ''
)

SELECT
    ROW_NUMBER() OVER (ORDER BY area_name) AS area_id,
    area_name,
    NULL::VARCHAR AS region

FROM normalized_areas;