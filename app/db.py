"""数据库连接：DSN 只从环境变量 HOME_DB_DSN 读取。

共享测试实例偶发在建立首个连接时直接断链（server closed the connection unexpectedly），
connect_with_retry() 统一做几次短重试，属于连接层韧性，不掩盖业务错误。
"""

from __future__ import annotations

import os
import time
from contextlib import contextmanager
from typing import Any, Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

DSN_ENV = "HOME_DB_DSN"
CONNECT_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 1.0


def get_dsn() -> str:
    dsn = os.environ.get(DSN_ENV, "").strip()
    if not dsn:
        raise RuntimeError(f"环境变量 {DSN_ENV} 未设置，请参考 README 第 2 节自行拼出连接串")
    return dsn


def make_engine(dsn: str | None = None) -> Engine:
    return create_engine(dsn or get_dsn(), pool_pre_ping=True, pool_recycle=1800, future=True)


def connect_with_retry(engine: Engine, attempts: int = CONNECT_ATTEMPTS) -> Any:
    """建立连接；仅在连接阶段被对端断开时重试，SQL 本身的异常直接抛出。"""
    from sqlalchemy.exc import OperationalError

    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return engine.connect()
        except OperationalError as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(RETRY_DELAY_SECONDS)
    raise last_error  # type: ignore[misc]


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """with session_scope(engine) as session: ... 合并了连接重试。"""
    connection = connect_with_retry(engine)
    session = Session(bind=connection, expire_on_commit=False, future=True)
    try:
        yield session
    finally:
        session.close()
        connection.close()
