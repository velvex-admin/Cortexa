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
        if e.get("excerpt"):
            sha = _excerpt(e, target, step)
        else:
            sha = downloads.fetch(e["url"], target, expected=e.get("sha256"), progress=step)
        catalogue.note_installed(datasets, e["id"], file=e["file"], sha256=sha, bytes=target.stat().st_size,
                                 retrieved_at=now_iso())
        done += share
        report(done, e["title"])


def _excerpt(e: dict[str, Any], target: Path, step: Callable[[float], None]) -> str:
    """Cut a span of years for named bodies out of a large kernel, fetching only that part."""
    from jplephem.daf import DAF
    from jplephem.excerpter import write_excerpt
    from jplephem.spk import SPK

    recipe, got = e["excerpt"], 0

    def count(n: int) -> None:
        nonlocal got
        got += n
        step(min(0.99, got / e["bytes"]))

    part = target.with_name(target.name + ".part")
    with downloads.RangeFile(e["url"], progress=count) as remote:
        spk = SPK(DAF(remote))
        bodies = set(recipe["bodies"])
        keep = [s for s, seg in zip(spk.daf.summaries(), spk.segments, strict=True) if seg.target in bodies]
        with part.open("w+b") as f:
            write_excerpt(spk, f, recipe["start_jd"], recipe["end_jd"], keep)
            # CSPICE reads whole 1024-byte records; the excerpt tool leaves the last one short
            f.seek(0, 2)
            f.write(b"\0" * (-f.tell() % 1024))
        _true_coverage(part)
    part.replace(target)
    return downloads.sha256(target)


def _true_coverage(file: Path) -> None:
    """Make every segment claim only the dates its own numbers cover.

    The excerpt tool stamps the requested span on all segments, even one that really ends in 2022. The NASA
    library then reads past its end and returns nonsense for Pluto and Saturn's moons (found 23 December 2026).
    """
    import struct

    with file.open("r+b") as f:
        head = f.read(1024)
        nd, ni = struct.unpack("<ii", head[8:16])
        step, record = nd + (ni + 1) // 2, struct.unpack("<i", head[76:80])[0]
        while record:
            base = (record - 1) * 1024
            f.seek(base)
            following, _, count = struct.unpack("<ddd", f.read(24))
            for i in range(int(count)):
                at = base + 24 + i * step * 8
                f.seek(at)
                raw = f.read(step * 8)
                start, end = struct.unpack("<dd", raw[:16])
                last = struct.unpack(f"<{ni}i", raw[nd * 8:nd * 8 + ni * 4])[-1]
                f.seek((last - 4) * 8)
                first, each, _, n = struct.unpack("<dddd", f.read(32))
                f.seek(at)
                f.write(struct.pack("<dd", max(start, first), min(end, first + each * n)))
            record = int(following)


def present(datasets: Path) -> list[Path]:
    return [folder(datasets) / e["file"] for e in wanted() if (folder(datasets) / e["file"]).exists()]


def missing_core(datasets: Path) -> list[str]:
    return [e["file"] for e in wanted(optional=False) if not (folder(datasets) / e["file"]).exists()]


def manifest_hash(datasets: Path) -> str:
    known = catalogue.installed(datasets)
    return digest([[e["file"], known.get(e["id"], {}).get("sha256", "unrecorded")] for e in wanted()
                   if (folder(datasets) / e["file"]).exists()])
