"""The owner's work through closing, updates and other projects (D-132)."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cortexa import cli
from cortexa.api.app import create_app
from cortexa.registry import kept

PAD = {"body": "earth", "latitude": 28.6084, "longitude": -80.6043}


def opened(root: Path):
    app = create_app(root, 8777)
    c = TestClient(app, base_url="http://localhost:8777")
    c.__enter__()
    c.get(f"/?key={app.state.services.launch_key}", follow_redirects=False)
    return c


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("CORTEXA_COMPARE", "0")
    monkeypatch.setenv("CORTEXA_SEEDS", "1")
    have = os.environ.get("CORTEXA_TEST_DATA")
    if not have:
        pytest.skip("needs CORTEXA_TEST_DATA")
    (tmp_path / "datasets").symlink_to(Path(have) / "datasets")
    return tmp_path


def claim(c, name="Pad 39A"):
    project = c.get("/api/state").json()["active_project"]
    r = c.post("/api/sites", json={"project_id": project, "name": name, **PAD})
    assert r.status_code == 200, r.text
    return r.json(), project


def as_if_from(root: Path, version: str) -> None:
    f = root / "config.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "program": version}))


def test_a_claim_is_there_after_an_update_and_the_owner_is_told(root):
    c = opened(root)
    site, _ = claim(c)
    assert c.get("/api/state").json()["update_check"] is None
    c.__exit__(None, None, None)
    as_if_from(root, "3.5.0")
    c = opened(root)
    u = c.get("/api/state").json()["update_check"]
    assert u["ok"] and u["sites"] == 1 and u["before"] == "3.5.0" and not u["told"] and (root / "backups" / u["copy"]).exists()
    assert [s["id"] for s in c.get("/api/holdings").json()["places"]] == [site["id"]]
    c.post("/api/kept/told")
    assert c.get("/api/state").json()["update_check"]["told"]
    c.__exit__(None, None, None)
    c = opened(root)  # the same version again: nothing new is told
    assert c.get("/api/state").json()["update_check"]["told"]
    c.__exit__(None, None, None)


def test_a_site_of_a_project_put_away_is_still_named(root):
    c = opened(root)
    site, project = claim(c)
    c.patch(f"/api/projects/{project}", json={"status": "archived"})
    h = c.get("/api/holdings").json()
    assert not h["places"] and [s["id"] for s in h["away"]] == [site["id"]]
    assert [(s["name"], s["away"]) for s in c.get("/api/kept").json()["places"]] == [("Pad 39A", True)]
    c.patch(f"/api/projects/{project}", json={"status": "active"})
    h = c.get("/api/holdings").json()
    assert [s["id"] for s in h["places"]] == [site["id"]] and not h["away"]
    c.__exit__(None, None, None)


def test_a_loss_is_found_and_the_command_says_so(root, monkeypatch, capsys):
    c = opened(root)
    claim(c)
    c.__exit__(None, None, None)
    live, copy = root / "db" / "cortexa.sqlite", root / "earlier" / "cortexa.sqlite"
    copy.parent.mkdir()
    shutil.copyfile(live, copy)
    monkeypatch.setenv("CORTEXA_DATA", str(root))
    assert cli.work() == 0 and "Pad 39A (Earth, 28.6084, -80.6043)" in capsys.readouterr().out
    was = copy.read_bytes()
    assert cli.work(str(copy)) == 0 and "among them 1 site." in capsys.readouterr().out
    assert copy.read_bytes() == was and [p.name for p in copy.parent.iterdir()] == ["cortexa.sqlite"]
    d = sqlite3.connect(live)
    d.execute("DROP TRIGGER site_no_delete")
    d.execute("DELETE FROM site")
    d.commit()
    d.close()
    found = kept.compare(copy, live)
    assert not found["ok"] and found["lost"] == {"Sites": 1}
