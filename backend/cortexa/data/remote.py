"""Polite access to the data providers: few requests at once per host, retries, reused connections."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from cortexa.core.errors import CortexaError, Unavailable
from cortexa.data.downloads import AGENT

PER_HOST = 10  # about what one browser window showing the same maps would use
ROOMY = {"s3.amazonaws.com": 24, "elevation-tiles-prod.s3.amazonaws.com": 24, "asc-pds-services.s3.us-west-2.amazonaws.com": 40,
         "pds.mcp.nasa.gov": 3}  # storage built for many readers, and one server that asks for few requests


class Missing(CortexaError):
    """The provider answered: there is nothing here."""

    def __init__(self, message: str = "The provider has nothing at that address.") -> None:
        super().__init__(message)


@dataclass(frozen=True)
class Answer:
    status_code: int
    headers: httpx.Headers
    content: bytes

    def json(self) -> Any:
        return json.loads(self.content)


class Remote:
    def __init__(self, whole: Path | None = None) -> None:
        self.whole = whole  # files that the owner had fetched whole: read here instead of at the provider's
        self._client = httpx.Client(headers=AGENT, timeout=httpx.Timeout(20, connect=8), follow_redirects=True,
                                    limits=httpx.Limits(max_connections=64, max_keepalive_connections=40))
        self._pool = ThreadPoolExecutor(12, thread_name_prefix="ranges")
        self._singles = ThreadPoolExecutor(40, thread_name_prefix="rows")
        self._gates: dict[str, threading.Semaphore] = {}
        self._lock = threading.Lock()
        self._stumbles: dict[str, int] = {}
        self._resting: dict[str, float] = {}
        self.offline_until = 0.0
        self.enabled = True

    def _gate(self, url: str) -> threading.Semaphore:
        host = urlsplit(url).netloc
        with self._lock:
            return self._gates.setdefault(host, threading.Semaphore(ROOMY.get(host, PER_HOST)))

    @property
    def online(self) -> bool:
        return self.enabled and time.monotonic() >= self.offline_until

    def get(self, url: str, headers: dict[str, str] | None = None, attempts: int = 3, seconds: float = 14.0) -> Answer:
        """Fetch a whole answer, or give up after `seconds` in all, however slowly the provider drips."""
        if not self.online:
            raise Unavailable("Working offline.")
        host, until = urlsplit(url).netloc, time.monotonic() + seconds
        if time.monotonic() < self._resting.get(host, 0):
            raise Unavailable("That provider is not answering just now.")
        problem: Exception | None = None
        patience = 0.0
        for attempt in range(attempts):
            if attempt:
                time.sleep(min(max(0.25 * 2**attempt, patience), max(0.0, until - time.monotonic())))
            left = until - time.monotonic()
            if left < 0.5:
                break
            gate = self._gate(url)
            if not gate.acquire(timeout=left):
                break
            try:
                answer = self._once(url, headers, until)
                self._stumbles[host] = 0
                return answer
            except httpx.HTTPError as e:
                problem = e
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code == 429:  # it asks for patience
                    wait = e.response.headers.get("retry-after", "")
                    patience = float(wait) if wait.isdigit() else 1.5 * (attempt + 1)
            finally:
                gate.release()
        self._stumbles[host] = self._stumbles.get(host, 0) + 1
        if self._stumbles[host] >= 6:  # leave a struggling provider alone for a moment, and answer from coarser data
            self._resting[host] = time.monotonic() + 10
            self._stumbles[host] = 3
        if isinstance(problem, httpx.ConnectError):
            self.offline_until = time.monotonic() + 5  # do not pile up hopeless requests
        raise Unavailable("That map could not be reached just now.")

    def _once(self, url: str, headers: dict[str, str] | None, until: float) -> Answer:
        left = max(0.5, until - time.monotonic())
        with self._client.stream("GET", url, headers=headers, timeout=httpx.Timeout(min(20.0, max(left * 0.6, 0.5)), connect=min(6.0, left))) as r:
            if r.status_code in (400, 404, 410, 416):
                raise Missing
            r.raise_for_status()
            parts = []
            for piece in r.iter_bytes():
                parts.append(piece)
                if time.monotonic() > until:
                    raise httpx.ReadTimeout("too slow", request=r.request)
            return Answer(r.status_code, r.headers, b"".join(parts))

    def here(self, url: str) -> Path | None:
        """The file itself, if it lies whole on this computer."""
        f = self.whole / url.rsplit("/", 1)[1] if self.whole else None
        return f if f and f.exists() else None

    @staticmethod
    def _parts(f: Path, spans: list[tuple[int, int]]) -> list[bytes]:
        with f.open("rb") as x:
            out = [os.pread(x.fileno(), n, a) for a, n in spans]
        if any(len(b) != n for b, (_, n) in zip(out, spans, strict=True)):
            raise Unavailable("A map file on this computer is cut short. Fetch it again under Settings, This computer.")
        return out

    def ranges(self, url: str, spans: list[tuple[int, int]]) -> list[bytes]:
        """Several byte ranges of one large file in as few requests as possible."""
        if f := self.here(url):
            return self._parts(f, spans)
        out: dict[int, bytes] = {}

        def fetch(part: list[tuple[int, int]]) -> None:
            r = self.get(url, {"Range": "bytes=" + ",".join(f"{a}-{a + n - 1}" for a, n in part)}, seconds=30)
            if r.status_code != 206:
                raise Unavailable("This server cannot send parts of a file.")
            kind = r.headers.get("content-type", "")
            if kind.startswith("multipart/byteranges"):
                for start, data in _multipart(r.content):
                    out[start] = data
            else:
                m = re.match(r"bytes (\d+)-", r.headers["content-range"])
                assert m
                out[int(m[1])] = r.content

        # the server spends its time per range, so a few smaller requests side by side are quicker
        list(self._pool.map(fetch, [spans[i:i + 12] for i in range(0, len(spans), 12)]))
        return [_cut(out, a, n) for a, n in spans]

    def singles(self, url: str, spans: list[tuple[int, int]]) -> list[bytes]:
        """The same, one range in each request: some storage refuses several at once and would send the whole file."""
        if f := self.here(url):
            return self._parts(f, spans)
        def one(span: tuple[int, int]) -> bytes:
            a, n = span
            r = self.get(url, {"Range": f"bytes={a}-{a + n - 1}"}, attempts=6, seconds=40)
            if r.status_code != 206 or len(r.content) != n:
                raise Unavailable("This server cannot send parts of a file.")
            return r.content

        return list(self._singles.map(one, spans))

    def close(self) -> None:
        self._singles.shutdown(wait=False, cancel_futures=True)
        self._pool.shutdown(wait=False, cancel_futures=True)
        self._client.close()


_PART = re.compile(rb"Content-Range:\s*bytes (\d+)-(\d+)/\S+\r\n(?:[^\r\n]+\r\n)*\r\n", re.I)


def _multipart(body: bytes) -> list[tuple[int, bytes]]:
    out, at = [], 0
    while m := _PART.search(body, at):
        a, b = int(m[1]), int(m[2])
        end = m.end() + b - a + 1
        out.append((a, body[m.end():end]))
        at = end
    return out


def _cut(parts: dict[int, bytes], start: int, size: int) -> bytes:
    if (d := parts.get(start)) is not None and len(d) >= size:
        return d[:size]
    for a, d in parts.items():  # a server may merge neighbouring ranges
        if a <= start and start + size <= a + len(d):
            return d[start - a:start - a + size]
    raise Unavailable("The server left out part of the data.")
