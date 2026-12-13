"""site_page / site_block 最小表结构（S4-SITE-003 合入后删除本迁移）

Revision ID: 0001_site_page_site_block
Revises:
Create Date: 2026-12-13
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_site_page_site_block"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BLOCK_TYPE_CHECK = "block_type IN ('hero', 'highlight_stats', 'featured_events', 'space_teaser', 'join_cta')"


def upgrade() -> None:
    op.create_table(
        "site_page",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("page_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=True),
        sa.Column("status", sa.String(length=16), server_default=sa.text("'published'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        comment="官网页面：首页 slug=home、page_type=home",
    )
    op.create_index(
        "uq_site_page_site_slug_active",
        "site_page",
        ["site_id", "slug"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "site_block",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("block_type", sa.String(length=32), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(BLOCK_TYPE_CHECK, name="ck_site_block_block_type"),
        sa.CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_site_block_payload_object"),
        sa.ForeignKeyConstraint(["page_id"], ["site_page.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        comment="官网页面内容区块：payload 结构由 app.site.home.blocks 的 schema 校验",
    )
    op.create_index(
        "ix_site_block_page_sort",
        "site_block",
        ["page_id", "sort_order"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_site_block_page_sort", table_name="site_block")
    op.drop_table("site_block")
    op.drop_index("uq_site_page_site_slug_active", table_name="site_page")
    op.drop_table("site_page")
