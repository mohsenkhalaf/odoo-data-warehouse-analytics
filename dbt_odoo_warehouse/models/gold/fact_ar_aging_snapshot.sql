-- Point-in-time AR aging as of the run date (snapshot_date).
-- For true history, wrap this in a dbt snapshot or append it to an incremental table by snapshot_date.
-- Uses *_signed amounts (company currency, credit notes negative).
SELECT
    id AS invoice_id,
    name AS invoice_number,
    move_type,
    partner_id_id AS partner_key,
    CAST(invoice_date AS DATE) AS invoice_date,
    CAST(invoice_date_due AS DATE) AS due_date,
    payment_state,
    CAST(amount_total AS NUMERIC(14,2)) AS invoice_total,
    CAST(amount_residual AS NUMERIC(14,2)) AS open_balance,
    CURRENT_DATE AS snapshot_date,
    CASE
        WHEN invoice_date_due IS NULL THEN NULL
        ELSE GREATEST(CURRENT_DATE - CAST(invoice_date_due AS DATE), 0)
    END AS days_overdue,
    CASE
        WHEN amount_residual = 0 THEN 'Paid'
        WHEN invoice_date_due IS NULL THEN 'No Due Date'
        WHEN CURRENT_DATE <= CAST(invoice_date_due AS DATE) THEN 'Current'
        WHEN CURRENT_DATE - CAST(invoice_date_due AS DATE) <= 30 THEN '1-30 Days'
        WHEN CURRENT_DATE - CAST(invoice_date_due AS DATE) <= 60 THEN '31-60 Days'
        WHEN CURRENT_DATE - CAST(invoice_date_due AS DATE) <= 90 THEN '61-90 Days'
        ELSE '90+ Days'
    END AS aging_bucket
FROM {{ source('odoo_bronze', 'account_move') }}
WHERE state = 'posted'
  AND move_type IN ('out_invoice', 'out_refund')
