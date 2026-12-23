"""Verified downloads. Only addresses named in the catalogue are ever contacted (D-45)."""

from __future__ import annotations

import hashlib
import os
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


class RangeFile:
    """Reads parts of a large remote file; quietly retries a dropped connection."""

    def __init__(self, url: str, progress: Callable[[int], None] = lambda _: None, block: int = 4 << 20) -> None:
        self.url, self.offset, self.block, self.progress = url, 0, block, progress
        self._client = client(60)
        self._start, self._data = 0, b""

    def seek(self, offset: int, whence: int = 0) -> None:
        if whence:
            raise ValueError("only absolute positions are supported")
        self.offset = offset

    def _get(self, start: int, size: int) -> bytes:
        for attempt in range(6):
            try:
                r = self._client.get(self.url, headers={"Range": f"bytes={start}-{start + size - 1}"})
                if r.status_code == 206:
                    self.progress(len(r.content))
                    return r.content
                r.raise_for_status()
                raise Unavailable("The server does not support partial downloads.")
            except httpx.HTTPError:
                time.sleep(min(8, 2**attempt))
        raise Unavailable("The connection kept dropping.")

    def read(self, size: int) -> bytes:
        out = bytearray()
        while size:
            at = self.offset - self._start
            if 0 <= at < len(self._data):
                piece = self._data[at:at + size]
            else:
                # small reads are index records; large ones stream block by block
                self._start, self._data = self.offset, self._get(self.offset, self.block if size > 65536 else 65536)
                piece = self._data[:size]
            if not piece:
                raise EOFError
            out += piece
            self.offset += len(piece)
            size -= len(piece)
        return bytes(out)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> RangeFile:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
