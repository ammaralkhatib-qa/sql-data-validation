-- Nova Telecom (fictional) subscription-billing schema, SQLite dialect.
--
-- Design note: foreign keys are declared but NOT enforced (PRAGMA foreign_keys
-- stays OFF) and business-mandatory columns such as customers.email are
-- nullable. Real billing databases that were fed by imports, batch jobs and
-- migrations often look like this, which is exactly why the validation suite in
-- sql/checks/ exists: the database does not protect itself, so the checks do.
--
-- Conventions
--   * Money: REAL with 2 decimals, single currency per plan.
--   * usage_ts is a UTC timestamp, usage_date is the LOCAL calendar day
--     (Amman, UTC+3) the usage is billed on.
--   * invoices.issued_at is a UTC timestamp.

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS usage_records;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS invoice_lines;
DROP TABLE IF EXISTS invoices;
DROP TABLE IF EXISTS subscriptions;
DROP TABLE IF EXISTS plans;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    full_name   TEXT    NOT NULL,
    email       TEXT,                 -- business-mandatory, nullable in schema
    country     TEXT,                 -- business-mandatory, nullable in schema
    status      TEXT    NOT NULL,     -- active | suspended | closed
    created_at  TEXT    NOT NULL
);

CREATE TABLE plans (
    plan_id       INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    monthly_price REAL NOT NULL,
    currency      TEXT NOT NULL,
    active        INTEGER NOT NULL
);

CREATE TABLE subscriptions (
    subscription_id INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers (customer_id),
    plan_id         INTEGER NOT NULL REFERENCES plans (plan_id),
    start_date      TEXT    NOT NULL,   -- ISO date, inclusive
    end_date        TEXT,               -- ISO date, inclusive, NULL = still active
    status          TEXT    NOT NULL,   -- active | ended
    monthly_price   REAL    NOT NULL    -- price agreed at sign-up
);

CREATE TABLE invoices (
    invoice_id      INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers (customer_id),
    subscription_id INTEGER NOT NULL REFERENCES subscriptions (subscription_id),
    period_start    TEXT    NOT NULL,
    period_end      TEXT    NOT NULL,
    issued_at       TEXT    NOT NULL,   -- UTC
    due_date        TEXT    NOT NULL,
    total_amount    REAL    NOT NULL,
    status          TEXT    NOT NULL    -- open | paid
);

CREATE TABLE invoice_lines (
    line_id     INTEGER PRIMARY KEY,
    invoice_id  INTEGER NOT NULL REFERENCES invoices (invoice_id),
    description TEXT    NOT NULL,
    quantity    INTEGER NOT NULL,
    unit_price  REAL    NOT NULL,
    amount      REAL    NOT NULL
);

CREATE TABLE payments (
    payment_id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices (invoice_id),
    amount     REAL    NOT NULL,
    paid_at    TEXT    NOT NULL,        -- UTC
    method     TEXT    NOT NULL,        -- card | bank_transfer | wallet
    reference  TEXT    NOT NULL
);

CREATE TABLE usage_records (
    usage_id        INTEGER PRIMARY KEY,
    subscription_id INTEGER NOT NULL REFERENCES subscriptions (subscription_id),
    usage_ts        TEXT    NOT NULL,   -- UTC
    usage_date      TEXT    NOT NULL,   -- local (UTC+3) billing day
    usage_type      TEXT    NOT NULL,   -- data_mb | voice_min | sms
    units           INTEGER NOT NULL
);

CREATE INDEX ix_subscriptions_customer ON subscriptions (customer_id);
CREATE INDEX ix_invoices_subscription  ON invoices (subscription_id);
CREATE INDEX ix_lines_invoice          ON invoice_lines (invoice_id);
CREATE INDEX ix_payments_invoice       ON payments (invoice_id);
CREATE INDEX ix_usage_subscription     ON usage_records (subscription_id);
