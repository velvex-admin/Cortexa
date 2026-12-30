"""The commands behind the launcher: start, stop, open, install data, backup, self-test, doctor."""

from __future__ import annotations

import argparse
import contextlib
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


def _browsers(url: str) -> list[list[str]]:
    """How a window is opened: on a Chromebook, in the Linux part of Windows, on any other Linux."""
    with contextlib.suppress(OSError):
        if "microsoft" in Path("/proc/version").read_text().lower():
            return [["/mnt/c/Windows/System32/cmd.exe", "/c", "start", "", url], ["xdg-open", url]]
    return [["garcon-url-handler", url], ["xdg-open", url]]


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
        for _ in range(240):
            if _alive(port):
                break
            if p.poll() is not None and p.returncode != 75:  # 75: another click got there first, so wait for that one
                print("Cortexa could not start. The reason is at the end of", log / "server.log", file=sys.stderr)
                return 1
            time.sleep(0.25)
    url = (root / "launch.url").read_text().strip()
    if open_window:
        for order in _browsers(url):
            try:
                subprocess.Popen(order, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                break
            except FileNotFoundError:
                continue
        else:
            print("Open this address in the browser:\n ", url)
    else:
        print(url)
    return 0


def _running(root: Path) -> int | None:
    """The process that holds this world, if there is one."""
    try:
        pid = int((root / "server.pid").read_text())
        words = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    except (OSError, ValueError):
        return None
    return pid if b"cortexa.api.app" in words or b"serve" in words else None


def stop() -> int:
    root = default_data_root()
    pid = _running(root)
    if pid is None:
        print("Cortexa is not running.")
        return 0
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        print("The running copy could not be closed.")
        return 1
    print("Saving a safety copy and closing. This can take a few minutes with a slow drive.", flush=True)
    for i in range(2400):  # until it has really ended: only then is the last copy complete
        if _running(root) is None:
            print("Cortexa is closed. A portable drive can be unplugged now.")
            return 0
        if i and i % 120 == 0:
            print("  still saving", flush=True)
        time.sleep(0.25)
    print("It is still saving. Do not unplug a drive yet; run this again in a minute.")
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


def work(earlier: str | None = None) -> int:
    """Says what of the owner's work is kept. With an earlier copy: whether this version keeps all of it."""
    from cortexa.core.settings import Paths
    from cortexa.registry import kept

    if not earlier:
        print(kept.text(Paths(default_data_root()).db))
        return 0
    found = kept.rehearse(Path(earlier).expanduser())
    if found["ok"]:
        print(f"  All {found['checked']} things you made are kept, among them {found['sites']} {'site' if found['sites'] == 1 else 'sites'}.")
        return 0
    print("  Not everything was found again: " + ", ".join(f"{n} of {k.lower()}" for k, n in found["lost"].items()), file=sys.stderr)
    return 1


def repeat(name: str) -> int:
    """Calculates an exported file again and says what differs. Needs neither the server nor the owner's data."""
    from cortexa.astro.service import Astronomy
    from cortexa.core.settings import Paths
    from cortexa.evidence import repeat as again

    try:
        body = Path(name).expanduser().read_bytes()
        content = again.unpack(body)
        data = Paths(default_data_root()).datasets
        needs = any(r.get("kind") == "flight" for r in content["records"])
        astro = Astronomy(data) if needs else None
        print(f"{content.get('title', 'File')}\nMade with Cortexa {content.get('program', '?')}; this is Cortexa {__version__}.\n")
        found = again.everything(content, astro=astro)
    except OSError:
        print("This file could not be read:", name, file=sys.stderr)
        return 1
    except CortexaError as e:
        print(e.message, file=sys.stderr)
        return 1
    tried = [f for f in found if f["again"]]
    for f in found:
        r = f["again"]
        print(f"  {'not calculated' if r is None else 'the same      ' if r['same'] else 'DIFFERS       '}  {f['title']}" + (f"  ({r['compared']} figures)" if r else ""))
        for d in (r or {}).get("differing", [])[:10]:
            print(f"                    {d['point']}: {d['then']} in the file, {d['now']} here")
    print("\nWhat the result leaves out:")
    for x in content.get("limits", []):
        print("  -", x)
    good = bool(tried) and all(f["again"]["same"] for f in tried)
    print("\n" + ("Every figure came out the same." if good else "Some figures came out differently." if tried else "There was nothing to calculate in this file."))
    return 0 if good else 2


def main() -> int:
    p = argparse.ArgumentParser(prog="cortexa", description="Earth, the Moon and Mars on 31 December 2026.")
    p.add_argument("command", nargs="?", default="start",
                   choices=("start", "serve", "url", "stop", "install-data", "backup", "repeat", "report", "selftest", "version", "work"))
    p.add_argument("file", nargs="?", help="for repeat: the file that Cortexa has exported; for work: an earlier copy of the world to compare with")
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
        case "repeat":
            if not a.file:
                p.error("name the file: cortexa repeat FILE.zip")
            return repeat(a.file)
        case "report":
            from cortexa.data import report

            print(report.text(default_data_root()))
            return 0
        case "work":
            return work(a.file)
        case "selftest":
            from cortexa.selftest import run

            return run()
    print("Cortexa", __version__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
