"""One capped, disposable file of streamed tiles (D-18, A25). Losing it loses nothing."""

from __future__ import annotations

import contextlib
import logging
import shutil
import sqlite3
import threading
import time
from pathlib import Path

from cortexa.data.tiling import EDITION

DEFAULT_CAP = 2 * 1024**3
SPARE = 1600 * 1024**2  # left free on the disk for everything else: as much as the next update of Cortexa needs
LEAST = 100 * 1024**2  # that much is always kept, however full the disk
LOOK = 16 * 1024**2  # how much may arrive before the disk is looked at again
log = logging.getLogger(__name__)


class TileCache:
    refusing = False  # the disk did not take the last picture
    _since = LOOK  # bytes since the last look at the disk

    def __init__(self, path: Path, cap: int = DEFAULT_CAP) -> None:
        self.path, self.cap = path, cap
        self.limit = cap
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._c = self._open()

    def _open(self) -> sqlite3.Connection:
        try:
            return self._prepare()
        except sqlite3.DatabaseError:  # damaged: it is only a cache, so start again
            for suffix in ("", "-wal", "-shm"):
                Path(str(self.path) + suffix).unlink(missing_ok=True)
            return self._prepare()

    def _prepare(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        c.execute("PRAGMA auto_vacuum=INCREMENTAL")
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute(
            "CREATE TABLE IF NOT EXISTS tile (layer TEXT, z INTEGER, x INTEGER, y INTEGER, data BLOB, "
            "media TEXT, size INTEGER, used REAL, PRIMARY KEY (layer, z, x, y))")
        c.execute("CREATE INDEX IF NOT EXISTS tile_used ON tile(used)")
        if c.execute("PRAGMA user_version").fetchone()[0] != EDITION:  # cut by an earlier rule: they would be drawn in the wrong place
            c.execute("DELETE FROM tile")
            c.execute("VACUUM")
            c.execute(f"PRAGMA user_version={EDITION}")
        self._total = c.execute("SELECT coalesce(sum(size),0) FROM tile").fetchone()[0]
        return c

    def get(self, layer: str, z: int, x: int, y: int) -> tuple[bytes, str] | None:
        """An empty `bytes` means: known to have no data here."""
        with self._lock:
            row = self._c.execute(
                "SELECT data, media, used, rowid FROM tile WHERE layer=? AND z=? AND x=? AND y=?", (layer, z, x, y)
            ).fetchone()
            if row is None:
                return None
            now = time.time()
            if now - row[2] > 3600:
                with contextlib.suppress(sqlite3.Error):  # on a full disk the picture is still there to be read
                    self._c.execute("UPDATE tile SET used=? WHERE rowid=?", (now, row[3]))
            return row[0], row[1]

    def put(self, layer: str, z: int, x: int, y: int, data: bytes, media: str) -> None:
        """Keep a tile. When the disk is full or refuses, the picture is still shown; it is only not kept."""
        try:
            self._put(layer, z, x, y, data, media)
        except sqlite3.Error as e:
            if not self.refusing:
                log.warning("Close-up pictures cannot be kept: %s", e)
            self.refusing = True
        else:
            self.refusing = False

    def _put(self, layer: str, z: int, x: int, y: int, data: bytes, media: str) -> None:
        with self._lock:
            old = self._c.execute("SELECT size FROM tile WHERE layer=? AND z=? AND x=? AND y=?", (layer, z, x, y)).fetchone()
            size = len(data) + 100
            self._c.execute("INSERT OR REPLACE INTO tile VALUES (?,?,?,?,?,?,?,?)",
                            (layer, z, x, y, data, media, size, time.time()))
            self._total += size - (old[0] if old else 0)
            self._since += size
            if self._since >= LOOK:
                self._since = 0
                self.limit = self.room()
            if self._total > self.limit:
                self._trim()

    def room(self) -> int:
        """What the pictures may take: the owner's limit, or less if the disk runs full."""
        try:
            free = shutil.disk_usage(self.path.parent).free
        except OSError:
            return self.cap
        return max(min(self.cap, self._total + free - SPARE), min(LEAST, self.cap))

    def _trim(self) -> None:
        """Forget the least recently seen tiles until a tenth of the space is free again."""
        goal = int(self.limit * 0.9)
        while self._total > goal:
            rows = self._c.execute("SELECT rowid, size FROM tile ORDER BY used LIMIT 500").fetchall()
            if not rows:
                break
            gone = []
            for rowid, size in rows:
                gone.append((rowid,))
                self._total -= size
                if self._total <= goal:
                    break
            self._c.execute("BEGIN")
            self._c.executemany("DELETE FROM tile WHERE rowid=?", gone)
            self._c.execute("COMMIT")
        self._c.execute("PRAGMA incremental_vacuum").fetchall()  # each step frees one page, so all of them must be taken
        self._c.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    def set_cap(self, cap: int) -> None:
        with self._lock:
            self.cap = cap
            self.limit = self.room()
            if self._total > self.limit:
                self._trim()

    def clear(self) -> None:
        with self._lock:
            self._c.execute("DELETE FROM tile")
            self._total = 0
            self._c.execute("VACUUM")

    def stats(self) -> dict[str, object]:
        with self._lock:
            layers = self._c.execute("SELECT layer, count(*), sum(size) FROM tile GROUP BY layer").fetchall()
            return {"bytes": self._total, "cap": self.cap, "limit": self.limit,
                    "layers": [{"id": a, "tiles": n, "bytes": b} for a, n, b in layers]}

    def close(self) -> None:
        with self._lock:
            self._c.close()


class TilePack:
    """The base map of one layer in one file: always there, never evicted."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._local = threading.local()

    @property
    def exists(self) -> bool:
        return self.path.exists()

    def get(self, z: int, x: int, y: int) -> bytes | None:
        c = getattr(self._local, "c", None)
        if c is None:
            if not self.exists:
                return None
            c = self._local.c = sqlite3.connect(f"file:{self.path}?mode=ro&immutable=1", uri=True)
        row = c.execute("SELECT data FROM tile WHERE z=? AND x=? AND y=?", (z, x, y)).fetchone()
        return row[0] if row else None

    @staticmethod
    def write(path: Path, tiles: list[tuple[int, int, int, bytes]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.unlink(missing_ok=True)
        c = sqlite3.connect(part)
        c.execute("PRAGMA journal_mode=OFF")
        c.execute("CREATE TABLE tile (z INTEGER, x INTEGER, y INTEGER, data BLOB, PRIMARY KEY (z,x,y)) WITHOUT ROWID")
        c.executemany("INSERT INTO tile VALUES (?,?,?,?)", tiles)
        c.commit()
        c.close()
        part.replace(path)
