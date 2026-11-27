-- id: DQ-04
-- name: duplicate_customer_email
-- category: integrity
-- severity: major
-- technique: CTE, window function COUNT() OVER
-- rule: A normalised (trimmed, lower-case) e-mail address belongs to at most one customer. Expected result: 0 rows.
--
-- Why it matters: duplicate customer records split one person's history and
-- lead to double notifications and wrong credit decisions.
WITH normalised AS (
    SELECT customer_id, LOWER(TRIM(email)) AS email_norm
    FROM customers
    WHERE email IS NOT NULL
),
counted AS (
    SELECT customer_id,
           email_norm,
           COUNT(*) OVER (PARTITION BY email_norm) AS copies
    FROM normalised
)
SELECT customer_id AS entity_id, email_norm, copies
FROM counted
WHERE copies > 1;
