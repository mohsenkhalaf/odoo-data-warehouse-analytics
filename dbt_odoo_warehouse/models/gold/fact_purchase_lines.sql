SELECT
    l.id AS line_id,
    l.order_id_id AS order_id,
    l.product_id_id AS product_key,
    o.partner_id_id AS vendor_key,
    CAST(o.date_order AS DATE) AS order_date,
    TO_CHAR(CAST(o.date_order AS DATE), 'YYYYMMDD')::INT AS order_date_key,
    CAST(l.product_qty AS NUMERIC(14,2)) AS quantity,
    CAST(l.price_unit AS NUMERIC(14,2)) AS price_unit,
    CAST(l.price_subtotal AS NUMERIC(14,2)) AS subtotal
FROM {{ source('odoo_bronze', 'purchase_order_line') }} l
INNER JOIN {{ source('odoo_bronze', 'purchase_order') }} o
    ON l.order_id_id = o.id
WHERE o.state IN ('purchase', 'done')
