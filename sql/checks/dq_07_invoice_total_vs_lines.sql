-- id: DQ-07
-- name: invoice_total_vs_lines
-- category: reconciliation
-- severity: critical
-- technique: CTE, GROUP BY aggregate, LEFT JOIN, tolerance compare
-- rule: invoices.total_amount equals the sum of its invoice_lines.amount (tolerance 0.005); an invoice with no lines counts as 0. Expected result: 0 rows.
--
-- Why it matters: the header total is what the customer is asked to pay. If it
-- drifts from the detail lines, either the customer is over/under charged or the
-- revenue ledger (built from lines) no longer ties to receivables.
WITH line_sums AS (
    SELECT invoice_id,
           ROUND(SUM(amount), 2) AS lines_total,
           COUNT(*)              AS line_count
    FROM invoice_lines
    GROUP BY invoice_id
)
SELECT i.invoice_id AS entity_id,
       i.total_amount,
       COALESCE(ls.lines_total, 0) AS lines_total,
       ROUND(i.total_amount - COALESCE(ls.lines_total, 0), 2) AS difference
FROM invoices AS i
LEFT JOIN line_sums AS ls ON ls.invoice_id = i.invoice_id
WHERE ABS(i.total_amount - COALESCE(ls.lines_total, 0)) > 0.005;
