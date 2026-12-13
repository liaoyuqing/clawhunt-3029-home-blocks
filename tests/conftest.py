"""把项目根目录加入 sys.path，便于直接运行 pytest 与 python -m pytest 两种方式。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
