SELECT
    id AS order_id,
    name AS order_number,
    partner_id_id AS partner_id,
    user_id_id AS salesperson_id,
    user_id_name AS salesperson_name,
    CAST(date_order AS TIMESTAMP) AS order_timestamp,
    CAST(date_order AS DATE) AS order_date,
    state AS order_state,
    CAST(amount_untaxed AS NUMERIC(14,2)) AS amount_untaxed,
    CAST(amount_tax AS NUMERIC(14,2)) AS amount_tax,
    CAST(amount_total AS NUMERIC(14,2)) AS amount_total,
    CAST(write_date AS TIMESTAMP) AS write_date
FROM {{ source('odoo_bronze', 'sale_order') }}
WHERE state IN ('sale', 'done')
