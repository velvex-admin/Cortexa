"""The database: one file, one writer (D-05)."""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, MetaData, Table, create_engine, event, select, text
from sqlalchemy.pool import StaticPool

from cortexa.core.errors import NotFound

MINIMUM_SQLITE = (3, 51, 3)  # earlier versions have a write-ahead-log corruption fault


def _pragmas(connection: sqlite3.Connection, _record: object) -> None:
    connection.isolation_level = None  # transactions are begun explicitly below
    for p in ("journal_mode=WAL", "synchronous=FULL", "foreign_keys=ON", "busy_timeout=5000"):
        connection.execute(f"PRAGMA {p}")


class Database:
    """Wraps one connection. A lock makes every use strictly one at a time."""

    def __init__(self, path: Path) -> None:
        if sqlite3.sqlite_version_info < MINIMUM_SQLITE:
            raise RuntimeError(f"SQLite {sqlite3.sqlite_version} is too old; 3.51.3 or later is required")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.RLock()
        self.engine = create_engine(
            f"sqlite:///{path}", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        event.listen(self.engine, "connect", _pragmas)
        event.listen(self.engine, "begin", lambda c: c.exec_driver_sql("BEGIN IMMEDIATE"))
        self.migrated_from = self._migrate()
        self.meta = MetaData()
        self.meta.reflect(self.engine)

    # -- migrations ---------------------------------------------------------
    @staticmethod
    def _alembic() -> Config:
        cfg = Config()
        cfg.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
        return cfg

    def revision(self) -> str | None:
        with self._lock, self.engine.connect() as c:
            found = c.exec_driver_sql("SELECT 1 FROM sqlite_master WHERE name='alembic_version'").first()
            row = c.exec_driver_sql("SELECT version_num FROM alembic_version").first() if found else None
            c.rollback()
            return row[0] if row else None

    def _migrate(self) -> str | None:
        before = self.revision()
        cfg = self._alembic()
        with self._lock, self.engine.connect() as c:
            cfg.attributes["connection"] = c
            command.upgrade(cfg, "head")
            c.commit()
        return before

    # -- use ------------------------------------------------------------------
    def table(self, name: str) -> Table:
        return self.meta.tables[name]

    @contextmanager
    def begin(self) -> Iterator[Tx]:
        """One transaction: everything inside is kept, or nothing is."""
        with self._lock, self.engine.begin() as c:
            yield Tx(self, c)

    def snapshot_to(self, target: Path) -> None:
        """A consistent copy through SQLite's own backup interface; never a file copy."""
        target.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            src = sqlite3.connect(self.path)
            dst = sqlite3.connect(target)
            try:
                src.backup(dst)
                dst.execute("PRAGMA journal_mode=DELETE")
                ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                src.close()
                dst.close()
        if ok != "ok":
            raise RuntimeError(f"The copy of the database failed its check: {ok}")

    def close(self) -> None:
        with self._lock:
            self.engine.dispose()


JSON_COLUMNS = {
    "recipe", "properties", "stamp", "lock", "setup", "execution", "metrics", "assessment",
    "state_json", "payload", "requirement", "statuses", "draft", "choices", "flights", "result", "things", "built", "plan", "hidden", "fixed", "turns",
}


def _decode(row: Any) -> dict[str, Any]:
    d = dict(row._mapping)
    for k in JSON_COLUMNS & d.keys():
        if isinstance(d[k], str):
            d[k] = json.loads(d[k])
    return d


class Tx:
    """Small helpers over one open transaction. JSON columns go in and out as Python values."""

    def __init__(self, db: Database, connection: Connection) -> None:
        self.db = db
        self.c = connection

    @staticmethod
    def _encode(values: dict[str, Any]) -> dict[str, Any]:
        return {
            k: json.dumps(v, ensure_ascii=False, allow_nan=False)
            if k in JSON_COLUMNS and v is not None and not isinstance(v, str)
            else v
            for k, v in values.items()
        }

    def insert(self, table: str, **values: Any) -> dict[str, Any]:
        self.c.execute(self.db.table(table).insert().values(**self._encode(values)))
        return values

    def update(self, table: str, id: str, **values: Any) -> None:
        t = self.db.table(table)
        key = next(iter(t.primary_key.columns))
        self.c.execute(t.update().where(key == id).values(**self._encode(values)))

    def delete(self, table: str, id: str) -> None:
        t = self.db.table(table)
        key = next(iter(t.primary_key.columns))
        self.c.execute(t.delete().where(key == id))

    def get(self, table: str, id: str) -> dict[str, Any] | None:
        t = self.db.table(table)
        key = next(iter(t.primary_key.columns))
        row = self.c.execute(select(t).where(key == id)).first()
        return _decode(row) if row else None

    def need(self, table: str, id: str) -> dict[str, Any]:
        row = self.get(table, id)
        if row is None:
            raise NotFound(f"There is no such {table.replace('_', ' ')}.", id=id)
        return row

    def rows(self, table: str, order: str | None = None, desc: bool = False, **where: Any) -> list[dict[str, Any]]:
        t = self.db.table(table)
        q = select(t)
        for k, v in where.items():
            q = q.where(t.c[k].in_(v) if isinstance(v, (list, tuple, set)) else t.c[k] == v)
        if order:
            q = q.order_by(t.c[order].desc() if desc else t.c[order])
        return [_decode(r) for r in self.c.execute(q)]

    def sql(self, statement: str, **params: Any) -> list[dict[str, Any]]:
        result = self.c.execute(text(statement), params)
        return [_decode(r) for r in result] if result.returns_rows else []
