"""The portable drive, with two real servers standing in for two computers (A28, D-56)."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

BACKEND = Path(__file__).resolve().parents[2] / "backend"


class Computer:
    def __init__(self, root: Path, drives: Path) -> None:
        self.root = root
        root.mkdir()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        env = {**os.environ, "PYTHONPATH": str(BACKEND), "CORTEXA_DATA": str(root), "CORTEXA_PORT": str(self.port), "CORTEXA_DRIVES": str(drives),
               "CORTEXA_SEEDS": "0", "CORTEXA_COMPARE": "0"}
        self.process = subprocess.Popen([sys.executable, "-m", "cortexa.api.app"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.enter()

    def enter(self) -> None:
        for _ in range(120):
            try:
                if httpx.get(f"http://127.0.0.1:{self.port}/api/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.1)
        self.http = httpx.Client(base_url=f"http://127.0.0.1:{self.port}", timeout=20, follow_redirects=True)
        self.http.get((self.root / "launch.url").read_text().strip().replace("localhost", "127.0.0.1"))

    def get(self, path: str):
        return self.http.get("/api" + path)

    def post(self, url: str, **body):
        return self.http.post("/api" + url, json=body, headers={"origin": f"http://127.0.0.1:{self.port}"})

    def names(self) -> set[str]:
        return {p["name"] for p in self.get("/projects").json()}

    def drive(self) -> dict:
        return self.get("/drives").json()["drives"][0]

    def reopen(self) -> None:
        """Wait for the server to restart itself with the other world."""
        for _ in range(150):
            if not (self.root / "open-next.json").exists():
                break
            time.sleep(0.1)
        self.enter()

    def close(self) -> None:
        self.process.terminate()
        self.process.wait(30)


@pytest.fixture
def pair(tmp_path):
    drives = tmp_path / "usb"
    drives.mkdir()
    a, b = Computer(tmp_path / "a", drives), Computer(tmp_path / "b", drives)
    yield a, b, drives
    a.close()
    b.close()


def test_a_world_travels_and_nothing_is_lost(pair):
    a, b, drives = pair
    a.post("/projects", name="From the first computer")
    b.post("/projects", name="Only on the second")
    saved = a.post("/drives/save", path=a.drive()["path"])
    assert saved.status_code == 200, saved.text
    assert b.drive()["relation"] == "other"

    # the second computer has a world of its own: it must ask before setting it aside
    asked = b.post("/drives/open", path=b.drive()["path"])
    assert asked.status_code == 409 and asked.json()["relation"] == "other", asked.text
    assert b.post("/drives/open", path=b.drive()["path"], replace=True).json()["restarting"]
    b.reopen()
    assert b.names() == {"From the first computer"}
    assert b.drive()["relation"] == "same"
    aside = next((b.root / "backups").glob("set-aside-*"))
    assert (aside / "cortexa.sqlite").exists()

    # played on there, saved, and carried home
    b.post("/projects", name="Added on the second")
    assert b.drive()["relation"] == "device_newer"
    assert b.post("/drives/save", path=b.drive()["path"]).status_code == 200
    assert a.drive()["relation"] == "drive_newer"
    assert a.post("/drives/save", path=a.drive()["path"]).status_code == 409  # would overwrite the newer one
    a.post("/drives/open", path=a.drive()["path"])
    a.reopen()
    assert a.names() == {"From the first computer", "Added on the second"}

    # a damaged drive is refused and the present world stays
    db = next(drives.glob("*/world-*.sqlite"))
    raw = bytearray(db.read_bytes())
    raw[len(raw) // 2] ^= 0xFF
    db.write_bytes(raw)
    refused = a.post("/drives/open", path=a.drive()["path"], replace=True)
    assert refused.status_code >= 400, json.dumps(refused.json())
    assert a.names() == {"From the first computer", "Added on the second"}


def test_quiet_edits_count_and_never_vanish(pair):
    """A mission plan leaves no entry in the record, yet it must not be overwritten as if nothing had changed."""
    a, b, _ = pair
    p = a.post("/projects", name="Plans").json()
    m = a.post("/missions", project_id=p["id"], name="First").json()
    assert a.post("/drives/save", path=a.drive()["path"]).status_code == 200
    b.post("/drives/open", path=b.drive()["path"], replace=True)
    b.reopen()
    node = {"id": "n1", "kind": "cargo", "name": "Seeds", "site_id": None, "version_id": None, "x": 1, "y": 2}
    r = b.http.put(f"/api/missions/{m['id']}", json={"name": "First", "goal": "Grow something", "nodes": [node], "links": []}, headers={"origin": f"http://127.0.0.1:{b.port}"})
    assert r.status_code == 200, r.text
    assert b.drive()["relation"] == "device_newer"
    assert b.post("/drives/save", path=b.drive()["path"]).status_code == 200
    assert a.drive()["relation"] == "drive_newer"  # said "same" before
    a.http.put(f"/api/missions/{m['id']}", json={"name": "First", "goal": "Something else", "nodes": [], "links": []}, headers={"origin": f"http://127.0.0.1:{a.port}"})
    assert a.drive()["relation"] == "diverged"
    a.close()  # closing may not replace the other computer's work
    assert b.drive()["relation"] == "same"


def test_an_interrupted_opening_is_finished_or_undone(tmp_path):
    """Killed at every step, the next start holds one complete world, never an empty one."""
    from cortexa.api.drives import apply_pending
    from cortexa.core.settings import Paths
    from cortexa.registry import backup, projects
    from cortexa.registry.db import Database

    def world(root: Path, name: str) -> Paths:
        paths = Paths(root)
        paths.create()
        db = Database(paths.db)
        with db.begin() as tx:
            projects.create(tx, name, "")
        db.close()
        return paths

    def names(paths: Paths) -> list[str]:
        db = Database(paths.db)
        with db.begin() as tx:
            out = [p["name"] for p in tx.rows("project")]
        db.close()
        return out

    away = world(tmp_path / "away", "From the drive")
    db = Database(away.db)
    backup.save(db, away.blobs, tmp_path / "usb" / "Cortexa World")
    db.close()
    real, calls = os.replace, {"n": 0}

    class PowerCut(BaseException):
        pass

    for stop_at in range(1, 9):
        here = world(tmp_path / f"here{stop_at}", "Mine")
        note = here.root / "open-next.json"
        note.write_text(json.dumps({"from": str(tmp_path / "usb" / "Cortexa World")}))
        calls["n"] = 0

        def cut(a, b, stop_at=stop_at):
            calls["n"] += 1
            if calls["n"] == stop_at:
                raise PowerCut
            real(a, b)

        os.replace = cut
        try:
            apply_pending(here.root)
        except PowerCut:
            pass
        finally:
            os.replace = real
        assert apply_pending(here.root) is None
        assert names(here) == ["From the drive"], stop_at
        old = next((here.root / "backups").glob("set-aside-*"))
        assert (old / "cortexa.sqlite").exists(), stop_at
        assert not note.exists()

    # and when the drive is gone, the present world simply stays
    here = world(tmp_path / "stays", "Mine")
    (here.root / "open-next.json").write_text(json.dumps({"from": str(tmp_path / "nowhere")}))
    assert "kept its own" in apply_pending(here.root)
    assert names(here) == ["Mine"]


def test_two_clicks_on_the_icon_make_one_server(tmp_path):
    drives = tmp_path / "usb"
    drives.mkdir()
    a = Computer(tmp_path / "a", drives)
    key, pid = (a.root / "launch.url").read_text(), (a.root / "server.pid").read_text()
    env = {**os.environ, "PYTHONPATH": str(BACKEND), "CORTEXA_DATA": str(a.root), "CORTEXA_PORT": str(a.port), "CORTEXA_SEEDS": "0", "CORTEXA_COMPARE": "0"}
    again = subprocess.run([sys.executable, "-m", "cortexa.api.app"], env=env, capture_output=True, timeout=20)
    assert again.returncode == 75
    assert (a.root / "launch.url").read_text() == key and (a.root / "server.pid").read_text() == pid
    done = subprocess.run([sys.executable, "-m", "cortexa.cli", "stop"], env=env, capture_output=True, text=True, timeout=40)
    a.process.wait(1)  # it had really ended when `stop` said so
    assert "can be unplugged now" in done.stdout
    assert (a.root / "backups" / "latest" / "cortexa-world.json").exists()


def test_it_leaves_when_nobody_is_there(tmp_path, monkeypatch):
    """No window open and nothing running: the server saves a copy and ends by itself."""
    monkeypatch.setenv("CORTEXA_LEAVE_AFTER", "4")
    monkeypatch.setenv("CORTEXA_TICK", "0.5")
    drives = tmp_path / "usb"
    drives.mkdir()
    c = Computer(tmp_path / "a", drives)
    c.post("/projects", name="Left alone")
    with c.http.stream("GET", "/api/events") as window:  # an open window keeps it here
        lines = window.iter_lines()  # kept, because dropping it would close the window
        assert next(lines)
        time.sleep(6)
        assert c.process.poll() is None
    c.process.wait(15)
    assert c.process.returncode == 0
    assert (c.root / "backups" / "latest" / "cortexa-world.json").exists()
