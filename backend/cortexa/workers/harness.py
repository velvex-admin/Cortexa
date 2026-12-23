"""What every worker shares: read the job, report progress, leave an answer.

Workers never open the database (D-07).
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any


class Job:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.outputs = folder / "outputs"
        spec = json.loads((folder / "job.json").read_text())
        self.inputs: dict[str, Any] = spec["inputs"]
        self._events = (folder / "events.jsonl").open("a")

    def progress(self, fraction: float, message: str) -> None:
        self._write(progress=round(fraction, 4), message=message)

    def warn(self, message: str) -> None:
        self._write(warning=message)

    def _write(self, **data: Any) -> None:
        self._events.write(json.dumps(data) + "\n")
        self._events.flush()

    def answer(self, ok: bool, message: str = "", **data: Any) -> None:
        tmp = self.folder / "result.json.part"
        tmp.write_text(json.dumps({"ok": ok, "message": message, **data}))
        os.replace(tmp, self.folder / "result.json")


class Refused(Exception):
    """The worker ran properly and its honest answer is 'no', with a class (blueprint 12.4)."""

    def __init__(self, outcome: str, message: str, **data: Any) -> None:
        super().__init__(message)
        self.outcome, self.message, self.data = outcome, message, data


def main(work: Callable[[Job], dict[str, Any]]) -> None:
    job = Job(Path(sys.argv[1]))
    try:
        data = work(job)
        job.answer(True, **data)
    except Refused as r:
        job.answer(False, r.message, outcome=r.outcome, **r.data)
        sys.exit(3)
    except Exception as e:
        traceback.print_exc()
        job.answer(False, f"{type(e).__name__}: {e}", outcome="unclassified_failure")
        sys.exit(1)
