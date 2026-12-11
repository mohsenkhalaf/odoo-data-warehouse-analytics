SELECT
    id AS partner_key,
    name AS partner_name,
    email,
    city,
    country_id_name AS country,
    CASE WHEN customer_rank > 0 THEN TRUE ELSE FALSE END AS is_customer,
    CASE WHEN supplier_rank > 0 THEN TRUE ELSE FALSE END AS is_vendor
FROM {{ source('odoo_bronze', 'res_partner') }}
