"""AC1: alembic upgrade head, downgrade -1 and alembic check all behave.

Runs the real alembic CLI against the real PostgreSQL database named by
SITE_CONTENT_DATABASE_URL (session fixture upgrades to head first).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable

EXPECTED_TABLES = {"site_page", "site_block", "site_media", "site_page_revision"}


def _alembic(*args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    return subprocess.run(
        [PY, "-m", "alembic", *args],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120, env=env,
    )


@pytest.fixture(scope="module")
def upgraded() -> None:
    assert "SITE_CONTENT_DATABASE_URL" in os.environ, (
        "SITE_CONTENT_DATABASE_URL must be exported (env-only configuration)"
    )
    r = _alembic("upgrade", "head")
    assert r.returncode == 0, r.stdout + r.stderr
    yield


def test_upgrade_head_creates_all_four_tables(upgraded):
    engine = create_engine(os.environ["SITE_CONTENT_DATABASE_URL"])
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
        ).fetchall()
    names = {r[0] for r in rows}
    missing = EXPECTED_TABLES - names
    assert not missing, f"missing tables after upgrade: {missing}"


def test_alembic_check_reports_no_new_operations(upgraded):
    r = _alembic("check")
    assert r.returncode == 0, f"alembic check failed:\n{r.stdout}\n{r.stderr}"
    # "No new upgrade operations detected" is the success message; anything
    # else would mean the models drifted from the migration.
    assert "No new upgrade operations detected" in r.stdout or r.stdout.strip() == "", r.stdout


def test_alembic_check_reports_no_new_operations(upgraded):
    r = _alembic("check")
    assert r.returncode == 0, f"alembic check failed:\n{r.stdout}\n{r.stderr}"
    # exact success message required: any drift or no-op ambiguity is a failure
    assert "No new upgrade operations detected." in r.stdout, r.stdout


def test_downgrade_removes_all_four_tables():
    # downgrade -1 must remove the tables created by the last migration;
    # assert ALL four tables are gone, not just the last one
    r = _alembic("downgrade", "-1")
    assert r.returncode == 0, r.stdout + r.stderr

    engine = create_engine(os.environ["SITE_CONTENT_DATABASE_URL"])
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
        ).fetchall()
    names = {r[0] for r in rows}
    removed = EXPECTED_TABLES - names
    assert removed == EXPECTED_TABLES, f"tables not removed by downgrade: {EXPECTED_TABLES - removed}"

    # and the migration chain must be back at head for the other tests
    r2 = _alembic("upgrade", "head")
    assert r2.returncode == 0, r2.stdout + r2.stderr
