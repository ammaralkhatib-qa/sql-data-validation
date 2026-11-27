-- id: DQ-09
-- name: overpaid_invoices
-- category: reconciliation
-- severity: critical
-- technique: CTE, SUM aggregate per invoice, JOIN
-- rule: The sum of payments per invoice must not exceed the invoice total (tolerance 0.005). Expected result: 0 rows.
--
-- Why it matters: covers both one payment larger than the invoice and several
-- payments that together exceed it (e.g. duplicates). The excess is a refund liability.
WITH paid AS (
    SELECT invoice_id,
           ROUND(SUM(amount), 2) AS paid_total,
           COUNT(*)              AS payment_count
    FROM payments
    GROUP BY invoice_id
)
SELECT i.invoice_id AS entity_id,
       i.total_amount,
       paid.paid_total,
       paid.payment_count,
       ROUND(paid.paid_total - i.total_amount, 2) AS excess
FROM invoices AS i
JOIN paid ON paid.invoice_id = i.invoice_id
WHERE paid.paid_total > i.total_amount + 0.005;
