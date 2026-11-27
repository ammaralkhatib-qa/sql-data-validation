-- id: DQ-17
-- name: non_positive_amounts
-- category: data-quality
-- severity: major
-- technique: UNION ALL across tables, entity key prefixed with the table name
-- rule: Payments are > 0, invoice totals are >= 0, invoice lines have quantity > 0 and unit_price >= 0. Expected result: 0 rows.
--
-- Why it matters: this model has no credit notes or refunds, so a negative or zero
-- amount is a sign error or an incomplete record.
SELECT 'payments:' || payment_id AS entity_id, 'amount <= 0' AS problem, amount AS value
FROM payments
WHERE amount <= 0
UNION ALL
SELECT 'invoices:' || invoice_id, 'total_amount < 0', total_amount
FROM invoices
WHERE total_amount < 0
UNION ALL
SELECT 'invoice_lines:' || line_id, 'quantity <= 0 or unit_price < 0', unit_price
FROM invoice_lines
WHERE quantity <= 0 OR unit_price < 0;
