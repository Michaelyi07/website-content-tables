"""AC2: for each of the 8 block_type values, one passing and one failing
payload case (16 cases total), plus a cross-type boundary case."""

from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from site_content.schemas import BLOCK_PAYLOAD_SCHEMAS, validate_payload

VALID_PAYLOADS: dict[str, dict] = {
    "hero": {"title": "欢迎来到会员空间", "subtitle": "虚构演示副标题", "cta_label": "了解详情", "cta_link": "/about"},
    "rich_text": {"content": "# 虚构演示\n\n一段富文本。", "format": "markdown"},
    "stats": {"items": [["会员企业", "100"], ["合作活动", "45"]]},
    "image_gallery": {"media_ids": [str(uuid.uuid4())], "caption": "虚构演示图集"},
    "cta": {"title": "立即入会", "button_label": "提交申请", "link": "/join"},
    "faq": {"items": [{"question": "如何预约参观？", "answer": "在小程序内提交预约申请即可。"}]},
    "logo_wall": {"items": [str(uuid.uuid4()), str(uuid.uuid4())]},
    "timeline": {"items": [{"date_label": "2026-01", "title": "平台上线", "description": "虚构演示"}]},
}

INVALID_PAYLOADS: dict[str, dict] = {
    "hero": {"subtitle": "缺 title"},                                    # required title missing
    "rich_text": {"content": ""},                                        # empty content
    "stats": {"items": []},                                              # empty items
    "image_gallery": {"media_ids": []},                                  # empty media_ids
    "cta": {"title": "立即入会", "button_label": "", "link": "/join"},    # blank button_label
    "faq": {"items": []},                                                # empty items
    "logo_wall": {"items": []},                                          # empty items
    "timeline": {"items": [{"date_label": "2026-01"}]},                  # missing title
}


def test_exactly_eight_block_types():
    assert len(BLOCK_PAYLOAD_SCHEMAS) == 8
    assert set(BLOCK_PAYLOAD_SCHEMAS) == {
        "hero", "rich_text", "stats", "image_gallery", "cta", "faq", "logo_wall", "timeline",
    }


@pytest.mark.parametrize("block_type", sorted(VALID_PAYLOADS))
def test_valid_payload_passes(block_type: str):
    validated = validate_payload(block_type, VALID_PAYLOADS[block_type])
    assert validated  # returns the normalized dict


@pytest.mark.parametrize("block_type", sorted(INVALID_PAYLOADS))
def test_invalid_payload_fails(block_type: str):
    with pytest.raises(ValidationError):
        validate_payload(block_type, INVALID_PAYLOADS[block_type])


def test_cross_type_payload_fails():
    # a payload valid for hero is invalid under timeline (missing date_label)
    with pytest.raises(ValidationError):
        validate_payload("timeline", VALID_PAYLOADS["hero"])


def test_unknown_block_type_raises_keyerror():
    with pytest.raises(KeyError):
        validate_payload("marquee", {"anything": 1})
