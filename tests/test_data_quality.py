"""Runs every SQL check in two modes.

clean    - all checks must return 0 rows (no false positives).
defects  - the checks must return exactly the rows that were injected
           (tests the tests: a check that cannot catch its defect fails here).
"""
import sqlite3

import pytest

from nova_dq.checks import load_checks
from nova_dq.generate_data import build_database

CHECKS = load_checks()
IDS = [c.id for c in CHECKS]


# ---------- suite hygiene ----------

def test_check_ids_are_unique_and_match_file_names():
    assert len(set(IDS)) == len(IDS)
    for c in CHECKS:
        assert c.path.name.startswith(c.id.lower().replace("-", "_") + "_"), c.path.name


def test_every_check_documents_an_expected_zero_row_result():
    for c in CHECKS:
        assert "Expected result: 0 rows" in c.rule, f"{c.id} rule must state the expected result"
        assert c.category in {"integrity", "reconciliation", "business-rule", "data-quality"}


# ---------- clean mode ----------

@pytest.mark.parametrize("check_id", IDS)
def test_clean_dataset_passes(clean_results, check_id):
    result = clean_results[check_id]
    assert result.passed, "\n" + result.describe_failure()


def test_clean_dataset_has_realistic_volume(tmp_path):
    db = tmp_path / "volume.db"
    build_database(db, "clean")
    conn = sqlite3.connect(db)
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("customers", "subscriptions", "invoices", "invoice_lines", "payments", "usage_records")}
    conn.close()
    assert counts["customers"] == 250
    assert counts["invoices"] > 1000
    assert counts["usage_records"] > 5000
    assert counts["payments"] < counts["invoices"], "some invoices must stay open"


# ---------- defects mode ----------

@pytest.mark.parametrize("check_id", IDS)
def test_defects_detected_exactly(defect_dataset, check_id):
    result = defect_dataset["results"][check_id]
    expected = defect_dataset["ledger"].get(check_id, set())
    missed, unexpected = expected - result.entity_ids, result.entity_ids - expected
    assert not missed and not unexpected, (
        f"{check_id} {result.check.name}: missed injected defects {sorted(missed)}, "
        f"reported unexpected rows {sorted(unexpected)}\n{result.describe_failure() if result.rows else ''}")


def test_defects_dataset_fails_only_the_expected_checks(defect_dataset):
    failing = {cid for cid, r in defect_dataset["results"].items() if not r.passed}
    assert failing == set(defect_dataset["ledger"])
    assert len(failing) == 11


def test_injected_defect_counts(defect_dataset):
    assert {k: len(v) for k, v in sorted(defect_dataset["ledger"].items())} == {
        "DQ-01": 6, "DQ-02": 5, "DQ-03": 4, "DQ-05": 5, "DQ-07": 6, "DQ-09": 9,
        "DQ-11": 4, "DQ-12": 8, "DQ-13": 5, "DQ-16": 8, "DQ-18": 10,
    }


def test_generation_is_deterministic(tmp_path):
    first = build_database(tmp_path / "a.db", "defects", seed=7)
    second = build_database(tmp_path / "b.db", "defects", seed=7)
    assert first == second


def test_a_check_really_can_fail(tmp_path):
    """Sanity check of the harness itself: break one clean row by hand and expect DQ-07 to notice."""
    from nova_dq.checks import run_check

    db = tmp_path / "manual.db"
    build_database(db, "clean")
    conn = sqlite3.connect(db)
    conn.execute("UPDATE invoices SET total_amount = total_amount + 1 WHERE invoice_id = 1")
    result = run_check(conn, next(c for c in CHECKS if c.id == "DQ-07"))
    conn.close()
    assert result.entity_ids == {"1"}
