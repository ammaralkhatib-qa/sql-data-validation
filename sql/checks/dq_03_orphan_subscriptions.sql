-- id: DQ-03
-- name: orphan_subscriptions
-- category: integrity
-- severity: critical
-- technique: two LEFT JOINs, CASE
-- rule: Every subscription must reference an existing customer and an existing plan. Expected result: 0 rows.
--
-- Why it matters: a subscription without an owner or a plan cannot be invoiced
-- and usually points to a failed customer migration or a deleted master record.
SELECT s.subscription_id AS entity_id,
       s.customer_id,
       s.plan_id,
       CASE WHEN c.customer_id IS NULL THEN 'customer missing' ELSE 'plan missing' END AS problem
FROM subscriptions AS s
LEFT JOIN customers AS c ON c.customer_id = s.customer_id
LEFT JOIN plans     AS p ON p.plan_id     = s.plan_id
WHERE c.customer_id IS NULL
   OR p.plan_id IS NULL;
