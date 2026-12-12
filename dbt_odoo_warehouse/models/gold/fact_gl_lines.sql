SELECT
    l.id AS line_id,
    l.move_id_id AS move_id,
    CAST(l.date AS DATE) AS entry_date,
    TO_CHAR(CAST(l.date AS DATE), 'YYYYMMDD')::INT AS entry_date_key,
    l.account_id_id AS account_key,
    l.partner_id_id AS partner_key,
    CAST(l.debit AS NUMERIC(14,2)) AS debit,
    CAST(l.credit AS NUMERIC(14,2)) AS credit,
    CAST(l.debit - l.credit AS NUMERIC(14,2)) AS balance
FROM {{ source('odoo_bronze', 'account_move_line') }} l
INNER JOIN {{ source('odoo_bronze', 'account_move') }} m
    ON l.move_id_id = m.id
WHERE m.state = 'posted'
