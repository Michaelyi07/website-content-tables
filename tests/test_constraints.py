"""AC3 + AC4: database-level constraints on the real PostgreSQL database.

AC3: alt_text 为空的媒体记录写入被拒绝 (NULL rejected, empty string rejected
     by CHECK, normal value passes; caption optional).
AC4: 某页面软删除后，可用相同 slug 重新创建页面; a second LIVE page with the
     same slug in the same site is rejected (partial unique index).
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from site_content.models import SiteMedia, SitePage

ORG = uuid.uuid4()
SITE = uuid.uuid4()


@pytest.fixture()
def session():
    import os

    assert "SITE_CONTENT_DATABASE_URL" in os.environ, (
        "SITE_CONTENT_DATABASE_URL must be exported (env-only configuration)"
    )
    engine = create_engine(os.environ["SITE_CONTENT_DATABASE_URL"])
    with Session(engine) as s:
        yield s
        s.rollback()


def _media(**overrides) -> SiteMedia:
    base = dict(
        org_id=ORG, site_id=SITE,
        file_key=f"media/{uuid.uuid4().hex}.png", mime="image/png",
        width=800, height=600, size_bytes=1024,
        alt_text="虚构演示：图片说明文字",
        caption=None, usage_count=0,
    )
    base.update(overrides)
    return SiteMedia(**base)


def _page(**overrides) -> SitePage:
    base = dict(
        org_id=ORG, site_id=SITE,
        slug=f"page-{uuid.uuid4().hex[:8]}", title="虚构演示页面",
        page_type="custom", status="draft", version=1,
    )
    base.update(overrides)
    return SitePage(**base)


# --- AC3: alt_text required ---------------------------------------------------

def test_media_alt_text_null_rejected(session):
    m = _media(alt_text=None)
    session.add(m)
    with pytest.raises(IntegrityError):
        session.flush()


def test_media_alt_text_empty_string_rejected(session):
    m = _media(alt_text="")
    session.add(m)
    with pytest.raises(IntegrityError):
        session.flush()


def test_media_alt_text_whitespace_only_rejected(session):
    m = _media(alt_text="   ")
    session.add(m)
    with pytest.raises(IntegrityError):
        session.flush()


def test_media_alt_text_valid_passes_and_caption_optional(session):
    m = _media()
    session.add(m)
    session.flush()  # no IntegrityError
    assert m.id is not None
    assert m.caption is None  # caption optional


# --- AC4: slug reuse after soft delete -----------------------------------------

def test_duplicate_live_slug_rejected(session):
    p1 = _page(slug="dup-slug-check")
    session.add(p1)
    session.flush()
    p2 = _page(slug="dup-slug-check", site_id=p1.site_id)
    session.add(p2)
    with pytest.raises(IntegrityError):
        session.flush()


def test_same_slug_different_site_passes(session):
    p1 = _page(slug="site-scoped-slug")
    session.add(p1)
    session.flush()
    p2 = _page(slug="site-scoped-slug", site_id=uuid.uuid4())  # another site
    session.add(p2)
    session.flush()  # uniqueness is scoped per site


def test_same_slug_reusable_after_soft_delete(session):
    from datetime import datetime, timezone

    p1 = _page(slug="reusable-after-delete")
    session.add(p1)
    session.flush()

    # soft-delete the first page
    p1.deleted_at = datetime.now(timezone.utc)
    session.flush()

    # same slug in the same site now succeeds
    p2 = _page(slug="reusable-after-delete", site_id=p1.site_id)
    session.add(p2)
    session.flush()
    assert p2.id != p1.id
    session.commit()  # make rows visible to the raw connection below

    engine = session.bind
    with engine.connect() as conn:
        live = conn.execute(
            text("SELECT count(*) FROM site_page WHERE slug = :s AND deleted_at IS NULL AND site_id = :site"),
            {"s": "reusable-after-delete", "site": p1.site_id},
        ).scalar()
        total = conn.execute(
            text("SELECT count(*) FROM site_page WHERE slug = :s AND site_id = :site"),
            {"s": "reusable-after-delete", "site": p1.site_id},
        ).scalar()
    assert live == 1  # partial unique index guarantees exactly one live row
    assert total == 2  # soft-deleted row is retained (deleted_at set)

    # cleanup: remove this test's own rows so repeated runs stay deterministic
    session.execute(text(
        "DELETE FROM site_page WHERE slug = :s AND site_id = :site"
    ), {"s": "reusable-after-delete", "site": p1.site_id})
    session.commit()


# --- version / revision consistency (seed data + schema guarantee) ------------

def test_seed_version_consistency_between_page_and_latest_revision(session):
    """site_page.version must equal the latest site_page_revision.version for
    the same page (the write path maintains this; the schema enforces the
    revision history via uq_site_page_revision_page_version)."""
    engine = session.bind
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT p.slug, p.version, "
            "  (SELECT max(r.version) FROM site_page_revision r WHERE r.page_id = p.id) AS latest_rev "
            "FROM site_page p"
        )).fetchall()
    for slug, page_version, latest_rev in rows:
        if latest_rev is None:
            # pages without revision rows are fixtures created by other tests
            # in this module; the invariant applies to real (seeded) pages
            continue
        assert page_version == latest_rev, (
            f"page {slug}: site_page.version={page_version} != latest revision {latest_rev}"
        )
        assert page_version >= 1
