SELECT
    id AS line_id,
    order_id_id AS order_id,
    product_id_id AS product_id,
    CAST(product_uom_qty AS NUMERIC(12,2)) AS quantity,
    CAST(price_unit AS NUMERIC(12,2)) AS unit_price,
    CAST(discount AS NUMERIC(5,2)) AS discount_pct,
    CAST(price_subtotal AS NUMERIC(14,2)) AS net_amount,
    CAST(write_date AS TIMESTAMP) AS write_date
FROM {{ source('odoo_bronze', 'sale_order_line') }}
