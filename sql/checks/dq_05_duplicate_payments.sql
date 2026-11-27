-- id: DQ-05
-- name: duplicate_payments
-- category: integrity
-- severity: critical
-- technique: CTE, window function ROW_NUMBER() OVER (PARTITION BY ...)
-- rule: The same payment (invoice, amount, method, calendar day) must not be booked twice. Expected result: 0 rows.
--
-- Why it matters: typical result of a retried gateway callback; the customer is
-- credited twice. The first booking is kept, every later copy is reported.
WITH ranked AS (
    SELECT payment_id,
           invoice_id,
           amount,
           method,
           paid_at,
           ROW_NUMBER() OVER (
               PARTITION BY invoice_id, amount, method, DATE(paid_at)
               ORDER BY payment_id
           ) AS occurrence
    FROM payments
)
SELECT payment_id AS entity_id, invoice_id, amount, method, paid_at, occurrence
FROM ranked
WHERE occurrence > 1;
