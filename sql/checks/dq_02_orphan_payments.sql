-- id: DQ-02
-- name: orphan_payments
-- category: integrity
-- severity: critical
-- technique: LEFT JOIN anti-join
-- rule: Every payment must reference an existing invoice. Expected result: 0 rows.
--
-- Why it matters: money was received that cannot be allocated to any invoice,
-- so the customer balance and the cash reconciliation are wrong.
SELECT p.payment_id AS entity_id,
       p.invoice_id AS missing_invoice_id,
       p.amount,
       p.paid_at
FROM payments AS p
LEFT JOIN invoices AS i ON i.invoice_id = p.invoice_id
WHERE i.invoice_id IS NULL;
