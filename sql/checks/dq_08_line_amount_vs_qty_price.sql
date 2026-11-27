-- id: DQ-08
-- name: line_amount_vs_qty_price
-- category: reconciliation
-- severity: major
-- technique: row-level arithmetic with rounding tolerance
-- rule: invoice_lines.amount equals quantity x unit_price rounded to 2 decimals (tolerance 0.005). Expected result: 0 rows.
--
-- Why it matters: catches rounding bugs and manual edits of a single line that
-- DQ-07 would only see indirectly once the header total is also touched.
SELECT line_id AS entity_id,
       invoice_id,
       quantity,
       unit_price,
       amount,
       ROUND(quantity * unit_price, 2) AS expected_amount
FROM invoice_lines
WHERE ABS(amount - ROUND(quantity * unit_price, 2)) > 0.005;
