"""The map store stays inside its limit, survives damage, and worlds saved by earlier versions still open (A25, A27).

tests/fixtures/world-<revision>.sql is a small world as each database version wrote it. Add one per migration:
    python tests/backend/test_storage.py
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
FIXTURES = ROOT / "tests" / "fixtures"


def test_the_map_store_forgets_the_oldest_first(tmp_path):
    from cortexa.data.tilecache import TileCache

    c = TileCache(tmp_path / "t.sqlite", cap=1_000_000)
    for i in range(300):
        c.put("a", 9, i, 0, b"x" * 9_900, "image/webp")
        c._c.execute("UPDATE tile SET used=? WHERE x=?", (float(i), i))
    kept = [i for i in range(300) if c.get("a", 9, i, 0)]
    assert c._total <= 1_000_000
    assert kept and kept[0] > 150 and kept[-1] == 299
    assert sum(1 for _ in kept) * 10_000 <= 1_000_000
    c.set_cap(100_000)
    assert c._total <= 100_000 and c.get("a", 9, 299, 0)


def test_lowering_the_limit_really_frees_the_disk(tmp_path):
    from cortexa.data.tilecache import TileCache

    f = tmp_path / "t.sqlite"
    c = TileCache(f, cap=50_000_000)
    for i in range(400):
        c.put("a", 9, i, 0, bytes(50_000), "image/webp")
    c._c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    before = f.stat().st_size
    c.set_cap(2_000_000)
    assert before > 20_000_000 and f.stat().st_size < 2_500_000


def test_the_pictures_give_way_when_the_disk_runs_full(tmp_path, monkeypatch):
    """The owner's disk holds more than Cortexa: room for the next update always stays free."""
    from collections import namedtuple

    from cortexa.data import tilecache

    disk = namedtuple("disk", "total used free")
    free = [tilecache.SPARE + 5_000_000]
    monkeypatch.setattr(tilecache.shutil, "disk_usage", lambda _: disk(1, 1, free[0]))
    monkeypatch.setattr(tilecache, "LOOK", 100_000)
    monkeypatch.setattr(tilecache, "LEAST", 1_000_000)
    c = tilecache.TileCache(tmp_path / "t.sqlite", cap=50_000_000)
    for i in range(400):
        c.put("a", 9, i, 0, bytes(50_000), "image/webp")
        free[0] = tilecache.SPARE + 5_000_000 - c._total
    assert 2_000_000 < c._total <= 5_000_000
    free[0] = 0  # something else has filled the disk
    for i in range(5):
        c.put("b", 9, i, 0, bytes(50_000), "image/webp")
    assert c._total <= 1_300_000


def test_a_cut_off_stored_file_is_replaced(tmp_path, db, project):
    """A full disk once left a short file under a real name, and it was trusted ever after."""
    from cortexa.core.settings import Paths
    from cortexa.registry import backup
    from cortexa.registry.store import BlobStore

    paths = Paths(tmp_path / "w")
    paths.create()
    store = BlobStore(paths.blobs)
    with db.begin() as tx:
        h = store.put(tx, b"a whole file" * 1000, "text/plain")
    backup.save(db, paths.blobs, tmp_path / "usb")
    other = Paths(tmp_path / "other")
    other.create()
    cut = other.blobs / h[:2] / h[2:4] / h
    cut.parent.mkdir(parents=True)
    cut.write_bytes(b"a whole")
    backup.restore(tmp_path / "usb", other)
    assert BlobStore(other.blobs).verify(h)
    # and damage on the drive is repaired by a save the owner asks for
    bad = tmp_path / "usb" / "files" / h[:2] / h
    bad.write_bytes(bytes(bad.stat().st_size))
    assert not backup.verify(tmp_path / "usb")["ok"]
    backup.save(db, paths.blobs, tmp_path / "usb", thorough=True)
    assert backup.verify(tmp_path / "usb")["ok"]


def test_a_damaged_map_store_starts_again(tmp_path):
    from cortexa.data.tilecache import TileCache

    f = tmp_path / "t.sqlite"
    f.write_bytes(b"this is not a database" * 500)
    c = TileCache(f)
    c.put("a", 1, 1, 1, b"ok", "x")
    assert c.get("a", 1, 1, 1) == (b"ok", "x")


def test_worlds_of_every_earlier_version_open(tmp_path):
    from cortexa.registry.db import Database

    found = sorted(FIXTURES.glob("world-*.sql"))
    assert found
    for f in found:
        path = tmp_path / f"{f.stem}.sqlite"
        with sqlite3.connect(path) as c:
            c.executescript(f.read_text())
        db = Database(path)
        with db.begin() as tx:
            assert [p["name"] for p in tx.rows("project")] == ["Old world"]
            site = tx.rows("site")[0]
            assert site["name"] == "Harbour" and abs(site["latitude"] - 12.5) < 1e-12
            assert len(tx.rows("event_log", order="seq")) == 2
        db.engine.dispose()
        with sqlite3.connect(path) as c:
            assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert not c.execute("PRAGMA foreign_key_check").fetchall()


if __name__ == "__main__":
    import tempfile

    from cortexa.registry import projects, sites
    from cortexa.registry.db import Database

    with tempfile.TemporaryDirectory() as t:
        db = Database(Path(t) / "w.sqlite")
        with db.begin() as tx:
            p = projects.create(tx, "Old world", "Kept so that later versions can prove they still open it")
            sites.claim(tx, project_id=p["id"], name="Harbour", body="moon", body_name="Moon", latitude=12.5, longitude=-40.25, elevation=-1200.0, frame="MOON_ME")
        rev = db.revision()
        db.engine.dispose()
        with sqlite3.connect(Path(t) / "w.sqlite") as c:
            (FIXTURES / f"world-{rev}.sql").write_text("\n".join(c.iterdump()) + "\n")
