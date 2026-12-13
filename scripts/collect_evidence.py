"""一次性生成 evidence/ 证据文件：实跑测试、种子、通用查询并把原始输出落盘。

用法：python scripts/collect_evidence.py [--out evidence]
需要环境变量 HOME_DB_DSN；脚本只读--写自己建的测试数据，不打印 DSN 与口令。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
if __package__ in (None, ""):  # 直接以脚本运行时把项目根加入导入路径
    sys.path.insert(0, str(ROOT))

from app.site.home import seed_data  # noqa: E402  (须在 sys.path 设置之后导入)

MATRIX_EXPR = (
    "test_hero_ok or test_hero_title_too_long or test_highlight_stats_ok or "
    "test_highlight_stats_value_and_ref_both_empty or test_featured_events_ok or "
    "test_featured_events_auto_with_ids or test_space_teaser_ok or test_space_teaser_one_slug or "
    "test_join_cta_ok or test_join_cta_button_too_long"
)


def run(args: list[str]) -> tuple[int, str]:
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env["PYTHONPATH"] = str(ROOT)
    completed = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", env=env)
    output = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode, output


def write(out: Path, name: str, args: list[str], title: str = "") -> int:
    code, output = run(args)
    shown = " ".join(["python"] + args)
    header = f"# {title}\n$ {shown}\n" if title else f"$ {shown}\n"
    footer = f"\nEXIT={code}\n"
    (out / name).write_text(header + output + footer, encoding="utf-8")
    return code


def clear_rows() -> None:
    """清掉本站点此前的种子数据，让证据文件展示「从零创建」路径与 count=5。"""
    from sqlalchemy import text
    from app.db import make_engine, session_scope

    engine = make_engine()
    with session_scope(engine) as connection:
        connection.execute(
            text("DELETE FROM site_block WHERE site_id = :site"),
            {"site": str(seed_data.SITE_ID)},
        )
        connection.execute(
            text("DELETE FROM site_page WHERE site_id = :site"),
            {"site": str(seed_data.SITE_ID)},
        )
        connection.commit()
    engine.dispose()


def clear_counts(out: Path) -> None:
    """统计本站点当前的页面与区块数（不解析 payload），用于展示种子的前后对比。"""
    from sqlalchemy import text
    from app.db import make_engine, session_scope

    engine = make_engine()
    with session_scope(engine) as connection:
        page_count = connection.execute(
            text("SELECT count(*) FROM site_page WHERE site_id = :site AND deleted_at IS NULL"),
            {"site": str(seed_data.SITE_ID)},
        ).scalar()
        block_count = connection.execute(
            text("SELECT count(*) FROM site_block WHERE site_id = :site AND deleted_at IS NULL"),
            {"site": str(seed_data.SITE_ID)},
        ).scalar()
    engine.dispose()
    (out / "count-before-seed.txt").write_text(
        f"site_page(site)= {page_count}\nsite_block(site)= {block_count}\n", encoding="utf-8"
    )


def count_after(out: Path, name: str) -> None:
    from sqlalchemy import text
    from app.db import make_engine, session_scope

    engine = make_engine()
    with session_scope(engine) as connection:
        rows = connection.execute(
            text(
                "SELECT b.block_type, b.sort_order FROM site_block b JOIN site_page p ON p.id = b.page_id "
                "WHERE p.slug = 'home' AND p.deleted_at IS NULL AND b.deleted_at IS NULL ORDER BY b.sort_order"
            )
        ).all()
    engine.dispose()
    lines = [f"count = {len(rows)}", "block_type, sort_order"] + [f"{row[0]}, {row[1]}" for row in rows]
    (out / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def guard_duplicates(page_count: int, block_count: int) -> None:
    """清库后应无行（或只剩 1 个空首页）；若遗留重复种子数据，说明清理没跑到目标站点。"""
    if page_count > 1 or block_count > 0:
        raise AssertionError(f"清理后仍有遗留种子数据：site_page={page_count} site_block={block_count}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成证据文件")
    parser.add_argument("--out", default="evidence")
    args = parser.parse_args(argv)
    if not os.environ.get("HOME_DB_DSN", "").strip():
        print("error: HOME_DB_DSN 未设置", file=sys.stderr)
        return 2
    out = (ROOT / args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    codes = {}
    clear_rows()
    clear_counts(out)
    before = (out / "count-before-seed.txt").read_text(encoding="utf-8")
    guard_duplicates(*[int(line.split("=")[1]) for line in before.strip().splitlines()])
    codes["seed_first"] = write(out, "seed-query-run1.txt", [PY, "scripts/seed_home.py", "--print-blocks"])
    codes["query_after_seed"] = write(out, "seed-query-run1-query.txt", [PY, "scripts/query_home_blocks.py"])
    count_after(out, "count-after-run1.txt")
    codes["seed_second"] = write(out, "seed-query-run2.txt", [PY, "scripts/seed_home.py"])
    codes["query_after_second"] = write(out, "seed-query-run2-query.txt", [PY, "scripts/query_home_blocks.py"])
    count_after(out, "count-after-run2.txt")
    codes["matrix"] = write(out, "schema-matrix.txt", [PY, "-m", "pytest", "-p", "no:cacheprovider", "-v", "tests/test_home_blocks.py", "-k", MATRIX_EXPR], "AC1 矩阵：5 种区块 × 通过/失败 10 条")
    codes["title"] = write(out, "title-boundary.txt", [PY, "-m", "pytest", "-p", "no:cacheprovider", "-v", "tests/test_home_blocks.py", "-k", "title"], "AC2 主标题 24/25 与副标题 60/61 边界")
    codes["stats"] = write(out, "stats-boundary.txt", [PY, "-m", "pytest", "-p", "no:cacheprovider", "-v", "tests/test_home_blocks.py", "-k", "stats"], "AC3 value/stat_ref 三格与项数边界")
    codes["seed"] = write(out, "seed-tests.txt", [PY, "-m", "pytest", "-p", "no:cacheprovider", "-v", "tests/test_seed_home.py"], "AC4 种子写入 + 通用查询 + 幂等")
    codes["pytest"] = write(out, "pytest.txt", [PY, "-m", "pytest", "-p", "no:cacheprovider", "-v"])

    (out / "exit-codes.json").write_text(json.dumps(codes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, code in codes.items():
        print(f"{name}: EXIT={code}")
    return 0 if all(code == 0 for code in codes.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
