WITH dates AS (
    SELECT DISTINCT order_date AS date_day
    FROM {{ ref('stg_sales_orders') }}
)
SELECT
    TO_CHAR(date_day, 'YYYYMMDD')::INT AS date_key,
    date_day,
    EXTRACT(YEAR FROM date_day)::INT AS year,
    EXTRACT(QUARTER FROM date_day)::INT AS quarter,
    EXTRACT(MONTH FROM date_day)::INT AS month,
    TO_CHAR(date_day, 'Month') AS month_name,
    EXTRACT(DOW FROM date_day)::INT AS day_of_week
FROM dates
