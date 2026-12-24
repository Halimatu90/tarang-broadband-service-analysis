-- Builds dim_calendar: one row per calendar date.

CREATE OR REPLACE TABLE dim_calendar AS

SELECT
    calendar_date,
    STRFTIME(calendar_date, '%Y-%m') AS year_month,
    CAST(
        calendar_date
        + ((7 - DAYOFWEEK(calendar_date) + 7) % 7) * INTERVAL '1 day'
        AS DATE
    ) AS week_ending

FROM (
    SELECT
        CAST(generate_series AS DATE) AS calendar_date
    FROM GENERATE_SERIES(
        DATE '2025-11-01',
        DATE '2025-11-30',
        INTERVAL '1 day'
    )
);