"""A pretend solver that can succeed, fail, hang, crash or flood, to test the supervisor (A16)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from typing import Any

from cortexa.workers.harness import Job, Refused, main


def work(job: Job) -> dict[str, Any]:
    mode = job.inputs.get("mode", "succeed")
    match mode:
        case "succeed":
            for i in range(5):
                job.progress((i + 1) / 5, f"Step {i + 1} of 5")
                time.sleep(job.inputs.get("pause", 0.02))
            (job.outputs / "answer.txt").write_text("42")
            return {"message": "Done", "metrics": {"answer": 42}}
        case "broken_input":
            raise Refused("invalid_input", "The model definition is incomplete.")
        case "diverge":
            raise Refused("not_converged", "The solver did not converge.")
        case "raise":
            raise RuntimeError("a fault in the worker")
        case "crash":
            os.kill(os.getpid(), signal.SIGSEGV)
        case "hang":
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
            time.sleep(600)
        case "flood":
            while True:
                sys.stdout.write("x" * 65536)
    raise ValueError(mode)


if __name__ == "__main__":
    main(work)
