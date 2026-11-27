-- id: DQ-16
-- name: mandatory_fields_null
-- category: data-quality
-- severity: major
-- technique: NULL / empty-string handling, boolean expressions
-- rule: customers.email and customers.country are business-mandatory: neither NULL nor blank. Expected result: 0 rows.
--
-- Why it matters: the schema allows NULL, so only this check protects invoice
-- e-mails and country-specific tax/regulatory handling from missing data.
SELECT customer_id AS entity_id,
       full_name,
       (email   IS NULL OR TRIM(email)   = '') AS email_missing,
       (country IS NULL OR TRIM(country) = '') AS country_missing
FROM customers
WHERE email   IS NULL OR TRIM(email)   = ''
   OR country IS NULL OR TRIM(country) = '';
