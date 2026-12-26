"""Faults with causes: how rockets are built, what the instruments write, and the search for the cause (D-108, D-113)."""

from __future__ import annotations

import json
import time

import pytest
from conftest import DATA, needs_data

from cortexa.core.errors import CortexaError
from cortexa.experiments import records
from cortexa.faults import readings, reference, rule
from cortexa.faults.catalogue import CAUSES, CHANNELS, GUARDS, applies
from cortexa.fleet import days
from cortexa.fleet.launch import Busy
from cortexa.registry import projects

F9 = reference.STAGES


def test_the_same_part_always_comes_out_the_same():
    a = rule.build("world", "own", 0, F9)
    assert a == rule.build("world", "own", 0, F9) and a != rule.build("another", "own", 0, F9)
    many = [rule.build(f"w{k}", "own", 9, F9)["stages"]["0"]["thrust"] for k in range(2000)]
    assert abs(sum(many) / 2000 - 1) < 0.0005 and max(abs(x - 1) for x in many) <= 2 * rule.WIDTH["thrust"] + 1e-6


def test_as_many_first_flights_fail_as_in_reality_and_tests_make_them_fewer():
    def share(n: int, **more) -> float:
        return sum(bool(rule.build(f"w{k}", "own", n, F9, **more)["wrong"]) for k in range(3000)) / 3000
    assert [share(n) for n in range(3)] == pytest.approx([0.45, 0.27, 0.12], abs=0.03)
    before = share(0)
    for g in GUARDS:
        assert share(0, guards=[g]) < before
    assert share(0, guards=list(GUARDS)) < 0.15
    assert share(0, record=(658, 657)) < 0.01
    got = next(b for b in (rule.build(f"w{k}", "own", 0, F9, guards=list(GUARDS)) for k in range(50)) if b["found"])
    assert got["found"][0]["by"] in GUARDS and CAUSES[got["found"][0]["cause"]].guards[got["found"][0]["by"]] > 0


def test_a_change_that_was_shown_keeps_the_cause_away():
    k = next(k for k in range(200) if (rule.build(f"w{k}", "own", 1, F9)["wrong"] or {}).get("cause") == "leak")
    after = rule.build(f"w{k}", "own", 1, F9, fixed={"leak"})["wrong"]
    assert not after or after["cause"] != "leak"


def test_every_cause_is_whole():
    for c in CAUSES.values():
        assert c.how and c.advice and c.signs and all(n in CHANNELS for n, *_ in c.signs) and all(g in GUARDS for g in c.guards), c.id
        for stages in (reference.STAGES, reference.SOLID):
            for i in range(len(stages)):
                if applies(c, i, stages, True):
                    assert rule.effect({"cause": c.id, "stage": i, "at": 0.5, "size": 1.0}, stages), c.id
    from cortexa.api.faults import real
    for c in real().values():
        assert c["source"]["url"].startswith("https://") and (c["cause"] is None or c["cause"] in CAUSES), c["id"]
        if f := c.get("fly"):
            from cortexa.faults.service import stages_of
            from cortexa.industry.register import register
            stages = stages_of({"entry": register().get(f["rocket"])})
            assert applies(CAUSES[f.get("cause") or c["cause"]], f["stage"], stages), c["id"]
    assert all(i in real() for c in CAUSES.values() for i in c.real)


def test_a_sound_rocket_writes_what_was_planned():
    f = {"stretches": [{"kind": "climb", "t": [0.0, 500.0], "stage": [0, 0]}], "planned": {"t": [0.0, 500.0], "lit": [[0, 0.0], [1, 165.0]], "ends": [[0, 160.0], [1, 500.0]]}}
    r = readings.record(None, rule.build("w", "own", 0, F9)["stages"], f, F9, True)
    assert not readings.leaves(r) and len(r["channels"]) > 15 and max(r["t"]) == 500
    assert len(readings.record(None, {}, f, F9, False)["channels"]) < len(r["channels"])


def test_the_real_failures_come_out():
    """"Finished only when" of stage 4, as far as published figures reach."""
    got = reference.apollo() + reference.strut() + reference.loaded()
    assert all(c.agrees for c in got), [(c.name, c.real, c.calculated) for c in got if not c.agrees]


def test_hidden_causes_are_found_with_many_instruments():
    d = reference.drill(True)
    assert d["missed"] == 0 and d["alone"] >= 0.9 * d["of"], d


def test_with_few_instruments_some_causes_look_alike():
    d = reference.drill(False)
    assert d["among"] > 0.1 * d["of"] and d["missed"] <= 0.05 * d["of"], d


# -- the whole way, with a running server ----------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from cortexa.api.app import create_app
    from fastapi.testclient import TestClient

    r = tmp_path_factory.mktemp("faults")
    (r / "datasets").mkdir()
    for f in DATA.iterdir():
        (r / "datasets" / f.name).symlink_to(f)
    app = create_app(r, 8777)
    with TestClient(app, base_url="http://localhost:8777") as c:
        c.get(f"/?key={app.state.services.launch_key}", follow_redirects=False)
        s = app.state.services
        s.remote.enabled = False
        with s.db.begin() as tx:
            project = projects.create(tx, "Faults", "")["id"]
        yield s, c, project


def fly(s, project: str, key: str, which: str = "firefly-alpha", **more) -> dict:
    from cortexa.simulation.shelf import shelf
    with s.db.begin() as tx:
        projects.set_setting(tx, "world_key", key)
    pad = next(p for p in shelf()["pads"] if which in p["rockets"])
    plan = {"rocket": {"register": which}, "pad": {"place": pad["place"], "pad": pad["pad"]}, "orbit": {"height_km": 300}, "payload_kg": 300, "steps": [], **more}
    job = s.flights.fly(project_id=project, plan=plan)
    for _ in range(600):
        with s.db.begin() as tx:
            j = tx.need("job", job)
            if j["experiment_id"]:
                return records.get(tx, j["experiment_id"])
            assert j["state"] in ("queued", "starting", "running", "succeeded"), j["message"]
        time.sleep(0.1)
    raise AssertionError("still running")


@needs_data
def test_a_failure_is_searched_changed_and_flown_again(world, monkeypatch):
    s, c, project = world
    monkeypatch.setenv("CORTEXA_BUILT", "1")
    e = fly(s, project, "w20", things={"instruments": "full", "accepted": ["burst"]})  # in this world a tank of the first stage bursts
    assert e["outcome"] == "destroyed" and e["verdict"] == "fails" and "readings.json" in e["files"]
    told = json.dumps([e["lock"], e["setup"], e["metrics"], e["assessment"], json.loads(s.store.read(e["files"]["plan.json"])), json.loads(s.store.read(e["files"]["flight.json"]))["events"]])
    assert "burst" not in told.replace('"accepted": ["burst"]', "") and "strut" not in told  # what was wrong stays hidden
    page = c.get("/api/faults").json()
    q = page["inquiries"][0]
    assert q["state"] == "open" and q["grounds"] and q["cause"] is None and "hidden" not in json.dumps(page["inquiries"])
    with pytest.raises(Busy, match="stands still since the failure"):
        fly(s, project, "w20")
    whole = c.get(f"/api/faults/{q['id']}").json()
    assert "truth" not in whole and whole["leaves"] and len(whole["tree"]) > 15
    day = page["day"]
    a = c.post(f"/api/faults/{q['id']}/ask", json={"branch": "leak/0"}).json()
    assert a["word"] == "no" and a["against"]
    assert c.get("/api/faults").json()["day"] == pytest.approx(day + 7)
    assert c.post(f"/api/faults/{q['id']}/name", json={"branch": "software/0"}).json()["answer"] == "no"
    assert c.post(f"/api/faults/{q['id']}/change", json={"what": "Something is changed"}).status_code >= 400
    assert c.post(f"/api/faults/{q['id']}/name", json={"branch": "burst/0"}).json()["answer"] == "confirmed"
    whole = c.get(f"/api/faults/{q['id']}").json()
    assert whole["truth"]["branch"] == "burst/0" and whole["how"] == "found" and whole["foreseen"]
    with pytest.raises(Busy, match="Its cause is known"):
        fly(s, project, "w20")
    assert c.post(f"/api/faults/{q['id']}/change", json={"what": "Every strut is tested before it is built in"}).status_code == 200
    with s.db.begin() as tx:
        assert days.now(tx) > day + 40
        assert s.flights.inquiries.grounded(tx, "firefly-alpha") is None and s.flights.inquiries.changed(tx, "firefly-alpha") == {"burst"}
        with pytest.raises(Exception, match="cannot be rewritten"):
            tx.sql("UPDATE inquiry SET hidden='{}' WHERE id=:i", i=q["id"])


@needs_data
def test_a_failure_that_the_owner_has_chosen_opens_no_inquiry(world, monkeypatch):
    s, c, project = world
    monkeypatch.setenv("CORTEXA_BUILT", "1")
    e = fly(s, project, "w2", "electron", rocket={"register": "electron", "cause": {"cause": "electric", "stage": 1, "at": 0.05, "size": 1.0}}, payload_kg=100)
    assert e["outcome"] == "destroyed"
    r = c.get(f"/api/faults/readings/{e['id']}").json()
    assert r["inquiry"] is None and any(x["name"].startswith("Voltage") for x in r["leaves"])
    with pytest.raises(CortexaError, match="cannot go wrong"):
        fly(s, project, "w2", "electron", rocket={"register": "electron", "cause": {"cause": "case", "stage": 1}})


@needs_data
def test_the_real_rocket_that_stands_still_does_not_fly(world, monkeypatch):
    s, _, project = world
    with s.db.begin() as tx:
        until = s.flights.inquiries.grounded(tx, "vulcan-vc6")
        now = days.now(tx)
    if until:
        assert until["kind"] == "real" and until["day"] > now
    else:
        assert now >= 8


@needs_data
def test_the_sheet_says_what_the_tests_would_show(world):
    _, c, _ = world
    a = c.post("/api/faults/sheet", json={"rocket": {"register": "falcon-9", "back": {"0": "sea"}}, "guards": ["firing", "polarity"]}).json()
    rows = {x["id"]: x for x in a["lines"]}
    assert rows["sensor"]["covered"] == 0.95 and rows["pump"]["covered"] == 0.7 and rows["burst"]["covered"] == 0 and "landing" in rows and "case" not in rows

