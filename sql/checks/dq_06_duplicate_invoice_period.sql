-- id: DQ-06
-- name: duplicate_invoice_period
-- category: integrity
-- severity: critical
-- technique: CTE, window function ROW_NUMBER() OVER (PARTITION BY ...)
-- rule: A subscription is invoiced at most once per billing period. Expected result: 0 rows.
--
-- Why it matters: a re-run of the billing batch that is not idempotent bills the customer twice.
WITH ranked AS (
    SELECT invoice_id,
           subscription_id,
           period_start,
           total_amount,
           ROW_NUMBER() OVER (
               PARTITION BY subscription_id, period_start
               ORDER BY invoice_id
           ) AS occurrence
    FROM invoices
)
SELECT invoice_id AS entity_id, subscription_id, period_start, total_amount, occurrence
FROM ranked
WHERE occurrence > 1;
