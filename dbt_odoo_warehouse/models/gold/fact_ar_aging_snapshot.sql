SELECT
    id AS invoice_id,
    name AS invoice_number,
    partner_id_id AS partner_key,
    CAST(invoice_date AS DATE) AS invoice_date,
    CAST(invoice_date_due AS DATE) AS due_date,
    payment_state,
    CAST(amount_total AS NUMERIC(14,2)) AS invoice_total,
    CAST(amount_residual AS NUMERIC(14,2)) AS open_balance,
    GREATEST(CURRENT_DATE - CAST(invoice_date_due AS DATE), 0) AS days_overdue,
    CASE
        WHEN amount_residual = 0 THEN 'Paid'
        WHEN CURRENT_DATE <= CAST(invoice_date_due AS DATE) THEN 'Current'
        WHEN CURRENT_DATE - CAST(invoice_date_due AS DATE) BETWEEN 1 AND 30 THEN '1-30 Days'
        WHEN CURRENT_DATE - CAST(invoice_date_due AS DATE) BETWEEN 31 AND 60 THEN '31-60 Days'
        WHEN CURRENT_DATE - CAST(invoice_date_due AS DATE) BETWEEN 61 AND 90 THEN '61-90 Days'
        ELSE '90+ Days'
    END AS aging_bucket
FROM {{ source('odoo_bronze', 'account_move') }}
WHERE state = 'posted' AND move_type = 'out_invoice'
