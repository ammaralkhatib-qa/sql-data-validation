"""Load the SQL checks from sql/checks/ and run them against a database."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

CHECKS_DIR = Path(__file__).resolve().parent.parent / "sql" / "checks"
_HEADER = re.compile(r"^--\s*(id|name|category|severity|technique|rule):\s*(.+?)\s*$")


@dataclass(frozen=True)
class Check:
    id: str
    name: str
    category: str
    severity: str
    technique: str
    rule: str
    sql: str
    path: Path


@dataclass
class CheckResult:
    check: Check
    columns: list[str] = field(default_factory=list)
    rows: list[tuple] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.rows)

    @property
    def passed(self) -> bool:
        return not self.rows

    @property
    def entity_ids(self) -> set[str]:
        return {str(r[0]) for r in self.rows}

    def sample(self, n: int = 5) -> list[tuple]:
        return self.rows[:n]

    def describe_failure(self, n: int = 5) -> str:
        lines = [f"{self.check.id} {self.check.name} FAILED with {self.count} row(s)",
                 f"  rule: {self.check.rule}",
                 f"  columns: {', '.join(self.columns)}"]
        lines += [f"  {row}" for row in self.sample(n)]
        if self.count > n:
            lines.append(f"  ... and {self.count - n} more")
        return "\n".join(lines)


def parse_check(path: Path) -> Check:
    meta: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _HEADER.match(line)
        if m:
            meta[m.group(1)] = m.group(2)
    missing = {"id", "name", "category", "severity", "technique", "rule"} - meta.keys()
    if missing:
        raise ValueError(f"{path.name}: missing header field(s) {sorted(missing)}")
    return Check(sql=path.read_text(encoding="utf-8"), path=path, **meta)


def load_checks(directory: Path = CHECKS_DIR) -> list[Check]:
    return [parse_check(p) for p in sorted(directory.glob("*.sql"))]


def run_check(conn: sqlite3.Connection, check: Check) -> CheckResult:
    cur = conn.execute(check.sql)
    return CheckResult(check=check, columns=[d[0] for d in cur.description], rows=cur.fetchall())


def run_all(db_path: str | Path) -> list[CheckResult]:
    conn = sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)
    try:
        return [run_check(conn, c) for c in load_checks()]
    finally:
        conn.close()
