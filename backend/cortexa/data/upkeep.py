"""Are the data files still what was installed, and which files does nothing use any more?

Files of maps and terrain are made here from public services, so nobody publishes a fingerprint for them; the one taken when they
were installed is the reference. Nothing is ever cleared without the owner asking for it.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from cortexa.data import catalogue, downloads
from cortexa.data.heights import Heights
from cortexa.data.maps import Maps

KEPT_COPIES = 3  # copies of the database made before an update
KEPT_DAYS = 30  # working files of flights and tests; their results are filed separately


def examine(datasets: Path) -> dict[str, Any]:
    """Read every installed data file again and compare it with its fingerprint."""
    known = catalogue.entries()
    checked, wrong = 0, []
    for id, note in catalogue.installed(datasets).items():
        file, sha = note.get("file", ""), note.get("sha256")
        if id not in known or not sha or file.startswith("skins/"):  # of materials only the source's own fingerprint is known
            continue
        p = datasets / (file if "/" in file else f"kernels/{file}")
        if not p.exists():
            continue
        checked += 1
        if downloads.sha256(p) != sha:
            p.replace(p.with_name(p.name + ".broken"))  # never used, never deleted; the setup fetches it again
            wrong.append(" ".join(filter(None, (known[id].get("body", "").capitalize(), known[id]["title"]))))
    return {"checked": checked, "damaged": wrong}


def leftovers(datasets: Path, maps: Maps, heights: Heights) -> list[Path]:
    """Data files of earlier versions that this version does not read."""
    of = catalogue.of_kind
    used = {maps.pack(e["id"]).path for e in of("imagery")} | {heights.local_path(e) for e in of("terrain") if e.get("local")}
    used |= {datasets / "kernels" / e["file"] for e in of("kernel")}
    skins = {e["id"] for e in of("skin")}
    out = [f for folder in ("maps", "terrain", "kernels") for f in sorted((datasets / folder).glob("*")) if f.is_file() and f not in used
           and f.suffix != ".part"]
    return out + [f for d in sorted((datasets / "skins").glob("*")) if d.is_dir() and d.name not in skins for f in sorted(d.rglob("*")) if f.is_file()]


def old_copies(backups: Path) -> list[Path]:
    return sorted(backups.glob("before-*.sqlite"), key=lambda f: f.stat().st_mtime)[:-KEPT_COPIES]


def old_workings(runs: Path, going: set[str]) -> list[Path]:
    """Folders of flights and tests that ended long ago. Their records and results are in the owner's world, not here."""
    limit = time.time() - KEPT_DAYS * 86400
    return [d for d in sorted(runs.glob("*")) if d.is_dir() and d.name not in going and d.stat().st_mtime < limit]
