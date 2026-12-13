"""通用内容表 site_page / site_block（复用 S4-SITE-003 的表结构）。"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

BLOCK_TYPE_CHECK = "block_type IN ('hero', 'highlight_stats', 'featured_events', 'space_teaser', 'join_cta')"


class Base(DeclarativeBase):
    pass


class CommonColumns:
    """业务表统一公共字段：id(UUID)/org_id/site_id/created_at/created_by/updated_at/deleted_at。"""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SitePage(CommonColumns, Base):
    __tablename__ = "site_page"
    __table_args__ = (
        Index(
            "uq_site_page_site_slug_active",
            "site_id",
            "slug",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        {"comment": "官网页面：首页 slug=home、page_type=home"},
    )

    slug: Mapped[str] = mapped_column(String(64), nullable=False)
    page_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'published'"))


class SiteBlock(CommonColumns, Base):
    __tablename__ = "site_block"
    __table_args__ = (
        CheckConstraint(BLOCK_TYPE_CHECK, name="ck_site_block_block_type"),
        CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_site_block_payload_object"),
        Index(
            "ix_site_block_page_sort",
            "page_id",
            "sort_order",
            postgresql_where=text("deleted_at IS NULL"),
        ),
        {"comment": "官网页面内容区块：payload 结构由 app.site.home.blocks 的 schema 校验"},
    )

    page_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("site_page.id", ondelete="CASCADE"), nullable=False
    )
    block_type: Mapped[str] = mapped_column(String(32), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
