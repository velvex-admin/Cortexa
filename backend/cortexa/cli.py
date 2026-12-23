"""The commands behind the launcher: start, stop, open, install data, backup, self-test, doctor."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from cortexa import __version__
from cortexa.core.errors import CortexaError
from cortexa.core.settings import PORT, PROGRAM_ROOT, default_data_root


def _alive(port: int) -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/api/health", timeout=1.5) as r:
            return b"Cortexa" in r.read()
    except (urllib.error.URLError, OSError):
        return False


def start(open_window: bool = True) -> int:
    root, port = default_data_root(), int(os.environ.get("CORTEXA_PORT", PORT))
    root.mkdir(parents=True, exist_ok=True)
    if not _alive(port):
        log = (root / "logs")
        log.mkdir(exist_ok=True)
        out = (log / "server.log").open("ab")
        p = subprocess.Popen([sys.executable, "-m", "cortexa.api.app"], stdout=out, stderr=out, stdin=subprocess.DEVNULL,
                             start_new_session=True, cwd=PROGRAM_ROOT,
                             env={**os.environ, "MALLOC_ARENA_MAX": "2"})  # many threads would otherwise each hoard memory
        (root / "server.pid").write_text(str(p.pid))
        for _ in range(240):
            if _alive(port):
                break
            if p.poll() is not None:
                print("Cortexa could not start. The reason is at the end of", log / "server.log", file=sys.stderr)
                return 1
            time.sleep(0.25)
    url = (root / "launch.url").read_text().strip()
    if open_window:
        for tool in ("garcon-url-handler", "xdg-open"):
            try:
                subprocess.Popen([tool, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                break
            except FileNotFoundError:
                continue
        else:
            print("Open this address in the browser:\n ", url)
    else:
        print(url)
    return 0


def stop() -> int:
    root, port = default_data_root(), int(os.environ.get("CORTEXA_PORT", PORT))
    f = root / "server.pid"
    if not _alive(port) or not f.exists():
        print("Cortexa is not running.")
        return 0
    pid = int(f.read_text())
    try:
        if "cortexa" not in Path(f"/proc/{pid}/cmdline").read_text():
            raise ProcessLookupError
        os.kill(pid, signal.SIGTERM)
    except (OSError, ProcessLookupError):
        print("The running copy could not be found.")
        return 1
    print("Saving a safety copy and closing.")
    for _ in range(160):
        if not _alive(port):
            print("Cortexa is closed.")
            return 0
        time.sleep(0.25)
    print("It is still closing. Try again in a minute.")
    return 1


def install_data() -> int:
    from cortexa.api.services import Services

    if _alive(int(os.environ.get("CORTEXA_PORT", PORT))):
        print("Cortexa is running and will fetch what is missing itself.")
        return 0
    s = Services(default_data_root())
    width = 20

    def tell(share: float, text: str) -> None:
        n = int(share * width)
        print(f"\r  [{'#' * n}{'.' * (width - n)}] {share * 100:3.0f}%  {text[:68]:<68}", end="", flush=True)

    try:
        s.setup.run_blocking(tell)
        print(f"\r  [{'#' * width}] 100%  {'Everything is here.':<68}")
        return 0
    except CortexaError as e:
        print("\n  Some parts did not arrive:", e.message)
        print("  Cortexa will still open and fetch them later.")
        return 0
    finally:
        s.kernel.close()
        s.remote.close()
        s.db.close()


def back_up() -> int:
    from cortexa.core.settings import Paths
    from cortexa.registry import backup
    from cortexa.registry.db import Database

    paths = Paths(default_data_root())
    db = Database(paths.db)
    m = backup.save(db, paths.blobs, paths.backups / "latest")
    db.close()
    print(f"Saved a copy of {m['files']} files ({m['bytes'] / 1e6:.0f} MB) in {paths.backups / 'latest'}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="cortexa", description="Your solar system.")
    p.add_argument("command", nargs="?", default="start",
                   choices=("start", "serve", "url", "stop", "install-data", "backup", "selftest", "version"))
    a = p.parse_args()
    match a.command:
        case "start":
            return start()
        case "url":
            return start(open_window=False)
        case "serve":
            from cortexa.api.app import serve

            serve()
            return 0
        case "stop":
            return stop()
        case "install-data":
            return install_data()
        case "backup":
            return back_up()
        case "selftest":
            from cortexa.selftest import run

            return run()
    print("Cortexa", __version__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
