"""Backups, restores and saved worlds on a portable drive (D-56, D-57).

One format serves all three: a folder holding a consistent database snapshot, the files it
refers to, and a manifest of hashes. Nothing here uses symbolic links or unusual file names,
so the folder can live on an exFAT drive.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import threading
from collections.abc import Callable, Iterator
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


def _copy(src: Path, dst: Path, digest: str) -> bool:
    """Copy one stored file so that its final name only ever holds the whole, checked file."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    shutil.copyfile(src, tmp)
    if _sha(tmp) != digest:
        tmp.unlink()
        return False
    _replace(tmp, dst)
    return True


_here = threading.Lock()


@contextlib.contextmanager
def _one_at_a_time(blobs: Path) -> Iterator[None]:
    """Two copies being made at once, even by two programs, would trip over each other."""
    blobs.mkdir(parents=True, exist_ok=True)
    with _here, (blobs / ".saving").open("w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


# what changes by itself or only says where the camera was; everything else is the owner's work
NOT_WORK = {"event_log", "setting", "workspace_state", "job", "mission_evaluation", "blob", "alembic_version"}


def _mark(c: Any) -> str:
    """A fingerprint of everything the owner made, including quiet edits that leave no entry in the record."""
    h = hashlib.sha256()
    names = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for t in names:
        if t not in NOT_WORK:
            h.update(t.encode())
            for row in c.execute(f'SELECT * FROM "{t}" ORDER BY 1, 2'):
                h.update(repr(tuple(row)).encode())
    return h.hexdigest()


def _state(c: Any) -> str:
    head = c.execute("SELECT hash FROM event_log ORDER BY seq DESC LIMIT 1").fetchone()
    return f"{(head[0] if head else events.GENESIS)[:32]}-{_mark(c)[:32]}"


def state_of(db: Database) -> str:
    with db.begin() as tx:
        return _state(tx.c.connection.driver_connection)


def _remember(db: Database) -> None:
    """Every saved world carries the list of states it has passed through, so that two copies can tell which came first."""
    from cortexa.registry.projects import get_setting, set_setting

    with db.begin() as tx:
        now, past = _state(tx.c.connection.driver_connection), get_setting(tx, "past_states", [])
        if not past or past[-1] != now:
            set_setting(tx, "past_states", [*past, now][-400:])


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


def save(db: Database, blobs: Path, target: Path, *, progress: Callable[[float], None] = lambda _: None, thorough: bool = False) -> dict[str, Any]:
    """Write the whole world into `target`. Files already there are not copied again.

    The previous copy stays complete and readable until the new one is finished, even if the drive is pulled out.
    `thorough` reads every file already there and replaces any that has been damaged.
    """
    with _one_at_a_time(blobs):
        target.mkdir(parents=True, exist_ok=True)
        ident = world_identity(db)
        _remember(db)
        snap = target / "incoming.sqlite"
        snap.unlink(missing_ok=True)
        db.snapshot_to(snap)
        rows = _blob_rows(snap)
        total = sum(s for _, s in rows) or 1
        done = copied = 0
        for h, size in rows:
            dst = target / "files" / h[:2] / h
            if not (dst.exists() and dst.stat().st_size == size and (not thorough or _sha(dst) == h)):
                src = blobs / h[:2] / h[2:4] / h
                if not src.exists():
                    raise CortexaError("A stored file is missing, so the copy was stopped. The earlier copy is untouched.")
                if not _copy(src, dst, h):
                    good = _sha(src) == h
                    raise CortexaError("A file did not copy correctly to the drive. The earlier copy is untouched." if good else
                                       "A stored file on this computer is damaged, so the copy was stopped. The earlier copy is untouched.")
                copied += 1
            done += size
            progress(done / total)
        c = sqlite3.connect(f"file:{snap}?mode=ro", uri=True)
        head = c.execute("SELECT hash FROM event_log ORDER BY seq DESC LIMIT 1").fetchone()
        count = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("project", "site", "installation", "experiment")}
        state = _state(c)
        c.close()
        whole = _sha(snap)
        name = f"world-{whole[:16]}.sqlite"  # never the name of the earlier copy, unless it is the very same
        _replace(snap, target / name)
        manifest = {
            "format": FORMAT, "program": __version__, "world_id": ident["id"], "saved_at": now_iso(),
            "head": head[0] if head else events.GENESIS, "state": state, "database": name, "database_sha256": whole,
            "files": len(rows), "bytes": sum(s for _, s in rows), "holds": count,
        }
        tmp = target / (MANIFEST + ".part")
        tmp.write_text(json.dumps(manifest, indent=2))
        _replace(tmp, target / MANIFEST)
        with contextlib.suppress(OSError):  # make sure the drive has it before saying so
            fd = os.open(target, os.O_RDONLY)
            os.fsync(fd)
            os.close(fd)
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


def stage(folder: Path, into: Paths) -> tuple[Path, dict[str, Any]]:
    """Bring a saved world beside the present one, completely checked, without touching the present one."""
    result = verify(folder)
    if not result["ok"]:
        raise CortexaError(result["reason"] + " Nothing was restored.")
    into.create()
    database = folder / result["database"]
    for h, size in _blob_rows(database):
        dst = into.blobs / h[:2] / h[2:4] / h
        if not (dst.exists() and dst.stat().st_size == size) and not _copy(folder / "files" / h[:2] / h, dst, h):
            raise CortexaError("A file did not copy correctly from the drive. Nothing was restored.")
        dst.chmod(0o444)
    tmp = into.db.with_name("incoming.sqlite")
    for old in into.db.parent.glob("incoming.sqlite*"):
        old.unlink()
    shutil.copyfile(database, tmp)
    if _sha(tmp) != result["database_sha256"]:
        raise CortexaError("The database did not copy correctly from the drive. Nothing was restored.")
    db = Database(tmp)
    try:
        with db.begin() as tx:
            ok, text = events.verify_chain(tx)
    finally:
        db.close()
    if not ok:
        raise CortexaError(text)
    return tmp, {**result, "chain": text}


def restore(folder: Path, into: Paths) -> dict[str, Any]:
    """Restore into an *empty* data folder. Refuses to touch one that already holds a world."""
    if into.db.exists():
        raise Conflict("That folder already holds a world. Restoring needs an empty one.")
    staged, result = stage(folder, into)
    _replace(staged, into.db)
    return result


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
    from cortexa.registry.projects import get_setting

    here, there = state_of(db), m.get("state")
    if here == there:
        return "same"
    with db.begin() as tx:
        if there in get_setting(tx, "past_states", []):
            return "device_newer"  # the drive holds something this world has already been
        known = bool(tx.sql("SELECT 1 FROM event_log WHERE hash=:h", h=m["head"]))
    c = sqlite3.connect(f"file:{folder / m['database']}?mode=ro", uri=True)
    try:
        past = c.execute("SELECT value FROM setting WHERE key='past_states'").fetchone()
        if past and here in json.loads(past[0]):
            return "drive_newer"
        ahead = c.execute("SELECT 1 FROM event_log WHERE hash=?", (head_of(db),)).fetchone()
    finally:
        c.close()
    if there is None:  # saved by a version that kept no states: the record alone must do
        return "device_newer" if known else "drive_newer" if ahead else "diverged"
    return "diverged"


def safe_folder_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9 _-]+", "", name).strip() or "world"
    return cleaned[:60]


def rotate(folder: Path, keep: int) -> None:
    kids = sorted(p for p in folder.iterdir() if p.is_dir() and re.fullmatch(r"auto-\d{8}T\d{6}Z", p.name))
    for old in kids[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
