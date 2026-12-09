"""Seed script: reset the four tables and insert fictional rows covering
site_media, site_page, site_block and site_page_revision. Composition:
1 media + 1 page + 8 blocks (one per block_type, ALL 8 types covered) +
1 revision = 10 content rows + 1 media asset.

Usage: python scripts/seed.py    (env: SITE_CONTENT_DATABASE_URL, required)
Idempotent: deletes all rows first (downstream FK order), then inserts.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from sqlalchemy import create_engine, delete  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from site_content.models import (  # noqa: E402
    SiteBlock,
    SiteMedia,
    SitePage,
    SitePageRevision,
)
from site_content.schemas import BLOCK_PAYLOAD_SCHEMAS, validate_payload  # noqa: E402

DATABASE_URL = os.environ["SITE_CONTENT_DATABASE_URL"]  # required, env-only


def main() -> int:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    org = "11111111-1111-1111-1111-111111111111"
    site = "22222222-2222-2222-2222-222222222222"

    with Session(engine) as session:
        # reset (FK order: children first)
        session.execute(delete(SitePageRevision))
        session.execute(delete(SiteBlock))
        session.execute(delete(SitePage))
        session.execute(delete(SiteMedia))
        session.flush()

        media = SiteMedia(
            org_id=org, site_id=site,
            file_key="media/2026/12/demo-hero.jpg", mime="image/jpeg",
            width=1920, height=1080, size_bytes=245760,
            alt_text="虚构演示：前台接待区照片",
            caption="前台接待区", usage_count=2,
        )
        session.add(media)
        session.flush()

        page = SitePage(
            org_id=org, site_id=site,
            slug="home", title="首页（虚构演示）", page_type="home",
            status="published", seo_title="会员空间平台首页",
            seo_description="虚构演示的 SEO 描述文本", og_image_id=media.id,
            published_at=None, version=1,
        )
        session.add(page)
        session.flush()

        blocks = [
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="hero", sort_order=0, status="published",
                payload=validate_payload("hero", {"title": "欢迎来到会员空间", "subtitle": "虚构演示副标题", "cta_label": "了解详情", "cta_link": "/about"}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="rich_text", sort_order=1, status="published",
                payload=validate_payload("rich_text", {"content": "# 虚构演示\n\n这是一段富文本内容。", "format": "markdown"}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="stats", sort_order=2, status="draft",
                payload=validate_payload("stats", {"items": [["会员企业", "100"], ["合作活动", "45"], ["入驻团队", "32"]]}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="image_gallery", sort_order=3, status="draft",
                payload=validate_payload("image_gallery", {"media_ids": [str(media.id)], "caption": "虚构演示图集"}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="cta", sort_order=4, status="draft",
                payload=validate_payload("cta", {"title": "立即入会", "button_label": "提交申请", "link": "/join"}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="faq", sort_order=5, status="draft",
                payload=validate_payload("faq", {"items": [{"question": "如何预约参观？", "answer": "在小程序内提交预约申请即可。"}]}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="logo_wall", sort_order=6, status="draft",
                payload=validate_payload("logo_wall", {"items": [str(media.id)]}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="timeline", sort_order=7, status="draft",
                payload=validate_payload("timeline", {"items": [{"date_label": "2026-01", "title": "平台上线", "description": "虚构演示"}]}),
            ),
        ]
        session.add_all(blocks)

        revision = SitePageRevision(
            org_id=org, site_id=site, page_id=page.id, version=1,
            snapshot={"slug": "home", "title": "首页（虚构演示）", "block_count": 8},
        )
        session.add(revision)
        session.commit()

        # every seeded block payload must be valid under its Pydantic schema
        for b in blocks:
            assert BLOCK_PAYLOAD_SCHEMAS[b.block_type].model_validate(b.payload)
        counts = {
            "site_media": session.query(SiteMedia).count(),
            "site_page": session.query(SitePage).count(),
            "site_block": session.query(SiteBlock).count(),
            "site_page_revision": session.query(SitePageRevision).count(),
        }
    total = sum(counts.values())
    print(f"seeded rows: {counts} total={total}")
    if total != 11:
        print(f"ERROR: expected 11 rows total, got {total}")
        return 1
    print("seed OK: 10 fictional content rows (1 page + 8 blocks covering ALL 8 block_types + 1 revision) plus 1 media asset = 11 rows across 4 tables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
