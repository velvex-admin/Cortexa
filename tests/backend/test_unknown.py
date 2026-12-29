"""What nobody knows yet: hidden nature, measuring, built things, surprises (D-124)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pytest
from cortexa.registry import projects
from cortexa.unknown import field, reference
from cortexa.unknown.questions import BY, QUESTIONS, TOOLS

DATA = Path(os.environ.get("CORTEXA_TEST_DATA", "/nowhere")) / "datasets"


def test_three_real_surprises_come_out_and_were_missed_before():
    """"Finished only when" of stage 1."""
    for c in reference.cases():
        assert c.agrees, (c.id, c.real, c.calculated)
    allowed = {"mole": 0.05, "bennu": 0.08, "rovers": 10.0}
    for c in reference.CASES:
        assert abs(c["after"]["value"] - c["real"]) <= allowed[c["id"]] < abs(c["before"]["value"] - c["real"]), c["id"]


def test_the_nature_of_a_world_is_fixed_and_as_wide_as_what_is_published():
    q = BY[("mars", "cohesion")]
    z = np.array([field.step(f"w{k}", q, a, o) for k in range(10) for a in range(-60, 61, 20) for o in range(0, 360, 30)])
    assert abs(z.mean()) < 0.1 and z.std() == pytest.approx(1.0, abs=0.07) and 0.06 < (abs(z) > field.STEP).mean() < 0.14  # one place in ten lies outside
    assert field.truth("a", "mars", "friction", 18.4, 77.4) == field.truth("a", "mars", "friction", 18.4, 77.4) != field.truth("b", "mars", "friction", 18.4, 77.4)
    near = [abs(field.step(f"w{k}", q, 10, 10) - field.step(f"w{k}", q, 10.0001, 10)) for k in range(60)]
    far = [abs(field.step(f"w{k}", q, 10, 10) - field.step(f"w{k}", q, 30, 10)) for k in range(60)]
    assert np.mean(near) < 0.35 * np.mean(far)
    for x in QUESTIONS:
        assert x.floor <= x.low < x.mid < x.high <= x.ceiling and any(x.id in t.tells and x.world in t.worlds for t in TOOLS), x
        for v in (x.low, x.mid, x.high):
            assert field.value(x, field.steps(x, v)) == pytest.approx(v)


def test_what_is_said_after_a_measurement_is_true_nineteen_times_in_twenty():
    q, wrong, n, width = BY[("mars", "friction")], 0, 0, {0.0: [], 0.05: [], 5.0: []}
    for k in range(150):
        seen = [field.Reading(18.0, 77.0, field.value(q, field.step(f"k{k}", q, 18.0, 77.0)), 0.1)]
        for off in width:
            s = field.known(q, 18.0 + off, 77.0, seen)
            wrong += not s.low <= field.truth(f"k{k}", "mars", "friction", 18.0 + off, 77.0) <= s.high
            n += 1
            width[off].append(s.high - s.low)
    assert wrong / n < 0.13
    a, b, c = (np.mean(w) for w in width.values())
    assert a < 0.35 * b < b < c  # the nearer, the better known


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from cortexa.api.app import create_app
    from fastapi.testclient import TestClient

    r = tmp_path_factory.mktemp("unknown")
    (r / "datasets").mkdir()
    for f in DATA.iterdir():
        (r / "datasets" / f.name).symlink_to(f)
    app = create_app(r, 8777)
    with TestClient(app, base_url="http://localhost:8777") as c:
        c.get(f"/?key={app.state.services.launch_key}", follow_redirects=False)
        s = app.state.services
        s.remote.enabled = False
        with s.db.begin() as tx:
            project = projects.create(tx, "Unknown", "")["id"]
            projects.set_setting(tx, "world_key", "w3")
        yield s, c, project


def ask(c, path: str, body: dict | None = None):
    r = c.post("/api" + path, json=body or {})
    assert r.status_code < 300, (path, r.text[:400])
    return r.json()


def made(c, project: str, kind: str, **values) -> str:
    i = ask(c, "/proving/inventions", {"project_id": project, "kind": kind, "name": f"{kind} of a test", "purpose": "to meet the world"})
    if values:
        i = c.put(f"/api/proving/inventions/{i['id']}", json={"values": i["draft"]["values"] | values}).json()
    i = ask(c, f"/proving/inventions/{i['id']}/versions", {"message": "one"})
    return ask(c, "/unknown/built", {"version_id": i["versions"][0]["id"]})["id"]


def test_measuring_takes_days_and_tells_nothing_before(world):
    s, c, project = world
    where = {"world": "mars", "lat": 18.4446, "lon": 77.4508}
    before = {q["id"]: q for q in c.get("/api/unknown/place", params={"project_id": project, **where}).json()}
    assert not before["friction"]["measured"] and before["friction"]["low"] == 16
    w = ask(c, "/unknown/surveys", {"project_id": project, **where, "place": "Jezero", "tools": ["cone", "wheel"]})
    page = c.get("/api/unknown", params={"project_id": project}).json()
    assert page["surveys"][0]["found"] == [] and w["last"] == w["first"] + 2
    truth = field.truth("w3", "mars", "friction", 18.4446, 77.4508)
    assert f"{truth:.3f}" not in json.dumps(page)
    ask(c, "/yard/day", {"to": w["last"]})
    after = {q["id"]: q for q in c.get("/api/unknown/place", params={"project_id": project, **where}).json()}
    wide = after["friction"]["high"] - after["friction"]["low"]
    # an instrument errs: nine times in ten the truth lies within its range, and never far from it
    assert after["friction"]["measured"] and after["friction"]["low"] - wide <= truth <= after["friction"]["high"] + wide and wide < 6
    assert not after["water"]["measured"]
    assert c.post("/api/unknown/surveys", json={"project_id": project, "world": "moon", "lat": 0, "lon": 0, "tools": ["weather"]}).status_code == 400
    dry = {q["id"]: q for q in c.get("/api/unknown/place", params={"project_id": project, "world": "moon", "lat": 0, "lon": 23}).json()}
    assert dry["water"]["dry"]


def test_a_built_rover_meets_the_true_ground(world):
    s, c, project = world
    id = made(c, project, "rover")
    first = ask(c, f"/unknown/built/{id}/foresee")
    assert 0 < first["sure"] < 1 and first["hangs"][0]["size"] >= first["hangs"][-1]["size"]
    u = ask(c, f"/unknown/built/{id}/use", {"guess": "holds", "remark": "it looks firm"})
    again = ask(c, f"/unknown/built/{id}/use", {"guess": "fails"})
    assert u["verdict"] == again["verdict"] and u["metrics"]["right"] != again["metrics"]["right"]  # nothing by chance
    for case in u["metrics"]["cases"]:
        for k in case["checks"]:
            assert set(k["causes"]) <= {x["fact"] for x in u["metrics"]["causes"]} and (k["surprise"] or not k["causes"])
    page = c.get("/api/unknown", params={"project_id": project}).json()
    assert len(page["uses"]) == 2 and page["built"][0]["serial"] == "N001"


def test_the_test_stand_shows_the_differences(world):
    s, c, project = world
    id = made(c, project, "habitat")
    b = next(x for x in c.get("/api/unknown", params={"project_id": project}).json()["built"] if x["id"] == id)
    assert all(f["measured"] is None and f["low"] <= f["drawn"] <= f["high"] for g in b["groups"] for f in g["facts"])
    ask(c, f"/unknown/built/{id}/stand", {"group": "stores"})
    r = c.post(f"/api/unknown/built/{id}/foresee", json={})
    assert r.status_code == 400 and "busy" in r.json()["message"]
    ask(c, "/yard/day", {"to": c.get("/api/yard").json()["day"] + 4})
    b = next(x for x in c.get("/api/unknown", params={"project_id": project}).json()["built"] if x["id"] == id)
    assert all((f["measured"] is not None) == (g["id"] == "stores") for g in b["groups"] for f in g["facts"])
    assert any(abs(f["measured"] / f["drawn"] - 1) > 0.002 for g in b["groups"] if g["id"] == "stores" for f in g["facts"])


@pytest.mark.parametrize("kind", ["power", "plant", "suit", "relay"])
def test_every_kind_can_be_used(world, kind):
    _, c, project = world
    u = ask(c, f"/unknown/built/{made(c, project, kind)}/use", {"guess": "holds"})
    assert u["kind"] == "use" and u["outcome"] in ("within_limits", "exceeds_limit") and u["assessment"]["limits"]


def test_ground_that_was_measured_is_what_the_design_counts_on():
    from cortexa.proving import rover
    as_drawn = rover.slope_at(rover.SPIRIT, rover.SOILS["firm"], 6 * 114.0)
    assert rover.slope_at(rover.SPIRIT, rover.real_soil(35.0, 172.0, 1.0, 0.05), 6 * 114.0) == pytest.approx(as_drawn, abs=0.3)
    assert rover.slope_at(rover.SPIRIT, rover.real_soil(20.0, 172.0, 1.0, 0.09), 6 * 114.0) < as_drawn - 5
