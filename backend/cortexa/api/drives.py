"""A saved world on a portable drive (D-56). The live database never runs from the drive."""

from __future__ import annotations

import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cortexa.core.errors import Conflict, CortexaError
from cortexa.core.settings import Paths
from cortexa.registry import backup

if TYPE_CHECKING:
    from cortexa.api.services import Services

SHARED = Path("/mnt/chromeos")
FOLDER = "Cortexa World"
PENDING = "open-next.json"


def places() -> list[Path]:
    """Folders ChromeOS has shared with Linux: removable drives, My files, Google Drive."""
    extra = os.environ.get("CORTEXA_DRIVES")
    if extra:
        return [Path(p) for p in extra.split(":") if Path(p).is_dir()]
    out = [p for p in sorted((SHARED / "removable").glob("*")) if p.is_dir()]
    out += [p for p in (SHARED / "MyFiles", SHARED / "GoogleDrive" / "MyDrive") if p.is_dir()]
    out += [p for p in sorted(Path("/media").glob("*/*")) if p.is_dir()]
    return out


class Drives:
    def __init__(self, s: Services) -> None:
        self.s = s

    def look(self) -> dict[str, Any]:
        used = self.s.paths.load_config().get("drive_world")
        out = []
        for p in places():
            folder = p / FOLDER
            m = backup.read_manifest(folder)
            try:
                free = shutil.disk_usage(p).free
                writable = os.access(p, os.W_OK)
            except OSError:
                continue
            out.append({"path": str(folder), "name": p.name, "free": free, "writable": writable, "world": m,
                        "relation": backup.relation(self.s.db, folder) if m else "none", "in_use": str(folder) == used})
        return {"drives": out, "in_use": used, "in_use_present": bool(used and Path(used).parent.exists())}

    def _check(self, path: str) -> Path:
        folder = Path(path)
        if folder.name != FOLDER or folder.parent not in places():
            raise CortexaError("That drive is not there. Plug it in, then share it with Linux in the Files app.")
        return folder

    def save(self, path: str, replace: bool) -> dict[str, Any]:
        folder = self._check(path)
        rel = backup.relation(self.s.db, folder)
        if rel in ("drive_newer", "diverged", "other") and not replace:
            text = {"drive_newer": "The world on the drive is further along than this one.",
                    "diverged": "This world and the one on the drive have each moved on separately.",
                    "other": "The drive holds a different world."}[rel]
            raise Conflict(text + " Saving would replace it.", relation=rel)
        if rel in ("drive_newer", "diverged", "other"):  # never throw a world away: set it aside first
            aside = folder.with_name(f"{FOLDER} set aside {datetime.now(UTC).strftime('%Y-%m-%d %H%M%S')}")
            folder.rename(aside)
        m = backup.save(self.s.db, self.s.paths.blobs, folder)
        self.s.paths.save_config(drive_world=str(folder))
        return {**m, "relation": "same"}

    def forget(self) -> dict[str, Any]:
        self.s.paths.save_config(drive_world=None)
        return self.look()

    def open(self, path: str, replace: bool) -> dict[str, Any]:
        """Switch this computer to the world on the drive. Takes effect as Cortexa restarts itself."""
        folder = self._check(path)
        rel = backup.relation(self.s.db, folder)
        if rel == "none":
            raise CortexaError("There is no saved world on that drive.")
        if rel in ("device_newer", "diverged", "other") and not replace:
            raise Conflict("The world on this computer has things the drive does not. It will be kept as a safety copy.", relation=rel)
        check = backup.verify(folder)
        if not check["ok"]:
            raise CortexaError(check["reason"])
        (self.s.paths.root / PENDING).write_text(json.dumps({"from": str(folder)}))
        self.s.restart()
        return {"restarting": True}


def apply_pending(root: Path) -> str | None:
    """Before the database is opened: swap in the world chosen last time, keeping the old one."""
    note = root / PENDING
    if not note.exists():
        return None
    source = Path(json.loads(note.read_text())["from"])
    note.unlink()
    paths = Paths(root)
    aside = paths.backups / f"set-aside-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    aside.mkdir(parents=True)
    moved = []
    for p in [*paths.db.parent.glob("cortexa.sqlite*")]:
        p.rename(aside / p.name)
        moved.append(p)
    try:
        backup.restore(source, paths)
    except Exception as e:
        for p in paths.db.parent.glob("cortexa.sqlite*"):
            p.unlink()
        for p in moved:
            (aside / p.name).rename(p)
        return f"The world on the drive could not be opened: {e}"
    paths.save_config(drive_world=str(source))
    return None
