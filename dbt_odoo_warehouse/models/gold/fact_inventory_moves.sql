-- NOTE: `quantity` is the done quantity in Odoo 17+. In Odoo <= 16 use `quantity_done`.
-- Valuation uses the CURRENT standard_cost (approximation). For cost at move time,
-- source from stock_valuation_layer instead.
SELECT
    m.id AS move_id,
    m.name AS move_reference,
    CAST(m.date AS DATE) AS move_date,
    TO_CHAR(CAST(m.date AS DATE), 'YYYYMMDD')::INT AS move_date_key,
    m.product_id_id AS product_key,
    m.location_id_name AS source_location,
    m.location_dest_id_name AS dest_location,
     CAST(m.product_uom_qty AS NUMERIC(12,2)) AS qty_done,
    ROUND(CAST(m.product_uom_qty AS NUMERIC(12,2)) * COALESCE(p.standard_cost, 0), 2) AS valuation_amount
FROM {{ source('odoo_bronze', 'stock_move') }} m
LEFT JOIN {{ ref('dim_product') }} p ON m.product_id_id = p.product_key
WHERE m.state = 'done'

