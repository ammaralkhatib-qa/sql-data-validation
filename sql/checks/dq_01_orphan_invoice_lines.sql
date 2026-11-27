-- id: DQ-01
-- name: orphan_invoice_lines
-- category: integrity
-- severity: critical
-- technique: LEFT JOIN anti-join
-- rule: Every invoice line must belong to an existing invoice. Expected result: 0 rows.
--
-- Why it matters: a line without its invoice is revenue that is never billed
-- (or a deleted invoice whose lines were left behind).
SELECT l.line_id    AS entity_id,
       l.invoice_id AS missing_invoice_id,
       l.description,
       l.amount
FROM invoice_lines AS l
LEFT JOIN invoices AS i ON i.invoice_id = l.invoice_id
WHERE i.invoice_id IS NULL;
