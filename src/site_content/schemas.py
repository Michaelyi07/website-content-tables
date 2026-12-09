"""Pydantic payload schemas for the 8 block types (ticket S4-SITE-003).

Each block_type has one payload schema; BLOCK_PAYLOAD_SCHEMAS maps the
block_type to its schema class so callers can validate a payload against the
declared type:

    from site_content.schemas import BLOCK_PAYLOAD_SCHEMAS, validate_payload

    validate_payload("hero", {"title": "Welcome", ...})   # ok
    validate_payload("hero", {"wrong": "shape"})          # ValidationError
"""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HeroPayload(_Strict):
    title: str = Field(min_length=1, max_length=120)
    subtitle: str | None = Field(default=None, max_length=200)
    image_media_id: uuid.UUID | None = None
    cta_label: str | None = Field(default=None, max_length=40)
    cta_link: str | None = Field(default=None, max_length=300)


class RichTextPayload(_Strict):
    content: str = Field(min_length=1)
    format: Literal["markdown", "html"] = "markdown"


class StatsPayload(_Strict):
    items: list[tuple[str, str]] = Field(min_length=1, max_length=12)

    @field_validator("items")
    @classmethod
    def _non_empty_labels(cls, v: list[tuple[str, str]]) -> list[tuple[str, str]]:
        for label, _value in v:
            if not label.strip():
                raise ValueError("stat label must not be blank")
        return v


class ImageGalleryPayload(_Strict):
    media_ids: list[uuid.UUID] = Field(min_length=1, max_length=20)
    caption: str | None = Field(default=None, max_length=200)


class CtaPayload(_Strict):
    title: str = Field(min_length=1, max_length=120)
    button_label: str = Field(min_length=1, max_length=40)
    link: str = Field(min_length=1, max_length=300)


class FaqItem(_Strict):
    question: str = Field(min_length=1, max_length=200)
    answer: str = Field(min_length=1)


class FaqPayload(_Strict):
    items: list[FaqItem] = Field(min_length=1, max_length=30)


class LogoWallPayload(_Strict):
    items: list[uuid.UUID] = Field(min_length=1, max_length=20)


class TimelinePayload(_Strict):
    items: list[dict] = Field(min_length=1, max_length=30)

    @field_validator("items")
    @classmethod
    def _each_has_date_and_title(cls, v: list[dict]) -> list[dict]:
        for item in v:
            if not isinstance(item, dict):
                raise ValueError("timeline item must be an object")
            if not str(item.get("date_label", "")).strip() or not str(item.get("title", "")).strip():
                raise ValueError("timeline item requires date_label and title")
        return v


BLOCK_PAYLOAD_SCHEMAS: dict[str, type[BaseModel]] = {
    "hero": HeroPayload,
    "rich_text": RichTextPayload,
    "stats": StatsPayload,
    "image_gallery": ImageGalleryPayload,
    "cta": CtaPayload,
    "faq": FaqPayload,
    "logo_wall": LogoWallPayload,
    "timeline": TimelinePayload,
}

assert set(BLOCK_PAYLOAD_SCHEMAS) == {
    "hero", "rich_text", "stats", "image_gallery", "cta", "faq", "logo_wall", "timeline",
}


def validate_payload(block_type: str, payload: dict) -> dict:
    """Validate a payload against the schema declared for block_type.

    Returns the validated model dict; raises ValidationError (or KeyError for
    an unknown block_type) on failure.
    """
    schema = BLOCK_PAYLOAD_SCHEMAS[block_type]  # KeyError for unknown type
    return schema.model_validate(payload).model_dump(mode="json")
