"""Website content management base tables (ticket S4-SITE-003).

Four tables: site_page, site_block, site_media, site_page_revision.
All business tables carry the unified column set:
id (UUID), org_id, site_id, created_at, created_by, updated_at, deleted_at.

Enums are enforced with CHECK constraints (clean downgrade, no PG enum types).
site_page.slug is unique per site among live rows via a partial unique index
(WHERE deleted_at IS NULL). site_media.alt_text is NOT NULL and rejects empty
strings via a CHECK constraint.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


def _now() -> datetime:
    return datetime.now(timezone.utc)


PAGE_TYPES = ("home", "about", "spaces", "events", "industries", "visit", "join", "privacy", "custom")
PAGE_STATUSES = ("draft", "in_review", "published", "archived")
BLOCK_TYPES = ("hero", "rich_text", "stats", "image_gallery", "cta", "faq", "logo_wall", "timeline")
BLOCK_STATUSES = ("draft", "published", "archived")


class UnifiedMixin:
    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=_uuid)
    org_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, default=_uuid)
    site_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="load-test")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SiteMedia(Base, UnifiedMixin):
    __tablename__ = "site_media"

    file_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    mime: Mapped[str] = mapped_column(String(100), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    alt_text: Mapped[str] = mapped_column(String(255), nullable=False)
    caption: Mapped[str | None] = mapped_column(String(255), nullable=True)
    usage_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint("length(btrim(alt_text)) > 0", name="ck_site_media_alt_text_nonblank"),
    )


class SitePage(Base, UnifiedMixin):
    __tablename__ = "site_page"

    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    page_type: Mapped[str] = mapped_column(String(20), nullable=False, default="custom")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    seo_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    og_image_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("site_media.id"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint(
            f"page_type IN ({', '.join(repr(t) for t in PAGE_TYPES)})",
            name="ck_site_page_page_type",
        ),
        CheckConstraint(
            f"status IN ({', '.join(repr(s) for s in PAGE_STATUSES)})",
            name="ck_site_page_status",
        ),
        Index(
            "uq_site_page_slug_live",
            "site_id",
            "slug",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )


class SiteBlock(Base, UnifiedMixin):
    __tablename__ = "site_block"

    page_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("site_page.id"), nullable=False
    )
    block_type: Mapped[str] = mapped_column(String(20), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")

    __table_args__ = (
        CheckConstraint(
            f"block_type IN ({', '.join(repr(t) for t in BLOCK_TYPES)})",
            name="ck_site_block_block_type",
        ),
        CheckConstraint(
            f"status IN ({', '.join(repr(s) for s in BLOCK_STATUSES)})",
            name="ck_site_block_status",
        ),
    )


class SitePageRevision(Base, UnifiedMixin):
    __tablename__ = "site_page_revision"

    page_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("site_page.id"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)

    __table_args__ = (
        Index("uq_site_page_revision_page_version", "page_id", "version", unique=True),
    )
