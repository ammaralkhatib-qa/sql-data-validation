-- id: DQ-19
-- name: invalid_status_values
-- category: data-quality
-- severity: minor
-- technique: UNION ALL, domain (allowed-values) check
-- rule: Status columns only contain their documented values: customers (active|suspended|closed), subscriptions (active|ended), invoices (open|paid). Expected result: 0 rows.
--
-- Why it matters: the schema has no CHECK constraints, so a typo such as 'Active'
-- or 'paid ' would silently fall out of every status filter in reports.
SELECT 'customers:' || customer_id AS entity_id, status
FROM customers
WHERE status NOT IN ('active', 'suspended', 'closed')
UNION ALL
SELECT 'subscriptions:' || subscription_id, status
FROM subscriptions
WHERE status NOT IN ('active', 'ended')
UNION ALL
SELECT 'invoices:' || invoice_id, status
FROM invoices
WHERE status NOT IN ('open', 'paid');
