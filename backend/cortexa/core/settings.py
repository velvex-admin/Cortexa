"""Where things live. User data is never inside the program folder (blueprint 9.2)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PORT = 8777
PROGRAM_ROOT = Path(__file__).resolve().parents[3]

NETWORK_FILESYSTEMS = {"9p", "nfs", "nfs4", "cifs", "smb3", "fuse.sshfs", "fuse.gcsfuse", "fuse.rclone", "virtiofs"}


def default_data_root() -> Path:
    return Path(os.environ.get("CORTEXA_DATA") or Path.home() / "CortexaData")


def filesystem_type(path: Path) -> str:
    """The file-system type holding `path`, from /proc/mounts (empty if unknown)."""
    p = path.resolve()
    while not p.exists() and p != p.parent:
        p = p.parent
    best, kind = -1, ""
    try:
        for line in Path("/proc/mounts").read_text().splitlines():
            _, mount, fstype, *_ = line.split()
            mount = mount.replace("\\040", " ")
            if (p == Path(mount) or Path(mount) in p.parents) and len(mount) > best:
                best, kind = len(mount), fstype
    except OSError:
        return ""
    return kind


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def db(self) -> Path:
        return self.root / "db" / "cortexa.sqlite"

    @property
    def cache_index(self) -> Path:
        return self.root / "db" / "cache-index.sqlite"

    @property
    def blobs(self) -> Path:
        return self.root / "assets" / "blobs" / "sha256"

    @property
    def runs(self) -> Path:
        return self.root / "runs"

    @property
    def datasets(self) -> Path:
        custom = self.load_config().get("datasets_dir")
        return Path(custom) if custom else self.root / "datasets"

    @property
    def tiles(self) -> Path:
        return self.root / "cache" / "tiles"

    @property
    def horizons(self) -> Path:
        return self.root / "cache" / "horizons"

    @property
    def backups(self) -> Path:
        return self.root / "backups"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    @property
    def config_file(self) -> Path:
        return self.root / "config.json"

    def load_config(self) -> dict[str, Any]:
        try:
            return json.loads(self.config_file.read_text())
        except (OSError, ValueError):
            return {}

    def save_config(self, **changes: Any) -> dict[str, Any]:
        cfg = {**self.load_config(), **changes}
        tmp = self.config_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, indent=2))
        tmp.replace(self.config_file)
        return cfg

    def create(self) -> None:
        for p in (self.db.parent, self.blobs, self.runs, self.tiles, self.backups, self.logs):
            p.mkdir(parents=True, exist_ok=True)
        self.datasets.mkdir(parents=True, exist_ok=True)
        # The owner's home folder is itself a Git repository. This one file makes
        # Git ignore the whole data folder without touching that repository.
        guard = self.root / ".gitignore"
        if not guard.exists():
            guard.write_text("# keeps Cortexa's data out of any Git repository around it\n*\n")

    def refuse_unsafe_location(self) -> None:
        kind = filesystem_type(self.root)
        if kind in NETWORK_FILESYSTEMS:
            raise RuntimeError(
                f"Cortexa's live data cannot be kept on a shared or external drive ({kind}); "
                "it could be damaged. Keep it on the Linux disk and use a saved world on the drive instead."
            )
