"""Objectives, a depot that loses propellant, and Starship flight by flight (D-114)."""

from __future__ import annotations

import time

import pytest
from conftest import DATA, needs_data

from cortexa.campaign import depot, objectives, reference
from cortexa.experiments import records
from cortexa.fleet import days
from cortexa.registry import projects
from cortexa.simulation.fleet import aged


def test_the_real_objectives_are_scored_as_published():
    rows = reference.scored()
    assert len(rows) == 24 and [r["text"] for r in rows if r["ours"] != r["outcome"]] == []
    n = {k: sum(r["outcome"] == k for r in rows) for k in objectives.WORDS}
    assert n == {"met": 14, "partly": 5, "missed": 5}


def test_the_depot_needs_as_many_tankers_as_is_published():
    """"Finished only when" of stage 5."""
    assert all(c.agrees or c.id == "ss16-back" for c in reference.cases()), [(c.name, c.real, c.calculated) for c in reference.cases() if not c.agrees]


def test_a_depot_that_loses_more_than_it_gets_never_fills():
    assert depot.fill(1000e3, 100e3, 6, 0)["tankers"] == 10
    more = [depot.fill(1200e3, 100e3, 6, x)["tankers"] for x in (0, 0.05, 0.1, 0.5)]
    assert more == sorted(more) and more[0] < more[-1]
    bad = depot.fill(1200e3, 100e3, 40, 1.0)
    assert bad["never"] and bad["tankers"] is None
    assert depot.leak(0.1) == pytest.approx(5.1, abs=0.1)


def test_only_cold_propellant_boils_away_and_never_more_than_there_is():
    cold = {"name": "Depot", "propellant_kg": 1000.0, "tank_kg": 100000.0, "boils": 0.001}
    warm = {"name": "Probe", "propellant_kg": 1000.0, "tank_kg": 1000.0}
    assert aged([cold, warm], 3)[0]["propellant_kg"] == 700 and aged([cold, warm], 3)[1] is warm
    assert aged([cold], 50)[0]["propellant_kg"] == 0


def test_objectives_of_a_calculated_flight():
    f = {"ok": True, "kind": "", "climb": {"seconds": 500.0, "margin_kg": 7000.0, "low_m": 300e3, "dropped": [{"home": {"to": "pad"}}]}, "marks": {}, "events": [{"kind": "engine out"}], "left": {"": {"orbit": {"low_m": 298e3}}},
         "ledger": [{"speed_ms": 1}], "stretches": [{"t": [0.0, 90000.0]}], "steps_done": 2, "planned": {"t": [0.0, 490.0]}}
    plan = {"steps": [{"do": "cast"}, {"do": "rest"}, {"do": "cast"}]}
    ask = [{"kind": "climb"}, {"kind": "orbit", "value": 300}, {"kind": "freed"}, {"kind": "relight"}, {"kind": "hours", "value": 24}, {"kind": "landing"}, {"kind": "spare", "value": 10}, {"kind": "prediction", "value": 5}, {"kind": "docked"}, {"kind": "nonsense"}]
    got = {r["kind"]: r["result"] for r in objectives.score(ask, f, plan)}
    assert got == {"climb": "partly", "orbit": "met", "freed": "partly", "relight": "met", "hours": "met", "landing": "met", "spare": "partly", "prediction": "partly", "docked": "missed"}


@needs_data
def test_a_depot_in_orbit_loses_propellant_with_the_days_and_a_single_tanker_fills_it(tmp_path):
    from cortexa.api.app import create_app
    from cortexa.missions import tasks
    from fastapi.testclient import TestClient

    (tmp_path / "datasets").mkdir()
    for f in DATA.iterdir():
        (tmp_path / "datasets" / f.name).symlink_to(f)
    app = create_app(tmp_path, 8777)
    with TestClient(app, base_url="http://localhost:8777") as c:
        c.get(f"/?key={app.state.services.launch_key}", follow_redirects=False)
        s = app.state.services
        s.remote.enabled = False
        with s.db.begin() as tx:
            project = projects.create(tx, "Depot", "")["id"]

        def flown(plan: dict) -> dict:
            job = s.flights.fly(project_id=project, plan=plan)
            for _ in range(900):
                with s.db.begin() as tx:
                    j = tx.need("job", job)
                    if j["experiment_id"]:
                        return records.get(tx, j["experiment_id"])
                    assert j["state"] in ("queued", "starting", "running", "succeeded"), j["message"]
                time.sleep(0.1)
            raise AssertionError("still running")

        assert c.post("/api/starship/loss", json={"percent": 0.2}).status_code == 200
        plan = {**tasks.DEPOT.plan, "waiting": [], "objectives": [{"kind": "orbit", "value": 250}, {"kind": "climb"}]}
        e = flown(plan)
        assert e["verdict"] == "holds" and [o["result"] for o in e["metrics"]["objectives"]] == ["met", "met"]
        t = c.get(f"/api/starship?project_id={project}").json()["tanks"][0]
        assert t["loss_kg_day"] == pytest.approx(0.002 * t["tank_kg"], abs=1)
        with s.db.begin() as tx:
            days.go(tx, days.now(tx) + 40)
        u = c.get(f"/api/starship?project_id={project}").json()["tanks"][0]
        assert t["held_kg"] - u["held_kg"] == pytest.approx(min(40 * t["loss_kg_day"], t["held_kg"]), rel=0.01)
        p = c.get(f"/api/starship/tanker/{u['id']}").json()
        assert next(x for x in p["steps"] if x["do"] == "fill")["times"] == 1
        e = flown({**p, "objectives": [{"kind": "filled", "value": 50}, {"kind": "docked"}]})
        assert e["verdict"] == "holds", e["assessment"]
        assert [o["result"] for o in e["metrics"]["objectives"]] == ["met", "met"], e["metrics"]["objectives"]
        after = [x for x in c.get(f"/api/starship?project_id={project}").json()["tanks"] if x["part"] == "Depot"]
        assert len(after) == 1 and after[0]["held_kg"] > u["held_kg"] + 50000
        shown = {n["id"]: n["shown"] for n in c.get(f"/api/starship?project_id={project}").json()["next"]}
        assert shown["florida"] and shown["transfer"] and not shown["depot"]
        r = c.post("/api/yard/real:s44/ship")
        assert r.status_code == 200
        assert c.get("/api/yard/real:s44").json()["place"] == "ksc" and c.get("/api/yard/real:s44").json()["state"] == "busy"
        assert c.post("/api/yard/real:b1067/ship").status_code >= 400


def test_the_flights_of_version_3_keep_their_published_times():
    """D-120. Not met: the booster burns back shorter than the real one."""
    from cortexa.campaign import flown
    got = flown.cases(reference.story()["flights"])
    assert len(got) == 13 and {c.id for c in got if not c.agrees} == {"ss16-back"}, [(c.id, c.real, c.calculated) for c in got if not c.agrees]
    plans = [flown.plan(f) for f in reference.story()["flights"] if f.get("fly")]
    assert len(plans) == 5 and [p["rocket"].get("cause", {}).get("cause") for p in plans] == ["pump", "landing", "pump", "landing", None]
    from cortexa.api.flights import Plan
    assert all(Plan(**p).steps for p in plans)
