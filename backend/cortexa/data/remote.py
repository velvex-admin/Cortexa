"""Polite access to the data providers: few requests at once per host, retries, reused connections."""

from __future__ import annotations

import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import httpx

from cortexa.core.errors import Unavailable
from cortexa.data.downloads import AGENT

PER_HOST = 10  # about what one browser window showing the same maps would use
ROOMY = {"s3.amazonaws.com": 24, "elevation-tiles-prod.s3.amazonaws.com": 24}  # storage built for many readers


class Missing(Exception):
    """The provider answered: there is nothing here."""


class Remote:
    def __init__(self) -> None:
        self._client = httpx.Client(headers=AGENT, timeout=httpx.Timeout(20, connect=8), follow_redirects=True,
                                    limits=httpx.Limits(max_connections=64, max_keepalive_connections=40))
        self._pool = ThreadPoolExecutor(12, thread_name_prefix="ranges")
        self._gates: dict[str, threading.Semaphore] = {}
        self._lock = threading.Lock()
        self.offline_until = 0.0
        self.enabled = True

    def _gate(self, url: str) -> threading.Semaphore:
        host = urlsplit(url).netloc
        with self._lock:
            return self._gates.setdefault(host, threading.Semaphore(ROOMY.get(host, PER_HOST)))

    @property
    def online(self) -> bool:
        return self.enabled and time.monotonic() >= self.offline_until

    def get(self, url: str, headers: dict[str, str] | None = None, attempts: int = 4) -> httpx.Response:
        if not self.online:
            raise Unavailable("Working offline.")
        problem: Exception | None = None
        for attempt in range(attempts):
            try:
                with self._gate(url):
                    r = self._client.get(url, headers=headers)
                if r.status_code in (400, 404, 410, 416):
                    raise Missing
                r.raise_for_status()
                return r
            except httpx.HTTPError as e:
                problem = e
                time.sleep(0.25 * 2**attempt)
        if isinstance(problem, httpx.ConnectError):
            self.offline_until = time.monotonic() + 5  # do not pile up hopeless requests
        raise Unavailable("That map could not be reached just now.")

    def ranges(self, url: str, spans: list[tuple[int, int]]) -> list[bytes]:
        """Several byte ranges of one large file in as few requests as possible."""
        out: dict[int, bytes] = {}

        def fetch(part: list[tuple[int, int]]) -> None:
            r = self.get(url, {"Range": "bytes=" + ",".join(f"{a}-{a + n - 1}" for a, n in part)})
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
        list(self._pool.map(fetch, [spans[i:i + 24] for i in range(0, len(spans), 24)]))
        return [_cut(out, a, n) for a, n in spans]

    def close(self) -> None:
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
