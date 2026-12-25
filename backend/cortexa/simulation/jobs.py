"""The job supervisor (D-07): every heavy task is its own process, described by a folder.

    runs/<id>/job.json      what to do (never changed)
             events.jsonl   progress and warnings written by the worker
             stdout.log, stderr.log
             outputs/       files the worker made
             result.json    the worker's answer
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import signal
import sys
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cortexa.core import machine
from cortexa.core.bus import Bus
from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.registry.db import Database

LOG_LIMIT = 8 * 1024 * 1024  # a worker that floods its output is stopped here
GRACE = 3.0
log = logging.getLogger(__name__)
ACTIVE = ("queued", "starting", "running")

Finish = Callable[[str, str, dict[str, Any] | None, Path], None]


@dataclass(slots=True)
class Kind:
    """How to run one sort of job and what to do with its answer."""

    command: list[str]
    timeout: float = 600
    needs_mb: int = 300
    environment: dict[str, str] = field(default_factory=dict)
    finish: Finish | None = None


@dataclass(slots=True)
class _Running:
    task: asyncio.Task[None]
    process: asyncio.subprocess.Process | None = None
    cancelled: bool = False


def available_mb() -> int:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 1 << 20


def python_worker(module: str) -> list[str]:
    return [sys.executable, "-m", f"cortexa.workers.{module}"]


class Supervisor:
    def __init__(self, db: Database, runs: Path, bus: Bus) -> None:
        self.db, self.runs, self.bus = db, runs, bus
        self.kinds: dict[str, Kind] = {}
        self._running: dict[str, _Running] = {}
        self.at_once = machine.tasks()
        self._gate = asyncio.Semaphore(self.at_once)  # one heavy job at a time on a small computer, several on a larger one
        self._loop: asyncio.AbstractEventLoop | None = None

    def register(self, name: str, kind: Kind) -> None:
        self.kinds[name] = kind

    def recover(self) -> list[str]:
        """After a crash: anything marked as running has gone. File it as a lost attempt; retry nothing."""
        with self.db.begin() as tx:
            rows = tx.rows("job", state=list(ACTIVE))
            for r in rows:
                tx.update("job", r["id"], state="lost", finished_at=now_iso(),
                          message="Cortexa stopped while this was running.")
        for r in rows:
            folder = self.runs / r["id"]
            if (kind := self.kinds.get(r["kind"])) and (folder / "job.json").exists():
                try:
                    self._finish(kind, r["id"], "lost", None, folder)
                except Exception:  # a record that cannot be written must not keep Cortexa from starting
                    log.exception("The lost job %s could not be filed", r["id"])
        return [r["id"] for r in rows]

    @property
    def busy(self) -> bool:
        return bool(self._running)

    def attach(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def submit(self, kind: str, title: str, inputs: dict[str, Any], *, project_id: str | None = None,
               files: dict[str, bytes] | None = None) -> str:
        """Callable from any thread."""
        if kind not in self.kinds:
            raise CortexaError("That kind of job is not available.")
        id = new_id()
        folder = self.runs / id
        (folder / "outputs").mkdir(parents=True)
        for name, content in (files or {}).items():
            (folder / name).write_bytes(content)
        spec = {"id": id, "kind": kind, "title": title, "inputs": inputs, "created_at": now_iso()}
        (folder / "job.json").write_text(json.dumps(spec, indent=2, allow_nan=False))
        (folder / "job.json").chmod(0o444)
        with self.db.begin() as tx:
            tx.insert("job", id=id, kind=kind, title=title, project_id=project_id, state="queued",
                      created_at=now_iso(), message="Waiting")
        self._tell(id)
        assert self._loop is not None, "the supervisor is not running"
        self._loop.call_soon_threadsafe(self._launch, id)
        return id

    def _launch(self, id: str) -> None:
        assert self._loop is not None
        self._running[id] = _Running(self._loop.create_task(self._run(id)))

    def _tell(self, id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            row = tx.need("job", id)
        self.bus.publish("job", job=row)
        return row

    def _set(self, id: str, **values: Any) -> None:
        with self.db.begin() as tx:
            tx.update("job", id, **values)
        self._tell(id)

    async def _run(self, id: str) -> None:
        run = self._running[id]
        try:
            async with self._gate:
                if run.cancelled:
                    self._set(id, state="cancelled", finished_at=now_iso(), message="Cancelled")
                    return
                await self._execute(id, run)
        except Exception as e:  # the supervisor itself must survive anything
            self._set(id, state="failed", finished_at=now_iso(), message=f"Could not run: {e}")
        finally:
            self._running.pop(id, None)

    async def _execute(self, id: str, run: _Running) -> None:
        with self.db.begin() as tx:
            job = tx.need("job", id)
        kind, folder = self.kinds[job["kind"]], self.runs / id
        while (free := available_mb()) < kind.needs_mb and any(r.process for i, r in self._running.items() if i != id) and not run.cancelled:
            await asyncio.sleep(1)  # others run beside this one: what they need becomes free when they end
        if free < kind.needs_mb:
            self._set(id, state="failed", finished_at=now_iso(),
                      message=f"Not enough free memory: about {kind.needs_mb} MB is needed and {free} MB is free.")
            self._finish(kind, id, "refused", None, folder)
            return
        self._set(id, state="starting", started_at=now_iso(), message="Starting")
        env = {
            **os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2]), "PYTHONUNBUFFERED": "1",
            "OMP_NUM_THREADS": str(max(1, (machine.processors() - 1) // (2 if self.at_once > 1 else 1))), **kind.environment,
        }
        with (folder / "stdout.log").open("wb") as out, (folder / "stderr.log").open("wb") as err:
            run.process = await asyncio.create_subprocess_exec(
                *kind.command, str(folder), stdout=out, stderr=err, stdin=asyncio.subprocess.DEVNULL,
                cwd=folder, env=env, start_new_session=True, preexec_fn=lambda: os.nice(10),
            )
            self._set(id, state="running", pid=run.process.pid, message="Running")
            reason = await self._watch(id, run, kind, folder)
        code = run.process.returncode
        result = None
        with contextlib.suppress(OSError, ValueError):
            result = json.loads((folder / "result.json").read_text())
        state, message = _judge(reason, code, result, folder)
        self._finish(kind, id, state, result, folder)
        self._set(id, state=state, exit_code=code, finished_at=now_iso(), message=message,
                  progress=1.0 if state == "succeeded" else self._progress(id))

    def _finish(self, kind: Kind, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        if kind.finish:
            kind.finish(id, state, result, folder)

    def _progress(self, id: str) -> float:
        with self.db.begin() as tx:
            return tx.need("job", id)["progress"]

    async def _watch(self, id: str, run: _Running, kind: Kind, folder: Path) -> str | None:
        """Follow the worker until it ends. Returns why it was stopped, if it was."""
        assert run.process is not None
        started, offset, shown = time.monotonic(), 0, 0.0
        waiter = asyncio.create_task(run.process.wait())
        reason = None
        while not waiter.done():
            await asyncio.wait({waiter}, timeout=0.2)
            offset, news = _read_events(folder / "events.jsonl", offset)
            if news and time.monotonic() - shown > 0.1:
                shown = time.monotonic()
                last = news[-1]
                self._set(id, progress=float(last.get("progress") or 0), message=str(last.get("message") or "Running"))
            if reason is None:
                if run.cancelled:
                    reason = "cancelled"
                elif time.monotonic() - started > kind.timeout:
                    reason = "timed_out"
                elif any((folder / f).stat().st_size > LOG_LIMIT for f in ("stdout.log", "stderr.log")):
                    reason = "flooded"
                if reason:
                    await self._stop(run.process)
        return reason

    @staticmethod
    async def _stop(process: asyncio.subprocess.Process) -> None:
        """Ask politely, wait, then end the whole process tree."""
        for sig, wait in ((signal.SIGTERM, GRACE), (signal.SIGKILL, GRACE)):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, sig)
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(process.wait(), wait)
                break
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)

    def cancel(self, id: str) -> None:
        if run := self._running.get(id):
            run.cancelled = True

    async def wait(self, id: str) -> dict[str, Any]:
        while True:
            if run := self._running.get(id):
                await asyncio.shield(run.task)
            with self.db.begin() as tx:
                job = tx.need("job", id)
            if job["state"] not in ACTIVE:
                return job
            await asyncio.sleep(0.02)  # accepted, but its turn on the loop has not come yet

    async def close(self) -> None:
        for run in list(self._running.values()):
            run.cancelled = True
        tasks: list[Awaitable[None]] = [r.task for r in self._running.values()]
        await asyncio.gather(*tasks, return_exceptions=True)


def _read_events(path: Path, offset: int) -> tuple[int, list[dict[str, Any]]]:
    try:
        with path.open("rb") as f:
            f.seek(offset)
            data = f.read(1 << 20)
    except OSError:
        return offset, []
    end = data.rfind(b"\n") + 1
    out = []
    for line in data[:end].splitlines():
        with contextlib.suppress(ValueError):
            out.append(json.loads(line))
    return offset + end, out


def _judge(reason: str | None, code: int | None, result: dict[str, Any] | None, folder: Path) -> tuple[str, str]:
    if reason == "cancelled":
        return "cancelled", "Cancelled"
    if reason == "timed_out":
        return "timed_out", "Took too long and was stopped"
    if reason == "flooded":
        return "failed", "Stopped: it was writing endless output"
    if result and result.get("ok") and code == 0:
        return "succeeded", str(result.get("message") or "Done")
    if result and result.get("message"):
        return "failed", str(result["message"])
    if code is not None and code < 0:
        return "failed", f"It crashed ({signal.Signals(-code).name})"
    return "failed", f"It stopped without an answer (code {code})"
