-- id: DQ-14
-- name: overlapping_subscriptions
-- category: business-rule
-- severity: major
-- technique: CTE, window function LAG() OVER (PARTITION BY ... ORDER BY ...)
-- rule: A customer cannot hold two subscriptions to the same plan whose periods overlap. Expected result: 0 rows.
--
-- Why it matters: overlapping periods double-bill the same service. Subscriptions
-- with an invalid period (see DQ-11) are excluded so each defect is reported once.
WITH valid AS (
    SELECT subscription_id, customer_id, plan_id, start_date, end_date
    FROM subscriptions
    WHERE end_date IS NULL OR end_date >= start_date
),
ordered AS (
    SELECT subscription_id,
           customer_id,
           plan_id,
           start_date,
           LAG(subscription_id) OVER w AS previous_subscription_id,
           LAG(end_date)        OVER w AS previous_end_date
    FROM valid
    WINDOW w AS (PARTITION BY customer_id, plan_id ORDER BY start_date, subscription_id)
)
SELECT subscription_id AS entity_id,
       customer_id,
       plan_id,
       start_date,
       previous_subscription_id,
       previous_end_date
FROM ordered
WHERE previous_subscription_id IS NOT NULL
  AND (previous_end_date IS NULL OR previous_end_date >= start_date);
