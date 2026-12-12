SELECT
    l.line_id,
    o.order_id,
    o.order_number,
    TO_CHAR(o.order_date, 'YYYYMMDD')::INT AS order_date_key,
    o.partner_id AS partner_key,
    l.product_id AS product_key,
    o.salesperson_name,
    l.quantity,
    l.unit_price,
    l.discount_pct,
    l.net_amount,
    ROUND(l.quantity * COALESCE(p.standard_cost, 0), 2) AS total_cost,
    ROUND(l.net_amount - (l.quantity * COALESCE(p.standard_cost, 0)), 2) AS gross_margin
FROM {{ ref('stg_sales_lines') }} l
INNER JOIN {{ ref('stg_sales_orders') }} o ON l.order_id = o.order_id
LEFT JOIN {{ ref('dim_product') }} p ON l.product_id = p.product_key
