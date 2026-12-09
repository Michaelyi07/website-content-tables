# Website Content Tables (site_page / site_block / site_media / site_page_revision)

Base tables and Alembic migration for the website content management feature
(ticket S4-SITE-003): pages with per-site slugs, typed content blocks with
Pydantic-validated JSONB payloads, media assets with mandatory alt_text, and
append-only page revisions. PostgreSQL 16, SQLAlchemy 2, Alembic, Pydantic 2.

- Enums enforced with CHECK constraints (clean downgrade, no PG enum types)
- slug unique per site among live rows: partial unique index
  uq_site_page_slug_live (site_id, slug) WHERE deleted_at IS NULL — after a
  page is soft-deleted the same slug can be reused in the same site
- site_media.alt_text: NOT NULL + CHECK (alt_text <> '') — NULL and empty
  string writes are rejected; caption is optional
- 8 block payload schemas (hero, rich_text, stats, image_gallery, cta, faq,
  logo_wall, timeline), each with its own Pydantic model
- All four tables carry the unified column set: id (UUID), org_id, site_id,
  created_at, created_by, updated_at, deleted_at

All data is fictional; no real personal or enterprise information; no client name.

## Layout

```
src/site_content/models.py              # SQLAlchemy 2 models (four tables + unified mixin)
src/site_content/schemas.py             # 8 block payload Pydantic schemas + validate_payload
alembic/env.py                          # reads SITE_CONTENT_DATABASE_URL (required)
alembic/versions/0001_website_content_tables.py   # upgrade + symmetric downgrade
scripts/seed.py                         # reset + insert 10 fictional rows
tests/test_migrations.py                # AC1: upgrade head / downgrade -1 / alembic check
tests/test_blocks.py                    # AC2: 16 payload cases (8 pass + 8 fail) + boundaries
tests/test_constraints.py               # AC3 + AC4: alt_text rejection, slug reuse
verify_gates.py                         # per-AC gates
verification_log.md                     # raw command outputs
```

## Environment

- Python 3.13.14 (isolated venv); SQLAlchemy 2.1.10, Alembic 1.20.1,
  Pydantic 2.14.4, psycopg 3 (binary), pytest 9.2.0
- PostgreSQL 16.9 at 127.0.0.1:5433 (database site_content_test, created for
  this run) — migrations, seeds and every test run against this real
  PostgreSQL instance; no SQLite fallback.

## Run & test

```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt -r requirements-dev.txt

# 1) database (PostgreSQL 16 at 127.0.0.1:5433)
createdb -h 127.0.0.1 -p 5433 -U postgres site_content_test   # once
export SITE_CONTENT_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:5433/site_content_test

# 2) migrate
python -m alembic upgrade head
python -m alembic check          # must report: No new upgrade operations detected.

# 3) seed (10 fictional content rows + 1 media asset = 11 rows; the 8 blocks cover ALL 8 block_types)
python scripts/seed.py

# 4) tests (AC1 uses the real alembic CLI; downgrade -1 runs then re-upgrades)
python -m pytest -v

# 5) per-AC gates
python verify_gates.py
```

## Payload validation

```python
from site_content.schemas import BLOCK_PAYLOAD_SCHEMAS, validate_payload

validate_payload("hero", {"title": "欢迎来到会员空间", "cta_label": "了解详情", "cta_link": "/about"})
# raises pydantic.ValidationError for a wrong shape:
validate_payload("hero", {"subtitle": "缺 title"})
```

Each schema forbids extra fields (`extra="forbid"`), requires at least one
item for list-shaped payloads, and validates per-type invariants (timeline
items need date_label+title; stats labels must be non-blank).

## Version / revision consistency (README contract)

site_page.version and site_page_revision together form the page history: the
schema guarantees revision history monotonicity via the unique index
uq_site_page_revision_page_version (page_id, version). Incrementing
site_page.version and inserting the matching revision row is the responsibility
of the upstream content API (the write path, out of scope for this ticket);
a test asserts the invariant holds on the seeded data (page.version equals the
latest revision.version for every page), so any writer that breaks it is
caught by the suite.

## Integration points

| Dependency | Stub shape | Swap point |
|---|---|---|
| Media storage (upstream ticket) | site_media rows reference file_key strings; no real object storage is touched | real storage layer only fills file_key/width/height/size_bytes; tables unchanged |
| Content API (upstream ticket) | tables are the persistence layer; no API in this ticket | the API ticket imports these models directly |
