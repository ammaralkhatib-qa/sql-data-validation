-- id: DQ-12
-- name: usage_outside_subscription
-- category: business-rule
-- severity: major
-- technique: JOIN with range predicate (BETWEEN), COALESCE for open-ended periods
-- rule: Usage must fall inside its subscription's period [start_date, end_date]; NULL end_date means open-ended. Expected result: 0 rows.
--
-- Why it matters: usage outside the contract is either billed to the wrong
-- subscription or is free service that was never charged.
SELECT u.usage_id AS entity_id,
       u.subscription_id,
       u.usage_date,
       s.start_date,
       s.end_date
FROM usage_records AS u
JOIN subscriptions AS s ON s.subscription_id = u.subscription_id
WHERE u.usage_date NOT BETWEEN s.start_date AND COALESCE(s.end_date, '9999-12-31');
