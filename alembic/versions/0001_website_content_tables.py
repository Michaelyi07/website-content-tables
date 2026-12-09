"""website content tables: site_page / site_block / site_media / site_page_revision

Revision ID: 0001
Revises:
Create Date: 2026-12-09
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

PAGE_TYPES = ("home", "about", "spaces", "events", "industries", "visit", "join", "privacy", "custom")
PAGE_STATUSES = ("draft", "in_review", "published", "archived")
BLOCK_TYPES = ("hero", "rich_text", "stats", "image_gallery", "cta", "faq", "logo_wall", "timeline")
BLOCK_STATUSES = ("draft", "published", "archived")

UNIFIED_COLUMNS = [
    sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
    sa.Column("org_id", pg.UUID(as_uuid=True), nullable=False),
    sa.Column("site_id", pg.UUID(as_uuid=True), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("created_by", sa.String(64), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
]


def upgrade() -> None:
    op.create_table(
        "site_media",
        *UNIFIED_COLUMNS,
        sa.Column("file_key", sa.String(255), nullable=False),
        sa.Column("mime", sa.String(100), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("size_bytes", sa.Integer(), nullable=True),
        sa.Column("alt_text", sa.String(255), nullable=False),
        sa.Column("caption", sa.String(255), nullable=True),
        sa.Column("usage_count", sa.Integer(), nullable=False),
        sa.UniqueConstraint("file_key", name="uq_site_media_file_key"),
        sa.CheckConstraint("length(btrim(alt_text)) > 0", name="ck_site_media_alt_text_nonblank"),
    )

    op.create_table(
        "site_page",
        *UNIFIED_COLUMNS,
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("page_type", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("seo_title", sa.String(200), nullable=True),
        sa.Column("seo_description", sa.Text(), nullable=True),
        sa.Column("og_image_id", pg.UUID(as_uuid=True), sa.ForeignKey("site_media.id"), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "page_type IN ({})".format(", ".join(repr(t) for t in PAGE_TYPES)),
            name="ck_site_page_page_type",
        ),
        sa.CheckConstraint(
            "status IN ({})".format(", ".join(repr(s) for s in PAGE_STATUSES)),
            name="ck_site_page_status",
        ),
    )
    op.create_index(
        "uq_site_page_slug_live",
        "site_page",
        ["site_id", "slug"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "site_block",
        *UNIFIED_COLUMNS,
        sa.Column("page_id", pg.UUID(as_uuid=True), sa.ForeignKey("site_page.id"), nullable=False),
        sa.Column("block_type", sa.String(20), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("payload", pg.JSONB(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "block_type IN ({})".format(", ".join(repr(t) for t in BLOCK_TYPES)),
            name="ck_site_block_block_type",
        ),
        sa.CheckConstraint(
            "status IN ({})".format(", ".join(repr(s) for s in BLOCK_STATUSES)),
            name="ck_site_block_status",
        ),
    )

    op.create_table(
        "site_page_revision",
        *UNIFIED_COLUMNS,
        sa.Column("page_id", pg.UUID(as_uuid=True), sa.ForeignKey("site_page.id"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot", pg.JSONB(), nullable=False),
    )
    op.create_index(
        "uq_site_page_revision_page_version",
        "site_page_revision",
        ["page_id", "version"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_site_page_revision_page_version", table_name="site_page_revision")
    op.drop_table("site_page_revision")
    op.drop_table("site_block")
    op.drop_index("uq_site_page_slug_live", table_name="site_page")
    op.drop_table("site_page")
    op.drop_table("site_media")
