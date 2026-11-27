-- id: DQ-13
-- name: plan_price_mismatch
-- category: business-rule
-- severity: major
-- technique: JOIN to reference data, tolerance compare
-- rule: A subscription's agreed monthly_price equals the price of its plan (no price history or promotions exist in this model). Expected result: 0 rows.
--
-- Why it matters: the invoice plan-charge line is built from the subscription price;
-- a mismatch silently over- or under-charges every future invoice.
SELECT s.subscription_id AS entity_id,
       s.plan_id,
       s.monthly_price AS subscription_price,
       p.monthly_price AS plan_price,
       ROUND(s.monthly_price - p.monthly_price, 2) AS difference
FROM subscriptions AS s
JOIN plans AS p ON p.plan_id = s.plan_id
WHERE ABS(s.monthly_price - p.monthly_price) > 0.005;
