# SQL Data Validation Suite

[![data-quality](https://github.com/ammaralkhatib-qa/sql-data-validation/actions/workflows/data-quality.yml/badge.svg)](https://github.com/ammaralkhatib-qa/sql-data-validation/actions/workflows/data-quality.yml)

A suite of 19 SQL checks that validates a subscription-billing database for **integrity**, **reconciliation**, **business rules** and **data quality**. It is built around a fictional company, *Nova Telecom* (customers, plans, subscriptions, invoices, payments, usage), with a seed-data generator that can inject known defects. The test-suite proves each check catches exactly the defects it should, and nothing else.

## What this shows

- **SQL for QA.** Joins, anti-joins, CTEs, window functions (`ROW_NUMBER`, `COUNT OVER`, `LAG`), aggregates and date/timezone arithmetic, used to find bad data instead of to report on it.
- **Reconciliation thinking.** Invoice total vs. its lines, invoice vs. payments, status vs. money received. Money must tie out between header, detail and cash.
- **Testing the tests.** A *clean* dataset must produce zero rows in every check. A *defects* dataset has a ledger of injected defects, and each check must return exactly those rows (no misses, no false positives). Eight checks deliberately stay green in defects mode as guards.
- **Defect-oriented checks.** Each check file states the business rule, why it matters, and the expected result (0 rows), so a failure reads like a bug report.

## ER diagram

```mermaid
erDiagram
    customers ||--o{ subscriptions : has
    plans ||--o{ subscriptions : "priced by"
    subscriptions ||--o{ invoices : "billed as"
    customers ||--o{ invoices : receives
    invoices ||--|{ invoice_lines : contains
    invoices ||--o{ payments : "settled by"
    subscriptions ||--o{ usage_records : generates

    customers { int customer_id PK
        text email "mandatory, nullable in schema"
        text country "mandatory, nullable in schema" }
    plans { int plan_id PK
        real monthly_price }
    subscriptions { int subscription_id PK
        int customer_id FK
        int plan_id FK
        text start_date
        text end_date
        real monthly_price }
    invoices { int invoice_id PK
        int subscription_id FK
        text issued_at "UTC"
        real total_amount
        text status }
    invoice_lines { int line_id PK
        int invoice_id FK
        int quantity
        real unit_price
        real amount }
    payments { int payment_id PK
        int invoice_id FK
        real amount
        text paid_at "UTC" }
    usage_records { int usage_id PK
        int subscription_id FK
        text usage_ts "UTC"
        text usage_date "local UTC+3" }
```

Foreign keys are declared but not enforced and mandatory fields are nullable. That is intentional: it models databases fed by imports and batch jobs, where the checks are the safety net.

## Check catalogue

Every check lives in `sql/checks/` as one file. The first column of each result is `entity_id`, the key of the offending row. Each check's expected result is **0 rows**.

| ID | Check | Category | Business rule | SQL technique |
|----|-------|----------|---------------|---------------|
| DQ-01 | orphan_invoice_lines | integrity | Every invoice line belongs to an existing invoice | LEFT JOIN anti-join |
| DQ-02 | orphan_payments | integrity | Every payment references an existing invoice | LEFT JOIN anti-join |
| DQ-03 | orphan_subscriptions | integrity | Every subscription has an existing customer and plan | two LEFT JOINs, CASE |
| DQ-04 | duplicate_customer_email | integrity | One normalised e-mail per customer | CTE, `COUNT() OVER` |
| DQ-05 | duplicate_payments | integrity | Same payment not booked twice | CTE, `ROW_NUMBER() OVER` |
| DQ-06 | duplicate_invoice_period | integrity | One invoice per subscription per period | CTE, `ROW_NUMBER() OVER` |
| DQ-07 | invoice_total_vs_lines | reconciliation | Invoice total equals sum of its lines | CTE, GROUP BY, tolerance |
| DQ-08 | line_amount_vs_qty_price | reconciliation | Line amount equals quantity x unit price | row arithmetic, rounding |
| DQ-09 | overpaid_invoices | reconciliation | Payments per invoice do not exceed its total | CTE, SUM, JOIN |
| DQ-10 | paid_status_vs_payments | reconciliation | Invoice status agrees with money received | CTE, SUM, COALESCE |
| DQ-11 | subscription_end_before_start | business-rule | End date is not before start date | date comparison |
| DQ-12 | usage_outside_subscription | business-rule | Usage falls inside the subscription period | JOIN, BETWEEN, COALESCE |
| DQ-13 | plan_price_mismatch | business-rule | Subscription price equals plan price | JOIN to reference data |
| DQ-14 | overlapping_subscriptions | business-rule | No overlapping subscriptions to the same plan | CTE, `LAG() OVER` |
| DQ-15 | payment_before_invoice_issued | business-rule | A payment is not earlier than its invoice | JOIN, timestamp compare |
| DQ-16 | mandatory_fields_null | data-quality | Customer e-mail and country are filled | NULL / blank handling |
| DQ-17 | non_positive_amounts | data-quality | No zero/negative payments, negative totals or prices | UNION ALL |
| DQ-18 | usage_date_timezone_boundary | data-quality | Local usage date matches the UTC timestamp (+3 h) | date modifiers |
| DQ-19 | invalid_status_values | data-quality | Status columns hold documented values only | UNION ALL, domain check |

### Injected defects (defects mode)

| Defect | Rows | Caught by |
|--------|-----:|-----------|
| Orphan invoice lines / payments / subscriptions | 6 / 5 / 4 | DQ-01 / DQ-02 / DQ-03 |
| Duplicate payments (copied bookings) | 5 | DQ-05 (also raises DQ-09, as designed) |
| Invoice total differs from sum of lines | 6 | DQ-07 |
| Single payment larger than the invoice | 4 | DQ-09 (9 invoices with the duplicates) |
| Subscription end before start | 4 | DQ-11 |
| Usage before subscription start | 8 | DQ-12 |
| Subscription price differs from plan price | 5 | DQ-13 |
| NULL e-mail (4) or country (4) | 8 | DQ-16 |
| Usage at 01:30 local assigned the previous UTC day | 10 | DQ-18 |

## How to run

Requires Python 3.12 (standard library `sqlite3` with window-function support; only `pytest` is installed).

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt   # Linux/macOS: .venv/bin/python

.\.venv\Scripts\python -m pytest -v                         # both modes, exact defect matching
.\.venv\Scripts\python -m nova_dq --mode clean              # exit 0, 19/19 pass
.\.venv\Scripts\python -m nova_dq --mode defects            # exit 1, failing checks with sample rows
.\.venv\Scripts\python -m nova_dq.report                    # writes reports/data_quality_report.md + .html
```

The databases are written to `build/` (git-ignored) and are rebuilt deterministically from a seed (`--seed`, default 42). To run one check by hand, open `build/defects.db` in any SQLite client and execute a file from `sql/checks/`.

## Real results

From a local run on the default seed (also saved in [`reports/data_quality_report.md`](reports/data_quality_report.md) and `.html`):

- Dataset: 250 customers, 341 subscriptions, 2,176 invoices, 2,857 invoice lines, 1,436 payments, 13,065 usage records.
- **pytest: 45 passed** (19 clean-mode checks, 19 defects-mode checks, plus hygiene, volume, determinism and a hand-broken-row test). Run twice, identical outcome.
- **Clean mode:** 19/19 checks pass.
- **Defects mode:** 11 checks fail with exactly the injected rows (11/11 exact match); the other 8 stay green, so there are no false positives.

## Project structure

```
sql/schema.sql            SQLite schema
sql/checks/dq_*.sql       one commented query per check (id, rule, technique in the header)
nova_dq/generate_data.py  seeded data generator + defect injector (returns the expected-defect ledger)
nova_dq/checks.py         loads the SQL files and runs them
nova_dq/__main__.py       CLI runner (clean | defects)
nova_dq/report.py         Markdown + HTML report
tests/                    pytest suite
reports/                  generated report
.github/workflows/        CI: both modes, tests, report artifact
```

## Notes and limits

- All data is synthetic and generated by this repository; "Nova Telecom" is invented.
- SQLite stands in for a production RDBMS. The SQL is standard apart from SQLite's date functions (`DATE(x, '+3 hours')`), which map to `AT TIME ZONE` / `DATEADD` elsewhere.
- Money uses `REAL` with a 0.005 tolerance to keep the demo simple; a production schema would use integer minor units or `DECIMAL`.

## License

MIT, see [LICENSE](LICENSE).
