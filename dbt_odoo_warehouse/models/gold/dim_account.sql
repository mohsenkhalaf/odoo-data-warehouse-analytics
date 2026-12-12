SELECT
    id AS account_key,
    code AS account_code,
    name AS account_name,
    account_type,
    CASE
        WHEN account_type IN ('income', 'income_other') THEN 'Revenue'
        WHEN account_type = 'expense_direct_cost' THEN 'COGS'
        WHEN account_type IN ('expense', 'expense_depreciation') THEN 'Operating Expense'
        WHEN account_type LIKE 'asset\_%' OR account_type LIKE 'liability\_%'
             OR account_type LIKE 'equity%' THEN 'Balance Sheet'
        WHEN account_type = 'off_balance' THEN 'Off Balance'
        ELSE 'Other'
    END AS pl_group
FROM {{ source('odoo_bronze', 'account_account') }}
