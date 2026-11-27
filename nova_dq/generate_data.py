"""Seed-data generator for the Nova Telecom billing database.

``build_database(path, mode="clean")`` produces a consistent dataset.
``mode="defects"`` builds the same dataset and then injects known defects.
The return value is a ledger ``{check_id: {entity_id, ...}}`` listing exactly
which rows each validation check is expected to report. The test-suite uses it
to prove the checks catch what they should (and nothing else).
"""
from __future__ import annotations

import datetime as dt
import random
import sqlite3
from collections import defaultdict
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"
AS_OF = dt.date(2025, 12, 31)
LAST_BILLED_MONTH_END = dt.date(2025, 11, 30)
PAID_CUTOFF = dt.date(2025, 9, 30)
LOCAL_UTC_OFFSET = dt.timedelta(hours=3)  # Amman

PLANS = [
    (1, "Mobile Lite 5GB", 9.99),
    (2, "Mobile Standard 20GB", 19.99),
    (3, "Mobile Plus 50GB", 29.99),
    (4, "Family Share 100GB", 39.99),
    (5, "Mobile Premium Unlimited", 49.99),
]
ADD_ONS = [("Roaming pack", 4.50), ("Extra data 1GB", 2.00), ("International minutes", 3.25)]
FIRST = ["Lina", "Omar", "Sara", "Yousef", "Maya", "Khaled", "Noor", "Tariq", "Hala", "Zaid",
         "Dana", "Rami", "Salma", "Faris", "Layla", "Adam", "Reem", "Sami", "Nada", "Hamza"]
LAST = ["Haddad", "Nasser", "Khoury", "Saleh", "Mansour", "Farah", "Rashid", "Bishara",
        "Awad", "Qasem", "Tahan", "Jaber", "Sabbagh", "Daoud", "Hijazi"]
COUNTRIES = ["JO", "AE", "SA", "KW", "QA"]
METHODS = ["card", "bank_transfer", "wallet"]
USAGE_TYPES = [("data_mb", 50, 4000), ("voice_min", 1, 90), ("sms", 1, 25)]


def _iso(d: dt.date) -> str:
    return d.isoformat()


def _ts(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%d %H:%M:%S")


def _month_starts(first: dt.date, last: dt.date):
    cur = first.replace(day=1)
    while cur <= last:
        yield cur
        cur = (cur.replace(day=28) + dt.timedelta(days=4)).replace(day=1)


def _month_end(month_start: dt.date) -> dt.date:
    return (month_start.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


def _generate_clean(conn: sqlite3.Connection, rng: random.Random, n_customers: int) -> None:
    plan_price = {pid: price for pid, _, price in PLANS}
    plan_name = {pid: name for pid, name, _ in PLANS}
    conn.executemany("INSERT INTO plans VALUES (?,?,?,?,1)", [(p, n, pr, "USD") for p, n, pr in PLANS])

    customers, subs = [], []
    for cid in range(1, n_customers + 1):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        created = dt.date(2024, 6, 1) + dt.timedelta(days=rng.randint(0, 200))
        customers.append((cid, f"{first} {last}", f"{first}.{last}{cid}@example.com".lower(),
                          rng.choice(COUNTRIES), "active", _iso(created)))
    conn.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?)", customers)

    sid = 0
    for cid, *_ in customers:
        for plan_id in rng.sample(list(plan_price), rng.choice([1, 1, 2])):
            sid += 1
            start = dt.date(2025, 1, 1) + dt.timedelta(days=rng.randint(0, 260))
            end = None
            if rng.random() < 0.25:
                end = min(start + dt.timedelta(days=rng.randint(45, 150)), AS_OF - dt.timedelta(days=15))
            subs.append((sid, cid, plan_id, _iso(start), _iso(end) if end else None,
                         "ended" if end else "active", plan_price[plan_id]))
    conn.executemany("INSERT INTO subscriptions VALUES (?,?,?,?,?,?,?)", subs)

    invoices, lines, payments, usage = [], [], [], []
    inv_id = line_id = pay_id = use_id = 0
    for sub_id, cid, plan_id, start_s, end_s, _, price in subs:
        start = dt.date.fromisoformat(start_s)
        end = dt.date.fromisoformat(end_s) if end_s else None
        last_day = min(end or AS_OF, LAST_BILLED_MONTH_END)
        for month in _month_starts(start, last_day):
            m_end = _month_end(month)
            inv_id += 1
            issued = dt.datetime.combine(m_end + dt.timedelta(days=1), dt.time(6, 0))
            inv_lines = [(f"{plan_name[plan_id]} monthly fee", 1, price, price)]
            if rng.random() < 0.3:
                desc, unit = rng.choice(ADD_ONS)
                qty = rng.randint(1, 3)
                inv_lines.append((desc, qty, unit, round(qty * unit, 2)))
            total = round(sum(x[3] for x in inv_lines), 2)
            paid = m_end <= PAID_CUTOFF and rng.random() < 0.9
            invoices.append((inv_id, cid, sub_id, _iso(month), _iso(m_end), _ts(issued),
                             _iso(issued.date() + dt.timedelta(days=14)), total, "paid" if paid else "open"))
            for desc, qty, unit, amount in inv_lines:
                line_id += 1
                lines.append((line_id, inv_id, desc, qty, unit, amount))
            if paid:
                pay_id += 1
                paid_at = issued + dt.timedelta(days=rng.randint(1, 20), hours=rng.randint(0, 10),
                                                minutes=rng.randint(0, 59))
                payments.append((pay_id, inv_id, total, _ts(paid_at), rng.choice(METHODS), f"PAY-{pay_id:06d}"))

            lo, hi = max(start, month), min(end or m_end, m_end)
            for _ in range(rng.randint(4, 8) if lo <= hi else 0):
                day = lo + dt.timedelta(days=rng.randint(0, (hi - lo).days))
                local = dt.datetime.combine(day, dt.time(rng.randint(8, 22), rng.randint(0, 59)))
                utype, umin, umax = rng.choice(USAGE_TYPES)
                use_id += 1
                usage.append((use_id, sub_id, _ts(local - LOCAL_UTC_OFFSET), _iso(day), utype,
                              rng.randint(umin, umax)))

    conn.executemany("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?,?)", invoices)
    conn.executemany("INSERT INTO invoice_lines VALUES (?,?,?,?,?,?)", lines)
    conn.executemany("INSERT INTO payments VALUES (?,?,?,?,?,?)", payments)
    conn.executemany("INSERT INTO usage_records VALUES (?,?,?,?,?,?)", usage)


def _inject_defects(conn: sqlite3.Connection, rng: random.Random) -> dict[str, set[str]]:
    ledger: dict[str, set[str]] = defaultdict(set)

    def col(sql: str, *args) -> list:
        return [r[0] for r in conn.execute(sql, args).fetchall()]

    def pick(pool: list, n: int) -> list:
        chosen = rng.sample(sorted(pool), n)
        for item in chosen:
            pool.remove(item)
        return chosen

    # DQ-01 orphan invoice lines (invoice does not exist)
    next_line = col("SELECT MAX(line_id) FROM invoice_lines")[0]
    for k in range(6):
        next_line += 1
        conn.execute("INSERT INTO invoice_lines VALUES (?,?,?,?,?,?)",
                     (next_line, 900000 + k, "Mobile Lite 5GB monthly fee", 1, 9.99, 9.99))
        ledger["DQ-01"].add(str(next_line))

    # DQ-02 orphan payments
    next_pay = col("SELECT MAX(payment_id) FROM payments")[0]
    for k in range(5):
        next_pay += 1
        conn.execute("INSERT INTO payments VALUES (?,?,?,?,?,?)",
                     (next_pay, 990000 + k, 19.99, "2025-10-05 10:00:00", "card", f"PAY-{next_pay:06d}"))
        ledger["DQ-02"].add(str(next_pay))

    # DQ-03 subscriptions of customers that do not exist
    next_sub = col("SELECT MAX(subscription_id) FROM subscriptions")[0]
    for k in range(4):
        next_sub += 1
        conn.execute("INSERT INTO subscriptions VALUES (?,?,?,?,?,?,?)",
                     (next_sub, 800000 + k, 1, "2025-03-01", None, "active", 9.99))
        ledger["DQ-03"].add(str(next_sub))

    paid_invoices = col("SELECT invoice_id FROM invoices WHERE status='paid'")
    open_invoices = col("SELECT invoice_id FROM invoices WHERE status='open'")

    # DQ-05 duplicate payments (same payment booked twice); also over-pays the invoice (DQ-09)
    for inv in pick(paid_invoices, 5):
        next_pay += 1
        conn.execute("INSERT INTO payments SELECT ?, invoice_id, amount, paid_at, method, reference "
                     "FROM payments WHERE invoice_id=?", (next_pay, inv))
        ledger["DQ-05"].add(str(next_pay))
        ledger["DQ-09"].add(str(inv))

    # DQ-09 a single payment larger than the invoice
    for inv in pick(paid_invoices, 4):
        conn.execute("UPDATE payments SET amount = ROUND(amount + 25, 2) WHERE invoice_id=?", (inv,))
        ledger["DQ-09"].add(str(inv))

    # DQ-07 invoice total differs from the sum of its lines (open invoices, no payments yet)
    for inv in pick(open_invoices, 6):
        conn.execute("UPDATE invoices SET total_amount = ROUND(total_amount + 7.5, 2) WHERE invoice_id=?", (inv,))
        ledger["DQ-07"].add(str(inv))

    # DQ-11 subscription ends before it starts (usage is removed so only this rule fires)
    ended = col("SELECT subscription_id FROM subscriptions WHERE end_date IS NOT NULL AND customer_id < 800000")
    swapped = pick(ended, 4)
    for sub in swapped:
        conn.execute("UPDATE subscriptions SET start_date = end_date, end_date = start_date WHERE subscription_id=?",
                     (sub,))
        conn.execute("DELETE FROM usage_records WHERE subscription_id=?", (sub,))
        ledger["DQ-11"].add(str(sub))

    # DQ-13 agreed subscription price differs from the plan price
    healthy_subs = col("SELECT subscription_id FROM subscriptions WHERE customer_id < 800000")
    healthy_subs = [s for s in healthy_subs if str(s) not in ledger["DQ-11"]]
    for sub in pick(healthy_subs, 5):
        conn.execute("UPDATE subscriptions SET monthly_price = ROUND(monthly_price + 3, 2) WHERE subscription_id=?",
                     (sub,))
        ledger["DQ-13"].add(str(sub))

    # DQ-12 usage dated before the subscription started (timestamp kept consistent with the date)
    usage_pool = col("SELECT usage_id FROM usage_records")
    for use in pick(usage_pool, 8):
        start = col("SELECT s.start_date FROM subscriptions s JOIN usage_records u "
                    "ON u.subscription_id = s.subscription_id WHERE u.usage_id=?", use)[0]
        bad_day = dt.date.fromisoformat(start) - dt.timedelta(days=10)
        conn.execute("UPDATE usage_records SET usage_date=?, usage_ts=? WHERE usage_id=?",
                     (_iso(bad_day), _ts(dt.datetime.combine(bad_day, dt.time(12, 0)) - LOCAL_UTC_OFFSET), use))
        ledger["DQ-12"].add(str(use))

    # DQ-18 timezone boundary: event at 01:30 local was assigned the previous UTC calendar day
    interior = col("SELECT u.usage_id FROM usage_records u JOIN subscriptions s "
                   "ON s.subscription_id = u.subscription_id "
                   "WHERE u.usage_date >= DATE(s.start_date, '+2 days') "
                   "AND (s.end_date IS NULL OR u.usage_date <= DATE(s.end_date, '-2 days'))")
    interior = [u for u in interior if str(u) not in ledger["DQ-12"]]
    for use in pick(interior, 10):
        day = dt.date.fromisoformat(col("SELECT usage_date FROM usage_records WHERE usage_id=?", use)[0])
        prev = day - dt.timedelta(days=1)
        conn.execute("UPDATE usage_records SET usage_ts=?, usage_date=? WHERE usage_id=?",
                     (_ts(dt.datetime.combine(prev, dt.time(22, 30))), _iso(prev), use))
        ledger["DQ-18"].add(str(use))

    # DQ-16 mandatory business fields missing
    customers = col("SELECT customer_id FROM customers")
    for cid in pick(customers, 4):
        conn.execute("UPDATE customers SET email = NULL WHERE customer_id=?", (cid,))
        ledger["DQ-16"].add(str(cid))
    for cid in pick(customers, 4):
        conn.execute("UPDATE customers SET country = NULL WHERE customer_id=?", (cid,))
        ledger["DQ-16"].add(str(cid))

    return dict(ledger)


def build_database(path: str | Path, mode: str = "clean", seed: int = 42,
                   n_customers: int = 250) -> dict[str, set[str]]:
    """Create the SQLite database at ``path``; return the expected-defect ledger."""
    if mode not in ("clean", "defects"):
        raise ValueError("mode must be 'clean' or 'defects'")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    rng = random.Random(seed)
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        _generate_clean(conn, rng, n_customers)
        ledger = _inject_defects(conn, rng) if mode == "defects" else {}
        conn.commit()
    finally:
        conn.close()
    return ledger
