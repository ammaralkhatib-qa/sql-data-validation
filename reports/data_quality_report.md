# Nova Telecom data quality report

Generated 2026-11-27 by `python -m nova_dq.report`. All numbers come from running the SQL files in `sql/checks/` against the two generated datasets.

## Summary

- Checks in the suite: **19**
- Clean dataset: **19/19** checks pass (0 rows each)
- Defects dataset: **11** checks fail, **8** stay green as no-false-positive guards
- Checks whose returned rows equal the injected defects exactly: **19/19**

## Check results

| ID | Check | Category | Severity | Clean | Defects (rows) | Injected | Exact match |
|----|-------|----------|----------|-------|----------------|----------|-------------|
| DQ-01 | `orphan_invoice_lines` | integrity | critical | PASS | FAIL (6) | 6 | yes |
| DQ-02 | `orphan_payments` | integrity | critical | PASS | FAIL (5) | 5 | yes |
| DQ-03 | `orphan_subscriptions` | integrity | critical | PASS | FAIL (4) | 4 | yes |
| DQ-04 | `duplicate_customer_email` | integrity | major | PASS | PASS (0) | 0 | yes |
| DQ-05 | `duplicate_payments` | integrity | critical | PASS | FAIL (5) | 5 | yes |
| DQ-06 | `duplicate_invoice_period` | integrity | critical | PASS | PASS (0) | 0 | yes |
| DQ-07 | `invoice_total_vs_lines` | reconciliation | critical | PASS | FAIL (6) | 6 | yes |
| DQ-08 | `line_amount_vs_qty_price` | reconciliation | major | PASS | PASS (0) | 0 | yes |
| DQ-09 | `overpaid_invoices` | reconciliation | critical | PASS | FAIL (9) | 9 | yes |
| DQ-10 | `paid_status_vs_payments` | reconciliation | critical | PASS | PASS (0) | 0 | yes |
| DQ-11 | `subscription_end_before_start` | business-rule | major | PASS | FAIL (4) | 4 | yes |
| DQ-12 | `usage_outside_subscription` | business-rule | major | PASS | FAIL (8) | 8 | yes |
| DQ-13 | `plan_price_mismatch` | business-rule | major | PASS | FAIL (5) | 5 | yes |
| DQ-14 | `overlapping_subscriptions` | business-rule | major | PASS | PASS (0) | 0 | yes |
| DQ-15 | `payment_before_invoice_issued` | business-rule | major | PASS | PASS (0) | 0 | yes |
| DQ-16 | `mandatory_fields_null` | data-quality | major | PASS | FAIL (8) | 8 | yes |
| DQ-17 | `non_positive_amounts` | data-quality | major | PASS | PASS (0) | 0 | yes |
| DQ-18 | `usage_date_timezone_boundary` | data-quality | major | PASS | FAIL (10) | 10 | yes |
| DQ-19 | `invalid_status_values` | data-quality | minor | PASS | PASS (0) | 0 | yes |

## Dataset sizes

| Table | Clean | Defects |
|-------|------:|--------:|
| customers | 250 | 250 |
| plans | 5 | 5 |
| subscriptions | 341 | 345 |
| invoices | 2176 | 2176 |
| invoice_lines | 2857 | 2863 |
| payments | 1436 | 1446 |
| usage_records | 13065 | 12976 |

## Sample failing rows (defects dataset)

### DQ-01 orphan_invoice_lines (6 rows)

Rule: Every invoice line must belong to an existing invoice. Expected result: 0 rows.

| entity_id | missing_invoice_id | description | amount |
|---|---|---|---|
| 2858 | 900000 | Mobile Lite 5GB monthly fee | 9.99 |
| 2859 | 900001 | Mobile Lite 5GB monthly fee | 9.99 |
| 2860 | 900002 | Mobile Lite 5GB monthly fee | 9.99 |

### DQ-02 orphan_payments (5 rows)

Rule: Every payment must reference an existing invoice. Expected result: 0 rows.

| entity_id | missing_invoice_id | amount | paid_at |
|---|---|---|---|
| 1437 | 990000 | 19.99 | 2025-10-05 10:00:00 |
| 1438 | 990001 | 19.99 | 2025-10-05 10:00:00 |
| 1439 | 990002 | 19.99 | 2025-10-05 10:00:00 |

### DQ-03 orphan_subscriptions (4 rows)

Rule: Every subscription must reference an existing customer and an existing plan. Expected result: 0 rows.

| entity_id | customer_id | plan_id | problem |
|---|---|---|---|
| 342 | 800000 | 1 | customer missing |
| 343 | 800001 | 1 | customer missing |
| 344 | 800002 | 1 | customer missing |

### DQ-05 duplicate_payments (5 rows)

Rule: The same payment (invoice, amount, method, calendar day) must not be booked twice. Expected result: 0 rows.

| entity_id | invoice_id | amount | method | paid_at | occurrence |
|---|---|---|---|---|---|
| 1442 | 67 | 43.99 | card | 2025-08-08 16:40:00 | 2 |
| 1445 | 390 | 33.49 | card | 2025-06-08 06:27:00 | 2 |
| 1446 | 834 | 9.99 | card | 2025-08-10 11:55:00 | 2 |

### DQ-07 invoice_total_vs_lines (6 rows)

Rule: invoices.total_amount equals the sum of its invoice_lines.amount (tolerance 0.005); an invoice with no lines counts as 0. Expected result: 0 rows.

| entity_id | total_amount | lines_total | difference |
|---|---|---|---|
| 54 | 57.49 | 49.99 | 7.5 |
| 162 | 57.49 | 49.99 | 7.5 |
| 1250 | 57.49 | 49.99 | 7.5 |

### DQ-09 overpaid_invoices (9 rows)

Rule: The sum of payments per invoice must not exceed the invoice total (tolerance 0.005). Expected result: 0 rows.

| entity_id | total_amount | paid_total | payment_count | excess |
|---|---|---|---|---|
| 67 | 43.99 | 87.98 | 2 | 43.99 |
| 363 | 58.99 | 83.99 | 1 | 25.0 |
| 390 | 33.49 | 66.98 | 2 | 33.49 |

### DQ-11 subscription_end_before_start (4 rows)

Rule: A subscription's end_date, when present, is on or after its start_date. Expected result: 0 rows.

| entity_id | customer_id | start_date | end_date |
|---|---|---|---|
| 91 | 64 | 2025-11-01 | 2025-08-21 |
| 137 | 97 | 2025-12-16 | 2025-08-09 |
| 158 | 113 | 2025-08-03 | 2025-06-11 |

### DQ-12 usage_outside_subscription (8 rows)

Rule: Usage must fall inside its subscription's period [start_date, end_date]; NULL end_date means open-ended. Expected result: 0 rows.

| entity_id | subscription_id | usage_date | start_date | end_date |
|---|---|---|---|---|
| 1138 | 32 | 2025-05-15 | 2025-05-25 | None |
| 1690 | 49 | 2025-02-11 | 2025-02-21 | None |
| 1806 | 51 | 2025-01-19 | 2025-01-29 | None |

### DQ-13 plan_price_mismatch (5 rows)

Rule: A subscription's agreed monthly_price equals the price of its plan (no price history or promotions exist in this model). Expected result: 0 rows.

| entity_id | plan_id | subscription_price | plan_price | difference |
|---|---|---|---|---|
| 156 | 1 | 12.99 | 9.99 | 3.0 |
| 170 | 2 | 22.99 | 19.99 | 3.0 |
| 179 | 5 | 52.99 | 49.99 | 3.0 |

### DQ-16 mandatory_fields_null (8 rows)

Rule: customers.email and customers.country are business-mandatory: neither NULL nor blank. Expected result: 0 rows.

| entity_id | full_name | email_missing | country_missing |
|---|---|---|---|
| 41 | Layla Haddad | 1 | 0 |
| 76 | Khaled Rashid | 1 | 0 |
| 84 | Omar Qasem | 0 | 1 |

### DQ-18 usage_date_timezone_boundary (10 rows)

Rule: usage_date (local billing day, UTC+3) must equal the local date derived from usage_ts (UTC). Expected result: 0 rows.

| entity_id | subscription_id | usage_ts | stored_local_date | expected_local_date |
|---|---|---|---|---|
| 725 | 19 | 2025-11-16 22:30:00 | 2025-11-16 | 2025-11-17 |
| 2041 | 58 | 2025-08-21 22:30:00 | 2025-08-21 | 2025-08-22 |
| 2267 | 64 | 2025-11-11 22:30:00 | 2025-11-11 | 2025-11-12 |
