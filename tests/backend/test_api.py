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
    s = ok(client.post("/api/sites", json={"project_id": p["id"], "name": "Base", "body": "moon", "latitude": 0.67, "longitude": 23.4}))
    pad = ok(client.post("/api/structures", json={"site_id": s["id"], "hangar_key": "landing-pad", "east": 0, "north": 0, "heading": 90}))
    assert pad["display"] and client.get(f"/api/files/{pad['display']}").content[:4] == b"glTF"
    moved = ok(client.patch(f"/api/structures/{pad['id']}", json={"east": 30, "north": -4, "heading": 10}))
    assert moved["east"] == 30
    lander = ok(client.post("/api/structures", json={"site_id": s["id"], "hangar_key": "cargo-lander", "east": 80, "north": 0, "heading": 0}))
    up = {"rocket": {"version": lander["version_id"]}, "pad": {"site": s["id"]}, "steps": []}
    one = wait(client, ok(client.post("/api/flights/fly", json={"project_id": p["id"], "plan": {**up, "payload_kg": 500}}))["job_id"])
    two = wait(client, ok(client.post("/api/flights/fly", json={"project_id": p["id"], "plan": {**up, "payload_kg": 1500}}))["job_id"])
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
    ("/api/sites", {"name": "x"}, (422,)), ("/api/flights/fly", {"project_id": "x", "plan": {"steps": []}}, (400, 404)), ("/api/flights/draft", {"profile": "warp"}, (400,)),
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


def test_the_standing_day_as_the_window_asks_for_it(client):
    held = ok(client.get("/api/standing"))
    assert held["date"] == "2026-12-31" and set(held["lengths"]) == {"earth", "moon", "mars"}
    for body in ("moon", "mars"):
        c = ok(client.get("/api/clock", params={"body": body, "lon": 23.4, "hour": 6}))
        assert 0 <= c["elapsed"] < held["lengths"][body] and c["et"] == pytest.approx(held["epoch"] + c["elapsed"])
        assert ok(client.get("/api/clock", params={"body": body, "lon": 23.4, "et": c["et"]}))["hour"] == pytest.approx(6, abs=0.02)
    assert client.get("/api/clock", params={"body": "earth", "lon": 0, "hour": 6}).status_code >= 400
    for asked in ({"body": "venus"}, {"body": "earth", "lat": 91}, {"body": "earth", "lon": 1e9}):
        assert client.get("/api/report", params={"lat": 0, "lon": 0, **asked}).status_code in (400, 404, 409, 422), asked


def test_conditions_on_earth_are_those_of_noon_or_midnight_of_the_date(client):
    """Cape Canaveral, 31 December: the Sun stands 90 - 28.6 - 23.1 = 38.3 degrees high at noon."""
    place = {"body": "earth", "lat": 28.6083, "lon": -80.6041}
    noon, night = (ok(client.get("/api/report", params={**place, "night": n})) for n in (False, True))
    assert noon["time"].startswith("2026-12-31T17:2") and night["time"].startswith("2027-01-01T05:2")
    height = next(q for q in noon["quantities"] if q["key"] == "sun_height")
    assert height["value"] == pytest.approx(38.3, abs=0.3)


def test_the_new_world_puts_the_old_one_away_and_loses_nothing(db):
    from cortexa import seeds
    from cortexa.registry import projects, sites

    with db.begin() as tx:
        old = projects.create(tx, "Two launch bases")
        s = sites.claim(tx, project_id=old["id"], name="Cape", body="earth", body_name="Earth", latitude=28, longitude=-80, elevation=0, frame="x")
        away = sites.claim(tx, project_id=old["id"], name="Ice", body="europa", body_name="Europa", latitude=0, longitude=0, elevation=0, frame="x")
        assert seeds.begin(tx) and not seeds.begin(tx)
        assert tx.need("project", old["id"])["status"] == "archived" and sites.held(tx) == []
        assert tx.need("site", s["id"])["state"] == tx.need("site", away["id"])["state"] == "held"
        projects.change(tx, old["id"], status="active")
        assert [x["name"] for x in sites.held(tx)] == ["Cape"]  # a place on a world that is gone stays hidden
        assert sites.holdings(tx)["worlds"] == {"earth": {"sites": 1, "structures": 0}}
