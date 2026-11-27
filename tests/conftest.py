import pytest

from nova_dq.checks import run_all
from nova_dq.generate_data import build_database


@pytest.fixture(scope="session")
def clean_results(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "clean.db"
    build_database(db, "clean")
    return {r.check.id: r for r in run_all(db)}


@pytest.fixture(scope="session")
def defect_dataset(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "defects.db"
    ledger = build_database(db, "defects")
    return {"db": db, "ledger": ledger, "results": {r.check.id: r for r in run_all(db)}}
