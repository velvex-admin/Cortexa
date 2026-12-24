"""The kernel set: which files, where from, and proof of exactly what is installed (D-16)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from cortexa.core.ids import now_iso
from cortexa.core.jsonio import digest
from cortexa.data import catalogue, downloads

Report = Callable[[float, str], None]


def folder(datasets: Path) -> Path:
    return datasets / "kernels"


def wanted(optional: bool = True) -> list[dict[str, Any]]:
    return sorted((e for e in catalogue.of_kind("kernel") if optional or not e.get("optional")),
                  key=lambda e: e["order"])


def install(datasets: Path, *, optional: bool = True, report: Report = lambda *_: None) -> None:
    out = folder(datasets)
    out.mkdir(parents=True, exist_ok=True)
    todo = [e for e in wanted(optional) if not (out / e["file"]).exists()]
    total = sum(e["bytes"] for e in todo) or 1
    done = 0.0
    for e in todo:
        share, base = e["bytes"] / total, done

        def step(f: float, base: float = base, share: float = share, title: str = e["title"]) -> None:
            report(base + f * share, title)

        target = out / e["file"]
        sha = downloads.fetch(e["url"], target, expected=e["sha256"], progress=step)
        catalogue.note_installed(datasets, e["id"], file=e["file"], sha256=sha, bytes=target.stat().st_size,
                                 retrieved_at=now_iso())
        done += share
        report(done, e["title"])


def present(datasets: Path) -> list[Path]:
    return [folder(datasets) / e["file"] for e in wanted() if (folder(datasets) / e["file"]).exists()]


def missing_core(datasets: Path) -> list[str]:
    return [e["file"] for e in wanted(optional=False) if not (folder(datasets) / e["file"]).exists()]


# What was found on the last look at each file: size, time of change, fingerprint. Reading 150 MB takes a moment, so a file
# is read again only when the disk says that it has changed.
_seen: dict[Path, tuple[int, int, str]] = {}


def fingerprint(file: Path) -> str:
    """Of the bytes that are on the disk now, not of what was once written there."""
    s = file.stat()
    if (known := _seen.get(file)) and known[:2] == (s.st_size, s.st_mtime_ns):
        return known[2]
    sha = downloads.sha256(file)
    _seen[file] = (s.st_size, s.st_mtime_ns, sha)
    return sha


def touched(datasets: Path) -> bool:
    """Has any file changed since it was last read?"""
    return any((_seen.get(p) or (0, 0))[:2] != (p.stat().st_size, p.stat().st_mtime_ns) for p in present(datasets))


def set_damaged_aside(datasets: Path) -> list[str]:
    """Files whose content is not what the catalogue demands are renamed, never used and never deleted."""
    out = []
    for e in wanted():
        p = folder(datasets) / e["file"]
        if p.exists() and fingerprint(p) != e["sha256"]:
            p.replace(p.with_name(p.name + ".broken"))
            out.append(e["title"])
    return out


def manifest_hash(datasets: Path) -> str:
    return digest([[p.name, fingerprint(p)] for p in present(datasets)])
