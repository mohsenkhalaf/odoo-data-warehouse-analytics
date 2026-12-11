SELECT
    id AS product_key,
    default_code AS sku,
    name AS product_name,
    categ_id_id AS category_id,
    categ_id_name AS category_name,
    type AS product_type,
    CAST(list_price AS NUMERIC(12,2)) AS list_price,
    CAST(standard_price AS NUMERIC(12,2)) AS standard_cost
FROM {{ source('odoo_bronze', 'product_product') }}
