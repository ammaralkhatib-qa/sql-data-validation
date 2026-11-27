"""Build reports/data_quality_report.md and .html by running every check on both datasets."""
from __future__ import annotations

import argparse
import datetime as dt
import html
import sqlite3
import tempfile
from pathlib import Path

from .checks import CheckResult, run_all
from .generate_data import build_database

TABLES = ["customers", "plans", "subscriptions", "invoices", "invoice_lines", "payments", "usage_records"]
SAMPLE_ROWS = 3


def _table_counts(db: Path) -> dict[str, int]:
    conn = sqlite3.connect(db)
    try:
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
    finally:
        conn.close()


def collect(workdir: Path) -> dict:
    """Run both modes and return everything the renderers need."""
    clean_db, defects_db = workdir / "clean.db", workdir / "defects.db"
    build_database(clean_db, "clean")
    ledger = build_database(defects_db, "defects")
    clean, defects = run_all(clean_db), run_all(defects_db)
    rows = []
    for c, d in zip(clean, defects):
        expected = ledger.get(c.check.id, set())
        rows.append({
            "check": c.check, "clean": c, "defects": d, "expected": len(expected),
            "caught": d.entity_ids == expected,
        })
    return {"rows": rows, "clean_counts": _table_counts(clean_db), "defect_counts": _table_counts(defects_db)}


def _status(r: CheckResult) -> str:
    return "PASS" if r.passed else "FAIL"


def _cell(value) -> str:
    return str(value).replace("|", "\\|")


def render_markdown(data: dict) -> str:
    rows = data["rows"]
    n = len(rows)
    clean_pass = sum(r["clean"].passed for r in rows)
    failing = [r for r in rows if not r["defects"].passed]
    caught = sum(r["caught"] for r in rows)
    out = [
        "# Nova Telecom data quality report",
        "",
        f"Generated {dt.date.today().isoformat()} by `python -m nova_dq.report`. "
        "All numbers come from running the SQL files in `sql/checks/` against the two generated datasets.",
        "",
        "## Summary",
        "",
        f"- Checks in the suite: **{n}**",
        f"- Clean dataset: **{clean_pass}/{n}** checks pass (0 rows each)",
        f"- Defects dataset: **{len(failing)}** checks fail, **{n - len(failing)}** stay green as no-false-positive guards",
        f"- Checks whose returned rows equal the injected defects exactly: **{caught}/{n}**",
        "",
        "## Check results",
        "",
        "| ID | Check | Category | Severity | Clean | Defects (rows) | Injected | Exact match |",
        "|----|-------|----------|----------|-------|----------------|----------|-------------|",
    ]
    for r in rows:
        c = r["check"]
        out.append(f"| {c.id} | `{c.name}` | {c.category} | {c.severity} | {_status(r['clean'])} | "
                   f"{_status(r['defects'])} ({r['defects'].count}) | {r['expected']} | "
                   f"{'yes' if r['caught'] else 'NO'} |")
    out += ["", "## Dataset sizes", "", "| Table | Clean | Defects |", "|-------|------:|--------:|"]
    for t in TABLES:
        out.append(f"| {t} | {data['clean_counts'][t]} | {data['defect_counts'][t]} |")
    out += ["", "## Sample failing rows (defects dataset)", ""]
    for r in failing:
        res = r["defects"]
        out += [f"### {res.check.id} {res.check.name} ({res.count} rows)", "",
                f"Rule: {res.check.rule}", "",
                "| " + " | ".join(res.columns) + " |",
                "|" + "|".join("---" for _ in res.columns) + "|"]
        out += ["| " + " | ".join(_cell(v) for v in row) + " |" for row in res.sample(SAMPLE_ROWS)]
        out.append("")
    return "\n".join(out)


def render_html(data: dict) -> str:
    rows = data["rows"]
    e = html.escape
    body = []
    for r in rows:
        c, cl, de = r["check"], r["clean"], r["defects"]
        body.append(
            f"<tr><td>{e(c.id)}</td><td><code>{e(c.name)}</code></td><td>{e(c.category)}</td>"
            f"<td>{e(c.severity)}</td><td class=\"{_status(cl).lower()}\">{_status(cl)}</td>"
            f"<td class=\"{_status(de).lower()}\">{_status(de)} ({de.count})</td>"
            f"<td>{r['expected']}</td><td>{'yes' if r['caught'] else 'NO'}</td></tr>")
    details = []
    for r in rows:
        res = r["defects"]
        if res.passed:
            continue
        head = "".join(f"<th>{e(col)}</th>" for col in res.columns)
        sample = "".join("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in row) + "</tr>"
                         for row in res.sample(SAMPLE_ROWS))
        details.append(f"<h3>{e(res.check.id)} {e(res.check.name)} ({res.count} rows)</h3>"
                       f"<p>{e(res.check.rule)}</p><table><tr>{head}</tr>{sample}</table>")
    clean_pass = sum(r["clean"].passed for r in rows)
    failing = sum(not r["defects"].passed for r in rows)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Nova Telecom data quality report</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#1b1f24}}
table{{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9rem}}
th,td{{border:1px solid #d0d7de;padding:.35rem .6rem;text-align:left}}
th{{background:#f3f4f6}} .pass{{color:#116329;font-weight:600}} .fail{{color:#a40e26;font-weight:600}}
</style></head><body>
<h1>Nova Telecom data quality report</h1>
<p>Generated {dt.date.today().isoformat()}. Clean dataset: <b>{clean_pass}/{len(rows)}</b> checks pass.
Defects dataset: <b>{failing}</b> checks fail, as designed.</p>
<table><tr><th>ID</th><th>Check</th><th>Category</th><th>Severity</th><th>Clean</th><th>Defects (rows)</th>
<th>Injected</th><th>Exact match</th></tr>{''.join(body)}</table>
<h2>Sample failing rows (defects dataset)</h2>{''.join(details)}
</body></html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="reports", help="output directory")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        data = collect(Path(tmp))
    (out / "data_quality_report.md").write_text(render_markdown(data), encoding="utf-8")
    (out / "data_quality_report.html").write_text(render_html(data), encoding="utf-8")
    print(f"Wrote {out / 'data_quality_report.md'} and .html")


if __name__ == "__main__":
    main()
