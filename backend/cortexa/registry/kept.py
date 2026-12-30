"""What of the owner's work is kept, and whether an update has kept all of it (D-132).

Reads any world, also one made by an older version, without changing it.
"""

from __future__ import annotations

import contextlib
import shutil
import sqlite3
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from cortexa.core.worlds import WORLDS

# the name shown, the table, and which of its rows are the owner's
KINDS = (
    ("Projects", "project", "1"),
    ("Sites", "site", "state='held'"),
    ("Structures standing", "installation", "state='standing'"),
    ("Designs and rockets of your own", "asset", "origin!='hangar'"),
    ("Flights, tests and other results", "experiment", "1"),
    ("Inventions", "invention", "1"),
    ("Machines of the laboratory", "machine", "1"),
    ("Rockets, landers, ships and suits you completed", "completion", "1"),
    ("Programmes", "programme", "1"),
    ("Steps of programmes", "programme_step", "1"),
    ("Operations", "operation", "1"),
    ("Expeditions", "expedition", "1"),
    ("Investigations", "inquiry", "1"),
    ("Talks with the second mind", "talk", "1"),
    ("Notes", "note", "1"),
)


@contextlib.contextmanager
def _open(database: Path, resting: bool = False) -> Iterator[sqlite3.Connection]:
    """`resting`: a copy that nobody writes to; it is read without leaving working files beside it."""
    still = "&immutable=1" if resting and not Path(f"{database}-wal").exists() else ""
    c = sqlite3.connect(f"file:{database}?mode=ro{still}", uri=True, timeout=5)
    try:
        yield c
    finally:
        c.close()


def _things(c: Any) -> dict[str, set[str]]:
    there = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return {name: {r[0] for r in c.execute(f"SELECT id FROM {table} WHERE {mine}")} for name, table, mine in KINDS if table in there}


def places(c: Any) -> list[dict[str, Any]]:
    """Every site the owner holds, also in projects that are put away; sites on worlds that no longer exist here are marked."""
    rows = c.execute("""SELECT s.id, s.name, s.body, s.latitude, s.longitude, s.claimed_at, p.id AS project_id, p.name AS project, p.status
                        FROM site s JOIN project p ON p.id=s.project_id WHERE s.state='held' ORDER BY s.claimed_at""")
    names = [d[0] for d in rows.description]
    held = [dict(zip(names, r, strict=True)) for r in rows]
    return [{**s, "away": s["status"] == "archived", "gone": s["body"] not in WORLDS} for s in held]


def counted(c: Any) -> list[dict[str, Any]]:
    return [{"name": k, "count": len(v)} for k, v in _things(c).items()]


def compare(before: Path, after: Path) -> dict[str, Any]:
    """Looks for every single thing of the earlier world in the later one."""
    with _open(before, resting=True) as a, _open(after) as b:
        old, new = _things(a), _things(b)
    lost = {k: len(v - new.get(k, set())) for k, v in old.items() if v - new.get(k, set())}
    return {"ok": not lost, "lost": lost, "checked": sum(len(v) for v in old.values()), "sites": len(old.get("Sites", ()))}


def rehearse(before: Path) -> dict[str, Any]:
    """Would this version keep all of it? Tried on a copy, so the world itself is not touched."""
    from cortexa.registry.db import Database

    with tempfile.TemporaryDirectory(dir=before.parent) as t:
        copy = Path(t) / "try.sqlite"
        for end in ("", "-wal"):
            f = Path(f"{before}{end}")
            if f.exists():
                shutil.copyfile(f, f"{copy}{end}")
        Database(copy).close()
        return compare(before, copy)


def text(database: Path) -> str:
    """For the command `cortexa work`."""
    if not database.exists():
        return f"There is no world yet at {database.parent.parent}."
    with _open(database) as c:
        out = [f"Your work, kept in {database.parent.parent}"]
        out += [f"  {x['count']:>6}  {x['name']}" for x in counted(c) if x["count"]]
        held = places(c)
    out.append("Your sites:" if held else "You hold no site.")
    for s in held:
        note = "on a world that is no longer part of Cortexa" if s["gone"] else "put away; bring it back under Settings, Projects" if s["away"] else ""
        out.append(f"  {s['name']} ({s['body'].capitalize()}, {s['latitude']:.4f}, {s['longitude']:.4f}), claimed on {s['claimed_at'][:10]}, project {s['project']}" + (f"; {note}" if note else ""))
    return "\n".join(out)
