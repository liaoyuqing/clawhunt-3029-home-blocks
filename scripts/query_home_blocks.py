"""通用查询：按 site_page.slug='home' 关联读出 site_block 的 block_type 与 sort_order。

只查两列、不解析 JSONB；退出码 0 表示 count=5 且 sort_order 严格递增，1 表示不满足。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):  # 直接以脚本运行（python scripts/query_home_blocks.py）时把项目根加入导入路径
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session

from app.db import get_dsn, make_engine, session_scope  # noqa: E402

QUERY = text(
    """
    SELECT b.block_type, b.sort_order
    FROM site_block AS b
    JOIN site_page AS p ON p.id = b.page_id
    WHERE p.slug = :slug
      AND p.deleted_at IS NULL
      AND b.deleted_at IS NULL
    ORDER BY b.sort_order, b.block_type
    """
)


def query_home_blocks(session: Session, slug: str = "home") -> list[tuple[str, int]]:
    return [(row[0], row[1]) for row in session.execute(QUERY, {"slug": slug})]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="通用查询首页区块（block_type + sort_order）")
    parser.add_argument("--slug", default="home")
    parser.add_argument("--expect", type=int, default=5, help="期望区块数，默认 5")
    args = parser.parse_args(argv)

    try:
        get_dsn()  # 未配置时尽早给出明确错误
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    engine = make_engine()
    try:
        with session_scope(engine) as session:
            rows = query_home_blocks(session, args.slug)
    finally:
        engine.dispose()

    orders = [order for _, order in rows]
    increasing = all(left < right for left, right in zip(orders, orders[1:]))
    print(f"slug={args.slug} count={len(rows)}")
    print("block_types=" + ",".join(block_type for block_type, _ in rows))
    print("sort_orders=" + ",".join(str(order) for order in orders))
    print(f"strictly_increasing={increasing}")
    ok = len(rows) == args.expect and increasing
    print(f"result={'OK' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
