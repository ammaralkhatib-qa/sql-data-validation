-- id: DQ-15
-- name: payment_before_invoice_issued
-- category: business-rule
-- severity: major
-- technique: JOIN, timestamp comparison
-- rule: A payment cannot be received before the invoice it pays was issued (both stored in UTC). Expected result: 0 rows.
--
-- Why it matters: a payment that predates its invoice means a wrong invoice link
-- or a clock/timezone problem between the billing and payment systems.
SELECT p.payment_id AS entity_id,
       p.invoice_id,
       p.paid_at,
       i.issued_at
FROM payments AS p
JOIN invoices AS i ON i.invoice_id = p.invoice_id
WHERE p.paid_at < i.issued_at;
