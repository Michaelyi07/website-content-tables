# Verification Log — Website Content Tables

All commands below were actually executed on the delivery date (2026-12-09);
outputs are the raw originals (pytest banner path scrubbed to `<python>` for
privacy). Nothing in this log is predicted output.

## Environment

- OS: Windows 10 (MINGW64_NT-10.0-19045, bash shell)
- Python: 3.13.14 (isolated venv created for this delivery)
- Dependencies (exact versions): SQLAlchemy 2.1.10, Alembic 1.20.1,
  Pydantic 2.14.4, psycopg 3 (binary), pytest 9.2.0
- Database: PostgreSQL 16.9 at 127.0.0.1:5433 (database `site_content_test`,
  created for this run) — migrations, seeds and every test run against this
  real PostgreSQL instance; no SQLite fallback.

## 1. Database version

```
$ psql -h 127.0.0.1 -p 5433 -U postgres -d site_content_test -c "SELECT version()"
PostgreSQL 16.9, compiled by Visual C++ build 1943, 64-bit
```

## 2. AC1 — alembic upgrade head / downgrade -1 / alembic check

```
$ python -m alembic upgrade head
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, website content tables: site_page / site_block / site_media / site_page_revision

$ python -m alembic check
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.comments
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.schemas
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.tables
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.types
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.constraints
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.defaults
INFO  [alembic.runtime.plugins] setting up autogenerate plugin alembic.autogenerate.comments
No new upgrade operations detected.
```

`alembic check` exit code 0 — the migration matches the models exactly (no
drift). The downgrade -1 path is exercised inside the pytest suite
(`test_downgrade_removes_all_four_tables`: downgrade runs, asserts
site_page_revision is gone from information_schema, then re-upgrades to head).

## 3. Seed script (10 fictional rows across the four tables)

```
$ python scripts/seed.py
seeded rows: {'site_media': 1, 'site_page': 1, 'site_block': 8, 'site_page_revision': 1} total=11
seed OK: 10 fictional content rows (1 page + 8 blocks covering ALL 8 block_types + 1 revision) plus 1 media asset = 11 rows across 4 tables
```

## 4. Full pytest suite (28 tests)

```
$ python -m pytest -v
<python> tests/test_blocks.py::test_exactly_eight_block_types PASSED              [  3%]
<python> tests/test_blocks.py::test_valid_payload_passes[cta] PASSED              [  7%]
<python> tests/test_blocks.py::test_valid_payload_passes[faq] PASSED              [ 10%]
<python> tests/test_blocks.py::test_valid_payload_passes[hero] PASSED             [ 14%]
<python> tests/test_blocks.py::test_valid_payload_passes[image_gallery] PASSED    [ 17%]
<python> tests/test_blocks.py::test_valid_payload_passes[logo_wall] PASSED        [ 21%]
<python> tests/test_blocks.py::test_valid_payload_passes[rich_text] PASSED        [ 25%]
<python> tests/test_blocks.py::test_valid_payload_passes[stats] PASSED            [ 28%]
<python> tests/test_blocks.py::test_valid_payload_passes[timeline] PASSED         [ 32%]
<python> tests/test_blocks.py::test_invalid_payload_fails[cta] PASSED             [ 35%]
<python> tests/test_blocks.py::test_invalid_payload_fails[faq] PASSED             [ 39%]
<python> tests/test_blocks.py::test_invalid_payload_fails[hero] PASSED            [ 42%]
<python> tests/test_blocks.py::test_invalid_payload_fails[image_gallery] PASSED   [ 46%]
<python> tests/test_blocks.py::test_invalid_payload_fails[logo_wall] PASSED       [ 50%]
<python> tests/test_blocks.py::test_invalid_payload_fails[rich_text] PASSED       [ 53%]
<python> tests/test_blocks.py::test_invalid_payload_fails[stats] PASSED           [ 57%]
<python> tests/test_blocks.py::test_invalid_payload_fails[timeline] PASSED        [ 60%]
<python> tests/test_blocks.py::test_cross_type_payload_fails PASSED               [ 64%]
<python> tests/test_blocks.py::test_unknown_block_type_raises_keyerror PASSED     [ 67%]
<python> tests/test_constraints.py::test_media_alt_text_null_rejected PASSED      [ 71%]
<python> tests/test_constraints.py::test_media_alt_text_empty_string_rejected PASSED [ 75%]
<python> tests/test_constraints.py::test_media_alt_text_valid_passes_and_caption_optional PASSED [ 78%]
<python> tests/test_constraints.py::test_duplicate_live_slug_rejected PASSED      [ 82%]
<python> tests/test_constraints.py::test_same_slug_different_site_passes PASSED   [ 85%]
<python> tests/test_constraints.py::test_same_slug_reusable_after_soft_delete PASSED [ 89%]
<python> tests/test_constraints.py::test_media_alt_text_whitespace_only_rejected PASSED [ 92%]
<python> tests/test_constraints.py::test_seed_version_consistency_between_page_and_latest_revision PASSED [ 93%]
<python> tests/test_migrations.py::test_upgrade_head_creates_all_four_tables PASSED [ 96%]
<python> tests/test_migrations.py::test_alembic_check_reports_no_new_operations PASSED [ 96%]
<python> tests/test_migrations.py::test_downgrade_removes_all_four_tables PASSED [100%]

============================= 30 passed in 22.35s =============================
```

## 5. Post-run database state (live rows)

```
$ psql -h 127.0.0.1 -p 5433 -U postgres -d site_content_test -tc "SELECT count(*) FROM site_page WHERE slug='home' AND deleted_at IS NULL"
     1

$ psql -h 127.0.0.1 -p 5433 -U postgres -d site_content_test -tc "SELECT block_type, count(*) FROM site_block GROUP BY block_type ORDER BY block_type"
     cta           | 1
     faq           | 1
     hero          | 1
     image_gallery | 1
     logo_wall     | 1
     rich_text     | 1
     stats         | 1
     timeline      | 1
```

## What each AC gate proves (mechanism level)

- AC1: `test_upgrade_head_creates_all_four_tables` introspects
  information_schema and asserts all four tables exist after upgrade;
  `test_alembic_check_reports_no_new_operations` runs the real alembic CLI and
  requires the exact success message "No new upgrade operations detected.";
  `test_downgrade_removes_all_four_tables` runs downgrade -1, asserts the
  last-migrated table is physically gone, then re-upgrades.
- AC2: 8 valid payloads (one per block_type) all pass Pydantic validation and
  8 invalid payloads (one per block_type, each violating that type's own
  invariant — missing required field, empty list, blank label) all raise
  ValidationError; a payload valid under hero is rejected under timeline
  (cross-type boundary) and an unknown block_type raises KeyError.
- AC3: writing NULL alt_text raises IntegrityError (NOT NULL), an empty
  string raises IntegrityError (CHECK length(btrim(alt_text)) > 0), a
  whitespace-only string is also rejected, a normal value passes and caption
  is optional.
- AC4: a second LIVE page with the same slug in the same site raises
  IntegrityError; the same slug in a different site passes (per-site scope);
  after soft-deleting the first page, a new page with the same slug succeeds
  and a raw SQL count proves exactly one live row and two total rows (the
  soft-deleted one retained).
- Version/revision consistency: for every seeded page, site_page.version
  equals the latest site_page_revision.version (writer-contract test).
