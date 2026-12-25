"""Verified downloads. Only addresses named in the catalogue are ever contacted (D-45)."""

from __future__ import annotations

import hashlib
import os
import shutil
import threading
import time
from collections.abc import Callable
from pathlib import Path

import httpx

from cortexa.core.errors import Unavailable

AGENT = {"User-Agent": "Cortexa/1.0 (personal use)"}
Progress = Callable[[float], None]


def client(timeout: float = 30) -> httpx.Client:
    return httpx.Client(headers=AGENT, timeout=timeout, follow_redirects=True, http2=False)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, target: Path, *, expected: str | None = None, progress: Progress = lambda _: None, patience: float = 60,
          attempts: int = 5) -> str:
    """Download to `target`, resuming after interruptions. Returns the SHA-256."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    problem: Exception | None = None
    if not expected:  # without a known fingerprint, a piece from another day could belong to another edition
        part.unlink(missing_ok=True)
    edition = ""
    with client(patience) as c:
        for attempt in range(attempts):
            have = part.stat().st_size if part.exists() else 0
            try:
                headers = {"Range": f"bytes={have}-"} if have else {}
                if have and edition:
                    headers["If-Range"] = edition
                with c.stream("GET", url, headers=headers) as r:
                    if r.status_code == 416:  # the part file is complete or stale
                        part.unlink()
                        continue
                    r.raise_for_status()
                    tag = r.headers.get("etag", "")
                    edition = tag if tag.startswith('"') else ""
                    resumed = r.status_code == 206
                    total = int(r.headers.get("content-length") or 0) + (have if resumed else 0)
                    done = have if resumed else 0
                    with part.open("ab" if resumed else "wb") as f:
                        for chunk in r.iter_bytes(1 << 18):
                            f.write(chunk)
                            done += len(chunk)
                            if total:
                                progress(min(1.0, done / total))
                got = sha256(part)
                if expected and got != expected:
                    part.unlink()
                    raise Unavailable("The downloaded file does not match its published fingerprint.")
                os.replace(part, target)
                return got
            except (httpx.HTTPError, Unavailable) as e:
                problem = e
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (403, 404, 410):
                    break
                time.sleep(min(8, 2**attempt))
    raise Unavailable(f"Could not download {target.name}: {problem}")


def free(folder: Path) -> int:
    """Bytes still free on the disk of a folder."""
    return shutil.disk_usage(folder).free


def forget(target: Path) -> int:
    """Delete a file fetched by `large`, finished or not. Returns the bytes that become free."""
    size = 0
    for f in (target, target.with_name(target.name + ".part"), target.with_name(target.name + ".note")):
        if f.exists():
            size += f.stat().st_size
            f.unlink()
    return size


def large(url: str, target: Path, size: int, stop: threading.Event, step: Callable[[int], None], attempts: int = 40) -> bool:
    """Fetch a file of many gigabytes, over days if need be: what has arrived is used again as long as the server still has the same edition.
    Returns False when it was stopped."""
    part, note = (target.with_name(target.name + x) for x in (".part", ".note"))
    problem: Exception | None = None
    failed = 0
    with client(30) as c:
        while failed < attempts:
            if stop.is_set():
                return False
            have = part.stat().st_size if part.exists() else 0
            try:
                if have < size:
                    edition = note.read_text() if note.exists() and have else ""
                    with c.stream("GET", url, headers={"Range": f"bytes={have}-", **({"If-Range": edition} if edition else {})}) as r:
                        r.raise_for_status()
                        if r.status_code != 206 or not r.headers.get("content-range", "").startswith(f"bytes {have}-"):
                            have = 0  # another edition than the one begun, or a server that only sends all of it
                        whole = r.headers.get("content-range", "").rpartition("/")[2] if r.status_code == 206 else r.headers.get("content-length", "")
                        if whole.isdigit() and int(whole) < size:
                            raise Unavailable("The provider's file is not the one Cortexa knows.")
                        tag = r.headers.get("etag", "")
                        note.write_text(tag if tag.startswith('"') else r.headers.get("last-modified", ""))
                        with part.open("r+b" if have else "wb") as f:
                            f.seek(have)
                            for chunk in r.iter_bytes(1 << 20):
                                f.write(chunk)
                                have += len(chunk)
                                failed = 0
                                step(have)
                                if stop.is_set():
                                    return False
                                if have >= size:
                                    break
                if part.stat().st_size >= size:
                    os.replace(part, target)
                    note.unlink(missing_ok=True)
                    return True
            except (httpx.HTTPError, Unavailable) as e:
                problem, failed = e, failed + 1
                if isinstance(e, Unavailable):
                    forget(target)
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (403, 404, 410):
                    break
                stop.wait(min(20, 1.5**failed))
    raise Unavailable(f"{target.name} could not be fetched: {problem}")
