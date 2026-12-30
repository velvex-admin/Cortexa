"""Runs one language model, reachable only from this computer. A program of its own: `runner.py <package folder> <model> <port> <words> <threads> <parent>` (D-131)."""

from __future__ import annotations

import os
import sys
import time


def main() -> None:
    folder, model, port, words, threads, parent = sys.argv[1], sys.argv[2], *(int(x) for x in sys.argv[3:7])
    if os.getppid() != parent:
        return
    sys.path.insert(0, folder)
    import xllamacpp

    p = xllamacpp.CommonParams()
    p.model.path, p.n_ctx, p.n_parallel = model, words, 1
    p.hostnames, p.port, p.api_keys = ["127.0.0.1"], port, [os.environ.pop("CORTEXA_TALK_KEY")]
    p.ui, p.offline, p.verbosity = False, True, 1
    p.cpuparams.n_threads = p.cpuparams_batch.n_threads = threads
    server = xllamacpp.Server(p)
    print("ready at", server.listening_address, flush=True)
    # it ends when Cortexa ends, however that happens. Not by the system's death signal: that one comes with the end of a single thread
    while os.getppid() == parent:
        time.sleep(2)


if __name__ == "__main__":
    main()
