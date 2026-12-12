-- Full date spine: every day exists, regardless of whether there were sales that day.
-- Adjust the start date with: dbt run --vars '{date_spine_start: "2018-01-01"}'
WITH spine AS (
    SELECT generate_series(
        CAST('{{ var("date_spine_start", "2015-01-01") }}' AS DATE),
        CURRENT_DATE + INTERVAL '2 years',
        INTERVAL '1 day'
    )::DATE AS date_day
)
SELECT
    TO_CHAR(date_day, 'YYYYMMDD')::INT AS date_key,
    date_day,
    EXTRACT(YEAR FROM date_day)::INT AS year,
    EXTRACT(QUARTER FROM date_day)::INT AS quarter,
    EXTRACT(MONTH FROM date_day)::INT AS month,
    TO_CHAR(date_day, 'FMMonth') AS month_name,
    EXTRACT(DOW FROM date_day)::INT AS day_of_week,
    TO_CHAR(date_day, 'FMDay') AS day_name,
    EXTRACT(DOW FROM date_day) IN (0, 6) AS is_weekend
FROM spine  
