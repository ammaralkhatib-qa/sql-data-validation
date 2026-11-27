-- id: DQ-11
-- name: subscription_end_before_start
-- category: business-rule
-- severity: major
-- technique: date comparison
-- rule: A subscription's end_date, when present, is on or after its start_date. Expected result: 0 rows.
--
-- Why it matters: an impossible period breaks every date-range join
-- (usage, proration, invoicing) and is usually a swapped-field or data-entry error.
SELECT subscription_id AS entity_id,
       customer_id,
       start_date,
       end_date
FROM subscriptions
WHERE end_date IS NOT NULL
  AND end_date < start_date;
