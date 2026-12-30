"""Runs a language model as a program of its own, reachable only from this computer, and gives its memory back when nobody talks (D-131)."""

from __future__ import annotations

import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import httpx

from cortexa.core.errors import CortexaError, Unavailable

WORDS = 12288  # tokens that it can keep in mind
IDLE = 600.0  # seconds after which its memory is given back
STARTS = 240.0


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def memory_mb() -> int:
    """MB that programs can still use."""
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0


class Engine:
    """One model at a time. `program`: the folder of the package that runs it."""

    def __init__(self, program: Path, log: Path) -> None:
        self.program, self.log = program, log
        self._lock = threading.RLock()
        self._running: subprocess.Popen[bytes] | None = None
        self._model: Path | None = None
        self._key, self._port, self._used = "", 0, 0.0

    @property
    def running(self) -> bool:
        return self._running is not None and self._running.poll() is None

    def start(self, model: Path, needs_mb: int) -> None:
        with self._lock:
            if self.running and self._model == model:
                return
            self.stop()
            if not self.program.exists():
                raise Unavailable("The program that runs the language model is not installed.")
            if memory_mb() < needs_mb:
                raise Unavailable(f"The language model needs about {needs_mb / 1000:.1f} GB of free memory; {memory_mb() / 1000:.1f} GB are free. Close other programs, or wait until calculations are done.")
            self._key, self._port = secrets.token_urlsafe(24), _free_port()
            out = self.log.open("wb")
            hands = os.cpu_count() or 4
            self._running = subprocess.Popen([sys.executable, str(Path(__file__).with_name("runner.py")), str(self.program), str(model), str(self._port), str(WORDS), str(hands - 1 if hands > 4 else hands), str(os.getpid())],
                                             stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env={"PATH": os.environ.get("PATH", ""), "HOME": str(self.log.parent), "CORTEXA_TALK_KEY": self._key}, start_new_session=True)
            out.close()
            self._model, self._used = model, time.monotonic()
        end = time.monotonic() + STARTS
        while time.monotonic() < end:
            if not self.running:
                raise CortexaError("The language model stopped while it was starting. Its last words stand in the log: " + str(self.log))
            try:
                if httpx.get(f"http://127.0.0.1:{self._port}/health", timeout=2).status_code == 200:
                    self._used = time.monotonic()
                    return
            except httpx.HTTPError:
                pass
            self._used = time.monotonic()  # starting is use: `rest` must not take it away meanwhile
            time.sleep(0.4)
        self.stop()
        raise CortexaError("The language model did not start in time.")

    def ask(self, messages: list[dict[str, str]], *, schema: dict[str, Any] | None = None, grammar: str = "", most: int = 700) -> str:
        """One answer. `schema` or `grammar`: the only forms in which it can write at all."""
        self._used = time.monotonic()
        body: dict[str, Any] = {"messages": messages, "max_tokens": most, "temperature": 0.0, "seed": 1, "cache_prompt": True, "chat_template_kwargs": {"enable_thinking": False}}
        if schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "step", "schema": schema}}
        if grammar:
            body |= {"grammar": grammar, "dry_multiplier": 0.6, "dry_allowed_length": 5}  # it must not say the same again and again
        try:
            r = httpx.post(f"http://127.0.0.1:{self._port}/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {self._key}"}, timeout=900)
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise CortexaError(f"The language model gave no answer: {e}") from e
        self._used = time.monotonic()
        return str(r.json()["choices"][0]["message"]["content"] or "")

    def rest(self) -> None:
        """Called now and then: gives the memory back when nobody has talked for a while."""
        if self.running and time.monotonic() - self._used > IDLE:
            self.stop()

    def stop(self) -> None:
        with self._lock:
            p, self._running, self._model = self._running, None, None
            if p and p.poll() is None:
                p.terminate()
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill()
