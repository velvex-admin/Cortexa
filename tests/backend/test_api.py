"""The whole server from the outside, as the interface uses it."""

from __future__ import annotations

import time

import pytest
from conftest import needs_data

pytestmark = needs_data


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def wait(c, job):
    for _ in range(120):
        j = ok(c.get(f"/api/jobs/{job}"))
        if j["state"] not in ("queued", "running") and (j["experiment_id"] or j["state"] != "succeeded"):
            return j
        time.sleep(0.25)
    raise AssertionError("still running")


def test_strangers_are_turned_away(client):
    from fastapi.testclient import TestClient

    stranger = TestClient(client.app, base_url="http://localhost:8777")
    assert stranger.get("/api/state").status_code == 403
    assert stranger.get("/?key=wrong", follow_redirects=False).status_code == 403
    assert stranger.get("/api/health").status_code == 200
    assert client.get("/api/state", headers={"host": "evil.example"}).status_code == 403
    assert client.post("/api/projects", json={"name": "x"}, headers={"origin": "http://evil.example"}).status_code == 403
    r = client.get("/api/state")
    assert r.headers["cross-origin-embedder-policy"] == "require-corp" and "default-src 'self'" in r.headers["content-security-policy"]


def test_a_whole_evening(client):
    """Claim, build, move, launch, compare, plan, look back."""
    p = ok(client.post("/api/projects", json={"name": "Evening"}))
    et = ok(client.get("/api/time", params={"utc": "2026-12-25T15:00:00"}))["et"]
    s = ok(client.post("/api/sites", json={"project_id": p["id"], "name": "Base", "body": "moon", "latitude": 0.67, "longitude": 23.4}))
    pad = ok(client.post("/api/structures", json={"site_id": s["id"], "hangar_key": "landing-pad", "east": 0, "north": 0, "heading": 90}))
    assert pad["display"] and client.get(f"/api/files/{pad['display']}").content[:4] == b"glTF"
    moved = ok(client.patch(f"/api/structures/{pad['id']}", json={"east": 30, "north": -4, "heading": 10}))
    assert moved["east"] == 30
    lander = {"site_id": s["id"], "hangar_key": "cargo-lander", "et": et}
    one = wait(client, ok(client.post("/api/flights/launch", json={**lander, "payload_kg": 500}))["job_id"])
    two = wait(client, ok(client.post("/api/flights/launch", json={**lander, "payload_kg": 1500}))["job_id"])
    a, b = (ok(client.get(f"/api/tests/{j['experiment_id']}")) for j in (one, two))
    assert a["metrics"]["headline"]["margin"] > b["metrics"]["headline"]["margin"]
    diff = ok(client.get("/api/tests/compare", params={"ids": [a["id"], b["id"]]}))
    assert any("payload" in d["key"] for d in diff["inputs"])
    again = wait(client, ok(client.post(f"/api/tests/{a['id']}/again", json={}))["job_id"])
    assert ok(client.get(f"/api/tests/{again['experiment_id']}"))["metrics"]["headline"]["margin"] == a["metrics"]["headline"]["margin"]
    # a plan resting on that flight
    m = ok(client.post("/api/missions", json={"project_id": p["id"], "name": "Up"}))
    v = a["lock"]["vehicle"]["version_id"]
    plan = {"name": "Up", "nodes": [{"id": "n1", "kind": "vehicle", "name": "Lander", "version_id": v}, {"id": "n2", "kind": "site", "name": "Base", "site_id": s["id"]}],
            "links": [{"id": "l1", "source_id": "n1", "target_id": "n2", "kind": "launches_from"}]}
    done = ok(client.put(f"/api/missions/{m['id']}", json=plan))
    assert done["links"][0]["status"] in ("satisfied", "violated") and done["links"][0]["evidence_id"]
    kinds = [e["kind"] for e in ok(client.get("/api/chronicle"))]
    assert {"project.created", "site.claimed", "structure.installed", "flight.flown", "mission.created"} <= set(kinds)
    ok(client.put(f"/api/projects/{p['id']}/state", json={"state": {"pose": {"body": "moon"}}}))
    assert ok(client.post(f"/api/projects/{p['id']}/open"))["state"]["pose"]["body"] == "moon"


@pytest.mark.parametrize(("path", "body", "status"), [
    ("/api/sites", {"project_id": "nope", "name": "x", "body": "jupiter", "latitude": 0, "longitude": 0}, (400, 404, 422)),
    ("/api/sites", {"name": "x"}, (422,)), ("/api/flights/journey", {"project_id": "x", "origin": "earth", "target": "earth", "earliest_et": 0}, (200, 400, 404)),
    ("/api/shape", {"recipe": {"features": []}}, (400, 422))])
def test_mistakes_get_a_plain_answer(client, path, body, status):
    r = client.post(path, json=body)
    assert r.status_code in status
    if r.status_code != 200:
        assert len(r.json()["message"]) > 10 and "Traceback" not in r.text


def test_tiles_heights_and_streams(client):
    assert client.get("/api/tiles/mars/color/1/0/0").content[:2] == b"\xff\xd8"
    assert client.get("/api/tiles/earth/height/2/3/1").status_code == 200
    assert client.get("/api/tiles/earth/color/2/99/1").status_code == 404
    many = client.get("/api/tiles/moon/many", params={"want": "c.0.0.0,h.0.1.0,c.3.999.1,x.1.1.1"}).content
    assert len(many) > 5000
    assert client.get("/api/ephemeris", params={"start": 8e8, "end": 8e8 + 3600}).status_code == 200


def test_drives(client, tmp_path, monkeypatch):
    drive = tmp_path / "USB"
    drive.mkdir()
    monkeypatch.setenv("CORTEXA_DRIVES", str(drive))
    ok(client.post("/api/projects", json={"name": "Travels"}))
    d = ok(client.get("/api/drives"))["drives"][0]
    assert d["relation"] == "none"
    ok(client.post("/api/drives/save", json={"path": d["path"]}))
    assert ok(client.get("/api/drives"))["drives"][0]["relation"] == "same"
    assert client.post("/api/drives/save", json={"path": "/etc/Cortexa World"}).status_code == 400
    ok(client.post("/api/projects", json={"name": "More"}))
    r = client.post("/api/drives/open", json={"path": d["path"]})
    assert r.status_code == 409 and "safety copy" in r.json()["message"]


def test_a13_each_project_returns_to_where_it_was_left(client):
    ids = [client.post("/api/projects", json={"name": n}).json()["id"] for n in ("One", "Two")]
    states = [{"pose": {"body": "mars", "lat": 18.650000001, "lon": -133.8, "range": 1234.5}, "time": 8.5e8, "selection": {"type": "world", "id": "mars"}},
              {"pose": {"body": "moon", "lat": -89.45, "lon": 1e-9, "range": 60}, "time": -1.25, "selection": None}]
    for i, s in zip(ids, states, strict=True):
        assert client.put(f"/api/projects/{i}/state", json={"state": s}).status_code == 200
    for i, s in zip(ids, states, strict=True):
        assert client.post(f"/api/projects/{i}/open").json()["state"] == s


def test_older_structures_are_renewed_where_they_stand(client, monkeypatch):
    from cortexa.api import routes
    from cortexa.geometry import designs
    from cortexa.registry import assets

    p = ok(client.post("/api/projects", json={"name": "Renewal"}))
    s = ok(client.post("/api/sites", json={"project_id": p["id"], "name": "Old base", "body": "moon", "latitude": 5, "longitude": 5}))
    pad = ok(client.post("/api/structures", json={"site_id": s["id"], "hangar_key": "landing-pad", "east": 7, "north": -3, "heading": 40}))
    assert ok(client.get("/api/renewal"))["structures"] == 0
    for m in (routes, designs, assets):  # a later edition of Cortexa opens the same world
        if hasattr(m, "__version__"):
            monkeypatch.setattr(m, "__version__", "99.0.0")
    assert ok(client.get("/api/renewal"))["structures"] == 1
    assert ok(client.post("/api/renewal"))["structures"] == 1
    assert ok(client.get("/api/renewal"))["structures"] == 0
    now = [x for x in ok(client.get("/api/structures")) if x["site_id"] == s["id"]]
    assert [(x["east"], x["north"], x["heading"]) for x in now] == [(7, -3, 40)] and now[0]["version_id"] != pad["version_id"]
