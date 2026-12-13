"""AC4：执行种子脚本后，首页可通过通用查询读出 5 个区块且 sort_order 递增。

数据库用例只在 HOME_DB_DSN 存在时运行；表结构由 Alembic 迁移或 Base.metadata.create_all 保证。
"""

from __future__ import annotations

import os
import time

import pytest
from psycopg import OperationalError
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db import make_engine, session_scope
from app.models import Base, SiteBlock, SitePage
from app.site.home import seed_data
from app.site.home.blocks import HOME_BLOCK_ORDER, validate_home_block
from scripts.query_home_blocks import QUERY, query_home_blocks
from scripts.seed_home import seed_home

pytestmark = pytest.mark.db

EXPECTED_TYPES = ["hero", "highlight_stats", "featured_events", "space_teaser", "join_cta"]
EXPECTED_ORDERS = [10, 20, 30, 40, 50]


def _warm_connect(dsn: str, attempts: int = 3) -> None:
    """共享测试实例偶发在首个连接上断链（server closed the connection unexpectedly），先预热重试。"""
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            probe = make_engine(dsn)
            with probe.connect() as connection:
                connection.execute(text("SELECT 1"))
            probe.dispose()
            return
        except OperationalError as exc:  # pragma: no cover - 网络抖动路径
            last_error = exc
            time.sleep(1)
    raise AssertionError(f"PostgreSQL 连接预热失败：{last_error}")


@pytest.fixture(scope="module")
def engine():
    dsn = os.environ.get("HOME_DB_DSN", "").strip()
    if not dsn:
        pytest.skip("HOME_DB_DSN 未设置，跳过 PostgreSQL 用例")
    _warm_connect(dsn)
    eng = make_engine(dsn)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def session(engine):
    # 每条用例前清掉本站点种子数据，保证「从零创建」路径与 count=5 可复现。
    with session_scope(engine) as db_session:
        db_session.execute(text("DELETE FROM site_block WHERE site_id = :site"), {"site": seed_data.SITE_ID})
        db_session.execute(text("DELETE FROM site_page WHERE site_id = :site"), {"site": seed_data.SITE_ID})
        db_session.commit()
        yield db_session


def test_seed_home_writes_five_blocks_in_order(session: Session):
    summary = seed_home(session)
    assert summary["seeded"] == 5
    assert summary["created_page"] is True

    rows = query_home_blocks(session)
    assert len(rows) == 5
    assert [block_type for block_type, _ in rows] == EXPECTED_TYPES
    assert [order for _, order in rows] == EXPECTED_ORDERS


def test_generic_query_reads_only_two_columns(session: Session):
    seed_home(session)
    row = session.execute(QUERY, {"slug": "home"}).first()
    assert row is not None
    # 通用查询只取 block_type 与 sort_order，不解析 JSONB。
    assert list(row._mapping.keys()) == ["block_type", "sort_order"]


def test_seed_home_is_idempotent(session: Session):
    seed_home(session)
    first_count = session.scalar(select(func.count()).select_from(SiteBlock).where(SiteBlock.site_id == seed_data.SITE_ID))
    second = seed_home(session)
    second_count = session.scalar(select(func.count()).select_from(SiteBlock).where(SiteBlock.site_id == seed_data.SITE_ID))
    page_count = session.scalar(select(func.count()).select_from(SitePage).where(SitePage.site_id == seed_data.SITE_ID))

    assert first_count == 5
    assert second["replaced"] == 5
    assert second_count == 5
    assert page_count == 1


def test_seeded_payloads_revalidate(session: Session):
    seed_home(session)
    blocks = session.scalars(
        select(SiteBlock).where(SiteBlock.site_id == seed_data.SITE_ID).order_by(SiteBlock.sort_order)
    ).all()
    assert len(blocks) == 5
    for block in blocks:
        model = validate_home_block(block.block_type, block.payload)
        assert model.block_type == block.block_type
        assert block.sort_order == HOME_BLOCK_ORDER[block.block_type]


def test_seed_home_page_row(session: Session):
    seed_home(session)
    page = session.scalar(select(SitePage).where(SitePage.site_id == seed_data.SITE_ID, SitePage.slug == "home"))
    assert page is not None
    assert page.page_type == "home"
    assert page.deleted_at is None
