"""首页种子脚本：校验 5 个区块 payload 后写入 site_page / site_block。

行为：
- 页面按 (site_id, slug='home') 定位，不存在则创建；
- 先校验全部 payload，再清空该页面下已有区块后重新插入（幂等，重复执行 count 恒为 5）；
- DSN 只从环境变量 HOME_DB_DSN 读取。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

if __package__ in (None, ""):  # 直接以脚本运行（python scripts/seed_home.py）时把项目根加入导入路径
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import get_dsn, make_engine, session_scope  # noqa: E402
from app.models import SiteBlock, SitePage
from app.site.home import seed_data  # noqa: E402
from app.site.home.blocks import HOME_BLOCK_ORDER, unknown_extra_keys, validate_home_block  # noqa: E402


def _payload_json(model: Any) -> dict[str, Any]:
    """落库 payload：不含未知字段，UUID 转字符串。"""
    data = model.model_dump(mode="json")
    for key in unknown_extra_keys(model):
        data.pop(key, None)
    return data


def seed_home(session: Session, blocks: list[tuple[str, dict[str, Any]]] | None = None) -> dict[str, Any]:
    pairs = blocks if blocks is not None else seed_data.HOME_BLOCKS

    # 先整体校验：任何一段不合规都不改动数据库。
    validated = [(block_type, validate_home_block(block_type, payload)) for block_type, payload in pairs]
    orders = [HOME_BLOCK_ORDER[block_type] for block_type, _ in validated]
    if orders != sorted(orders) or len(set(orders)) != len(orders):
        raise ValueError(f"区块顺序常量不合法：{orders}")

    page = session.scalar(
        select(SitePage).where(
            SitePage.site_id == seed_data.SITE_ID,
            SitePage.slug == seed_data.PAGE_SLUG,
            SitePage.deleted_at.is_(None),
        )
    )
    created_page = False
    if page is None:
        page = SitePage(
            org_id=seed_data.ORG_ID,
            site_id=seed_data.SITE_ID,
            slug=seed_data.PAGE_SLUG,
            page_type=seed_data.PAGE_TYPE,
            title=seed_data.PAGE_TITLE,
            status="published",
            created_by=seed_data.CREATED_BY,
        )
        session.add(page)
        session.flush()
        created_page = True

    replaced = session.execute(delete(SiteBlock).where(SiteBlock.page_id == page.id)).rowcount or 0

    for block_type, model in validated:
        session.add(
            SiteBlock(
                org_id=seed_data.ORG_ID,
                site_id=seed_data.SITE_ID,
                page_id=page.id,
                block_type=block_type,
                payload=_payload_json(model),
                sort_order=HOME_BLOCK_ORDER[block_type],
                created_by=seed_data.CREATED_BY,
            )
        )
    session.commit()

    return {
        "page_id": str(page.id),
        "slug": page.slug,
        "page_type": page.page_type,
        "created_page": created_page,
        "replaced": replaced,
        "seeded": len(validated),
        "block_types": [block_type for block_type, _ in validated],
        "sort_orders": orders,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="写入虚构的首页 5 个区块（幂等）")
    parser.add_argument("--print-blocks", action="store_true", help="额外打印写入的区块与 sort_order")
    args = parser.parse_args(argv)

    try:
        get_dsn()  # 未配置时尽早给出明确错误
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    engine = make_engine()
    try:
        with session_scope(engine) as session:
            summary = seed_home(session)
    finally:
        engine.dispose()

    print("page: slug={slug} page_type={page_type} id={page_id}".format(**summary))
    if args.print_blocks:
        for block_type, order in zip(summary["block_types"], summary["sort_orders"]):
            print(f"block: {block_type} sort_order={order}")
    print("seeded={seeded} replaced={replaced} created_page={created_page}".format(**summary))
    print("block_types=" + ",".join(summary["block_types"]))
    print("sort_orders=" + ",".join(str(order) for order in summary["sort_orders"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
