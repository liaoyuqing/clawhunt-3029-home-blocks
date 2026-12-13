# 依赖 Python 3.11+ 与 PostgreSQL 16；一切连接参数只从环境变量 HOME_DB_DSN 读取。
PYTHON ?= python
EVIDENCE ?= evidence

.PHONY: install migrate seed-home verify-home test evidence clean

install:
	$(PYTHON) -m pip install -r requirements.txt

migrate:
	$(PYTHON) -m alembic upgrade head

seed-home:
	$(PYTHON) scripts/seed_home.py --print-blocks

verify-home:
	$(PYTHON) scripts/query_home_blocks.py

test:
	$(PYTHON) -m pytest -q

evidence:
	$(PYTHON) scripts/collect_evidence.py --out $(EVIDENCE)

clean:
	rm -rf $(EVIDENCE) .pytest_cache

