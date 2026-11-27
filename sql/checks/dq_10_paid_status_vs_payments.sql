-- id: DQ-10
-- name: paid_status_vs_payments
-- category: reconciliation
-- severity: critical
-- technique: CTE, SUM aggregate, LEFT JOIN, COALESCE, status/amount cross-check
-- rule: Invoice status must agree with the money received: 'paid' needs payments >= total, 'open' must not be fully paid. Expected result: 0 rows.
--
-- Why it matters: a status that disagrees with the payments drives wrong dunning
-- (customers chased for money they paid) or unbilled revenue shown as collected.
WITH paid AS (
    SELECT invoice_id, ROUND(SUM(amount), 2) AS paid_total
    FROM payments
    GROUP BY invoice_id
)
SELECT i.invoice_id AS entity_id,
       i.status,
       i.total_amount,
       COALESCE(paid.paid_total, 0) AS paid_total
FROM invoices AS i
LEFT JOIN paid ON paid.invoice_id = i.invoice_id
WHERE (i.status = 'paid' AND COALESCE(paid.paid_total, 0) < i.total_amount - 0.005)
   OR (i.status = 'open' AND i.total_amount > 0
       AND COALESCE(paid.paid_total, 0) >= i.total_amount - 0.005);
