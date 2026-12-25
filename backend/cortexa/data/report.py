"""The report on speed and space, as plain text that the owner can send (gate G1)."""

from __future__ import annotations

import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cortexa import __version__

USED = "device-use.json"
MOST = 6


def used(logs: Path, report: dict[str, Any]) -> None:
    """Keeps the last few sessions; the same session replaces its earlier entry."""
    f = logs / USED
    rows = _read(f, [])
    report = {**report, "version": __version__, "at": datetime.now(UTC).isoformat(timespec="minutes")}
    if rows and rows[-1].get("pictures", 0) < report.get("pictures", 0) and rows[-1].get("place_session") == report.get("place_session") and rows[-1].get("version") == __version__:
        rows.pop()
    f.write_text(json.dumps([*rows, report][-MOST:]))


def _read(f: Path, other: Any) -> Any:
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return other


def _memory() -> dict[str, int]:
    out = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":")
            if k in ("MemTotal", "MemAvailable"):
                out[k] = int(v.split()[0]) // 1024
    return out


def _processor() -> str:
    try:
        return next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name"))
    except (OSError, StopIteration):
        return "unknown"


def _size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink()) if p.exists() else 0


def _picture(r: dict[str, Any]) -> str:
    typical, slow = float(r.get("frame_ms_median") or 0), float(r.get("frame_ms_p95") or 0)
    rate = f", {1000 / typical:.0f} pictures a second" if typical else ""
    return f"typical {typical:.0f} ms{rate}; slow {slow:.0f} ms; quality {r.get('quality')}, step {r.get('pace')}; drawn {r.get('drawn')}; at {r.get('place')}"


def text(root: Path) -> str:
    disk, memory = shutil.disk_usage(root if root.exists() else root.parent), _memory()
    logs = root / "logs"
    measured, sessions = _read(logs / "device-report.json", None), _read(logs / USED, [])
    out = [f"Cortexa {__version__}, speed report of {datetime.now(UTC):%d %B %Y, %H:%M} UTC",
           f"Processor: {_processor()}, {os.cpu_count()} cores", f"Memory: {memory.get('MemTotal', 0):,} MB, {memory.get('MemAvailable', 0):,} MB free",
           f"Disk: {disk.free / 1e9:.1f} of {disk.total / 1e9:.1f} GB free"]
    kept = sum(f.stat().st_size for f in (root / "db").glob("cache-index.sqlite*"))
    parts = {"maps and positions": _size(root / "datasets"), "close-up pictures": kept, "your world and results": _size(root / "db") - kept + _size(root / "assets") + _size(root / "runs"), "safety copies": _size(root / "backups")}
    out.append("Cortexa keeps: " + ", ".join(f"{k} {v / 1e6:,.0f} MB" for k, v in parts.items()))
    known = measured or (sessions[-1] if sessions else None)
    if known:
        out += [f"Graphics: {known.get('renderer')}", f"Screen: {known.get('screen')}"]
    if measured:
        out.append(f"Measured for four seconds (version {measured.get('version')}): {_picture(measured)}")
    out += [f"Moving the view, {s.get('at', '')[:16]} (version {s.get('version')}, {s.get('pictures')} pictures): {_picture(s)}" for s in sessions[-3:]]
    if not measured and not sessions:
        out.append("Speed: nothing measured yet. Open Cortexa, move the view with the mouse for about a minute, and ask again.")
    return "\n".join(out)
