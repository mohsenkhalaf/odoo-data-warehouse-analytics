SELECT
    id AS partner_key,
    name AS partner_name,
    email,
    city,
    country_id_name AS country,
    COALESCE(customer_rank, 0) > 0 AS is_customer,
    COALESCE(supplier_rank, 0) > 0 AS is_vendor
FROM {{ source('odoo_bronze', 'res_partner') }}
