"""Talks to the geometry worker. A crash or a hang costs one operation, never the program."""

from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from cortexa.core.errors import CortexaError, Unavailable


class GeometryClient:
    def __init__(self, log_dir: Path) -> None:
        self._lock = threading.Lock()
        self._process: subprocess.Popen[bytes] | None = None
        self._log_dir = log_dir
        self._buffer = b""
        self.stamp: dict[str, Any] = {}
        self.used = time.monotonic()

    def rest(self, idle: float) -> bool:
        """Give the worker's memory back when nothing was shaped for a while. It returns in about two seconds."""
        if not self.warm or time.monotonic() - self.used < idle or not self._lock.acquire(blocking=False):
            return False
        try:
            self.close()
            return True
        finally:
            self._lock.release()

    @property
    def warm(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def warm_up(self) -> None:
        threading.Thread(target=self._quiet_start, daemon=True).start()

    def _quiet_start(self) -> None:
        try:
            with self._lock:
                self._ensure()
        except CortexaError:
            pass

    def _ensure(self) -> None:
        if self.warm:
            return
        env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2])}
        self._log_dir.mkdir(parents=True, exist_ok=True)
        with (self._log_dir / "geometry.log").open("ab") as log:
            self._process = subprocess.Popen(
                [sys.executable, "-m", "cortexa.workers.cad"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=log, env=env, start_new_session=True)
        self._buffer = b""
        self.used = time.monotonic()
        hello = self._read(120)
        self.stamp = hello["stamp"]

    def _read(self, timeout: float) -> dict[str, Any]:
        assert self._process and self._process.stdout
        fd, end = self._process.stdout.fileno(), time.monotonic() + timeout
        while b"\n" not in self._buffer:
            left = end - time.monotonic()
            ready = left > 0 and select.select([fd], [], [], left)[0]
            chunk = os.read(fd, 65536) if ready else b""
            if not chunk:
                self.close()
                if ready:
                    raise CortexaError("The shape builder crashed on this one. Nothing was lost; try a different size.")
                raise CortexaError("That shape took too long to work out and was stopped.")
            self._buffer += chunk
        line, self._buffer = self._buffer.split(b"\n", 1)
        return json.loads(line)

    def call(self, op: str, *, timeout: float = 60, **request: Any) -> tuple[dict[str, Any], dict[str, bytes]]:
        """Returns the answer and every file the worker produced."""
        out = Path(tempfile.mkdtemp(prefix="cortexa-geometry-"))
        try:
            with self._lock:
                self._ensure()
                assert self._process and self._process.stdin
                try:
                    self._process.stdin.write(json.dumps({"op": op, "out": str(out), **request}).encode() + b"\n")
                    self._process.stdin.flush()
                except OSError as e:
                    self.close()
                    raise Unavailable("The shape builder stopped; try again.") from e
                answer = self._read(timeout)
            if not answer["ok"]:
                raise CortexaError(answer["message"])
            return answer, {p.name: p.read_bytes() for p in out.iterdir()}
        finally:
            self.used = time.monotonic()
            shutil.rmtree(out, ignore_errors=True)

    def close(self) -> None:
        if self._process:
            self._process.kill()
            self._process.wait()
            for pipe in (self._process.stdin, self._process.stdout):
                if pipe:
                    pipe.close()
            self._process = None
