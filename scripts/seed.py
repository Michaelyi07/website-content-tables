"""Seed script: reset the four tables and insert 10 fictional rows covering
site_media, site_page, site_block and site_page_revision.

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
                payload={"content": "# 虚构演示\n\n这是一段富文本内容。", "format": "markdown"},
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page.id,
                block_type="stats", sort_order=2, status="draft",
                payload=validate_payload("stats", {"items": [["会员企业", "100"], ["合作活动", "45"], ["入驻团队", "32"]]}),
            ),
        ]
        session.add_all(blocks)

        # second page (draft) covering more block types
        page2 = SitePage(
            org_id=org, site_id=site,
            slug="about", title="关于我们（虚构演示）", page_type="about",
            status="draft", version=1,
        )
        session.add(page2)
        session.flush()
        blocks += [
            SiteBlock(
                org_id=org, site_id=site, page_id=page2.id,
                block_type="image_gallery", sort_order=0, status="draft",
                payload=validate_payload("image_gallery", {"media_ids": [str(media.id)], "caption": "虚构演示图集"}),
            ),
            SiteBlock(
                org_id=org, site_id=site, page_id=page2.id,
                block_type="faq", sort_order=1, status="draft",
                payload=validate_payload("faq", {"items": [{"question": "如何预约参观？", "answer": "在小程序内提交预约申请即可。"}]}),
            ),
        ]
        session.add_all(blocks)

        revision = SitePageRevision(
            org_id=org, site_id=site, page_id=page.id, version=1,
            snapshot={"slug": "home", "title": "首页（虚构演示）", "block_count": 3},
        )
        session.add(revision)
        revision2 = SitePageRevision(
            org_id=org, site_id=site, page_id=page2.id, version=1,
            snapshot={"slug": "about", "title": "关于我们（虚构演示）", "block_count": 2},
        )
        session.add(revision2)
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
    if total != 10:
        print(f"ERROR: expected 10 rows total, got {total}")
        return 1
    print("seed OK: 10 fictional rows across 4 tables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
