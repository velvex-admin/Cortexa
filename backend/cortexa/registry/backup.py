"""Backups, restores and saved worlds on a portable drive (D-56, D-57).

One format serves all three: a folder holding a consistent database snapshot, the files it
refers to, and a manifest of hashes. Nothing here uses symbolic links or unusual file names,
so the folder can live on an exFAT drive.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from cortexa import __version__
from cortexa.core.errors import Conflict, CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.settings import Paths
from cortexa.registry import events
from cortexa.registry.db import Database

MANIFEST = "cortexa-world.json"
FORMAT = 1


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _replace(tmp: Path, target: Path) -> None:
    with tmp.open("rb+") as f:
        os.fsync(f.fileno())
    os.replace(tmp, target)


def _blob_rows(database: Path) -> list[tuple[str, int]]:
    c = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        return [(h, s) for h, s in c.execute("SELECT hash, size FROM blob ORDER BY hash")]
    finally:
        c.close()


def world_identity(db: Database) -> dict[str, Any]:
    from cortexa.registry.projects import get_setting, set_setting

    with db.begin() as tx:
        ident = get_setting(tx, "world")
        if ident is None:
            ident = {"id": new_id(), "last_common": None}
            set_setting(tx, "world", ident)
        return ident


def head_of(db: Database) -> str:
    with db.begin() as tx:
        r = tx.sql("SELECT hash FROM event_log ORDER BY seq DESC LIMIT 1")
        return r[0]["hash"] if r else events.GENESIS


def read_manifest(folder: Path) -> dict[str, Any] | None:
    try:
        m = json.loads((folder / MANIFEST).read_text())
        return m if m.get("format") == FORMAT else None
    except (OSError, ValueError):
        return None


def save(db: Database, blobs: Path, target: Path, *, progress: Callable[[float], None] = lambda _: None) -> dict[str, Any]:
    """Write the whole world into `target`. Files already there are not copied again.

    The previous database copy stays usable until the new one is complete.
    """
    target.mkdir(parents=True, exist_ok=True)
    ident = world_identity(db)
    snap = target / "incoming.sqlite"
    snap.unlink(missing_ok=True)
    db.snapshot_to(snap)
    rows = _blob_rows(snap)
    total = sum(s for _, s in rows) or 1
    done = copied = 0
    for h, size in rows:
        dst = target / "files" / h[:2] / h
        if not (dst.exists() and dst.stat().st_size == size):
            src = blobs / h[:2] / h[2:4] / h
            if not src.exists():
                raise CortexaError("A stored file is missing, so the copy was stopped. The earlier copy is untouched.")
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_name(dst.name + ".part")
            shutil.copyfile(src, tmp)
            if _sha(tmp) != h:
                tmp.unlink()
                raise CortexaError("A file did not copy correctly to the drive. The earlier copy is untouched.")
            _replace(tmp, dst)
            copied += 1
        done += size
        progress(done / total)
    c = sqlite3.connect(f"file:{snap}?mode=ro", uri=True)
    head = c.execute("SELECT hash FROM event_log ORDER BY seq DESC LIMIT 1").fetchone()
    count = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("project", "site", "installation", "experiment")}
    c.close()
    name = f"world-{(head[0] if head else events.GENESIS)[:16]}.sqlite"
    _replace(snap, target / name)
    manifest = {
        "format": FORMAT, "program": __version__, "world_id": ident["id"], "saved_at": now_iso(),
        "head": head[0] if head else events.GENESIS, "database": name, "database_sha256": _sha(target / name),
        "files": len(rows), "bytes": sum(s for _, s in rows), "holds": count,
    }
    tmp = target / (MANIFEST + ".part")
    tmp.write_text(json.dumps(manifest, indent=2))
    _replace(tmp, target / MANIFEST)
    for old in target.glob("world-*.sqlite"):
        if old.name != name:
            old.unlink()
    return {**manifest, "copied": copied}


def verify(folder: Path) -> dict[str, Any]:
    """Check a saved world completely: database, every file, and the unbroken record."""
    m = read_manifest(folder)
    if m is None:
        raise CortexaError("There is no saved Cortexa world in that folder.")
    database = folder / m["database"]
    if not database.exists() or _sha(database) != m["database_sha256"]:
        return {"ok": False, "reason": "The saved database is damaged.", **m}
    missing = []
    for h, _ in _blob_rows(database):
        f = folder / "files" / h[:2] / h
        if not f.exists() or _sha(f) != h:
            missing.append(h)
    if missing:
        return {"ok": False, "reason": f"{len(missing)} saved files are missing or damaged.", **m}
    return {"ok": True, "reason": "Every file matches.", **m}


def restore(folder: Path, into: Paths) -> dict[str, Any]:
    """Restore into an *empty* data folder. Refuses to touch one that already holds a world."""
    if into.db.exists():
        raise Conflict("That folder already holds a world. Restoring needs an empty one.")
    result = verify(folder)
    if not result["ok"]:
        raise CortexaError(result["reason"] + " Nothing was restored.")
    into.create()
    database = folder / result["database"]
    for h, _ in _blob_rows(database):
        dst = into.blobs / h[:2] / h[2:4] / h
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            shutil.copyfile(folder / "files" / h[:2] / h, dst)
            dst.chmod(0o444)
    tmp = into.db.with_suffix(".incoming")
    shutil.copyfile(database, tmp)
    os.replace(tmp, into.db)
    db = Database(into.db)
    try:
        with db.begin() as tx:
            ok, text = events.verify_chain(tx)
    finally:
        db.close()
    if not ok:
        raise CortexaError(text)
    return {**result, "chain": text}


def drill(db: Database, paths: Paths) -> dict[str, Any]:
    """Prove that a backup can be restored: save, restore elsewhere, verify, clean up."""
    work = paths.root / f"drill-{new_id()}"
    try:
        saved = save(db, paths.blobs, work / "saved")
        r = restore(work / "saved", Paths(work / "restored"))
        return {"ok": True, "chain": r["chain"], "files": saved["files"], "at": now_iso()}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# -- choosing between two copies of the same world ----------------------------

def relation(db: Database, folder: Path) -> str:
    """How the saved world in `folder` relates to the one on this computer.

    same      - nothing to do
    drive_newer / device_newer - one simply continues the other
    diverged  - both have moved on separately; the owner must choose
    other     - a different world
    none      - no saved world there
    """
    m = read_manifest(folder)
    if m is None:
        return "none"
    if m["world_id"] != world_identity(db)["id"]:
        with db.begin() as tx:
            untouched = not tx.sql(
                "SELECT 1 FROM event_log WHERE json_extract(payload,'$.seeded') IS NOT 1 LIMIT 1")
        return "drive_newer" if untouched else "other"
    here = head_of(db)
    if here == m["head"]:
        return "same"
    with db.begin() as tx:
        if tx.sql("SELECT 1 FROM event_log WHERE hash=:h", h=m["head"]):
            return "device_newer"
    c = sqlite3.connect(f"file:{folder / m['database']}?mode=ro", uri=True)
    try:
        ahead = c.execute("SELECT 1 FROM event_log WHERE hash=?", (here,)).fetchone()
    finally:
        c.close()
    return "drive_newer" if ahead else "diverged"


def safe_folder_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9 _-]+", "", name).strip() or "world"
    return cleaned[:60]


def rotate(folder: Path, keep: int) -> None:
    kids = sorted(p for p in folder.iterdir() if p.is_dir() and re.fullmatch(r"auto-\d{8}T\d{6}Z", p.name))
    for old in kids[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
