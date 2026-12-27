"""Fragments in orbit: the break-up model, how clouds stay and spread, sums of risk and rules (D-109, D-116)."""

from __future__ import annotations

import time

import numpy as np
import pytest
from conftest import DATA, needs_data

from cortexa.experiments import records
from cortexa.fleet import days
from cortexa.orbit import breakup, cloud, reference, risk, upper
from cortexa.registry import projects

UNMET = {"moves-station"}  # stated in the program and in docs/PROJECT_STATE.md


def test_the_real_break_ups_come_out():
    """"Finished only when" of stage 7. One comparison is not met, and the program says so."""
    bad = {c.id: (c.real, round(c.calculated, 2)) for c in reference.cases() if not c.agrees}
    assert set(bad) == UNMET, bad


def test_the_same_break_up_always_gives_the_same_fragments():
    a, b = breakup.collide(1500, 5, 10000), breakup.collide(1500, 5, 10000)
    assert np.array_equal(a["dv"], b["dv"]) and len(a["length"]) == round(breakup.collision(0.1, 1505))
    assert a["length"].min() >= 0.1 and a["mass"].sum() <= 1505.01 and np.linalg.norm(a["dv"].mean(0)) < 0.2 * np.linalg.norm(a["dv"], axis=1).mean()
    assert breakup.shatters(0.8, 1000, 10000) and not breakup.shatters(0.7, 1000, 10000)  # 40 J/g
    assert breakup.explosion(0.1) == pytest.approx(239, abs=1)


def test_the_air_joins_its_table_and_lets_low_things_fall_first():
    h = np.arange(300e3, 2000e3, 20e3)
    d = upper.density(h, upper.MEAN)
    assert (np.diff(d) < 0).all() and 0.3 < upper.density(np.array(500e3), 108) / 5.215e-13 < 1.5
    s = [float(cloud.stays(np.array([x]), np.array([x]), np.array([0.01]))[0]) / 365.25 for x in (300e3, 400e3, 500e3, 600e3, 800e3, 1000e3)]
    assert s == sorted(s) and s[1] < 3 and 2 < s[2] < 60 and s[4] > 100


def test_the_planes_drift_as_the_sun_asks_of_a_sun_synchronous_orbit():
    a = 6378137 + 705e3
    assert cloud.drift(np.array([a]), np.array([0.0]), np.array([98.2]))[0] == pytest.approx(0.9856, abs=0.01)


def test_more_fragments_mean_more_manoeuvres():
    d = float(risk.background(np.array(700.0)))
    assert risk.moves(2 * d, 3) == pytest.approx(2 * risk.moves(d, 3)) and risk.moves(d, 5, risk.ACTS["starlink"]) > risk.moves(d, 5)
    assert risk.hits(d, 10) < 1e-3  # a hit in thousands of years: space is wide


@needs_data
def test_a_craft_breaks_up_and_the_world_keeps_it(tmp_path):
    from cortexa.api.app import create_app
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
            project = projects.create(tx, "Orbit", "")["id"]

        def flown(height: float, name: str) -> str:
            sat = {"name": name, "dry_kg": 900, "propellant_kg": 200, "thrust_n": 400, "isp_s": 300, "look": "probe", "diameter_m": 2.0}
            for _ in range(5):
                try:
                    job = s.flights.fly(project_id=project, plan={"rocket": {"register": "falcon-9"}, "pad": {"place": "ksc", "pad": "lc-39a"}, "orbit": {"height_km": height}, "craft": [sat], "steps": [{"do": "cast", "parts": ["Second stage"]}]})
                    break
                except Exception as e:  # noqa: BLE001
                    with s.db.begin() as tx:
                        days.go(tx, e.detail["day"])  # type: ignore[attr-defined]
            for _ in range(600):
                with s.db.begin() as tx:
                    j = tx.need("job", job)
                    assert not j["experiment_id"] or records.get(tx, j["experiment_id"])["verdict"] == "holds"
                if j["experiment_id"]:
                    return next(x["id"] for x in s.fleet.listing(project) if x["flight"] == j["experiment_id"] and x["name"] == name)
                time.sleep(0.1)
            raise AssertionError("still running")

        one, two = flown(700, "First"), flown(700, "Second")
        v = c.get(f"/api/sky?project_id={project}").json()
        row = next(x for x in v["craft"] if x["id"] == one)
        assert {r["id"]: r["state"] for r in row["rules"]}["empty"] == "broken" and {r["id"]: r["state"] for r in row["rules"]}["leave"] == "broken"
        assert 0.3 < row["moves"] < 5 and 0 < row["hit_year"] < 0.01
        w = c.post(f"/api/sky/{one}/what", json={"kind": "collision", "other_kg": 5}).json()
        assert w["whole"] and 500 < w["count"] < 1200 and w["after"][0]["left"] > w["after"][-1]["left"]
        assert next(o for o in w["others"] if o["name"] == "Second")["moves"] > next(o for o in w["others"] if o["name"] == "Second")["moves_before"]
        assert not c.get("/api/sky").json()["clouds"]  # nothing has happened yet
        assert c.post(f"/api/sky/{one}/happen", json={"kind": "collision", "other_kg": 5}).status_code >= 400
        id = c.post(f"/api/sky/{one}/happen", json={"kind": "collision", "other_kg": 5, "sure": True}).json()["id"]
        v = c.get(f"/api/sky?project_id={project}").json()
        assert not any(x["id"] == one for x in v["craft"]) and v["clouds"][0]["id"] == id
        near = next(x for x in v["craft"] if x["id"] == two)
        assert near["moves"] > near["moves_before"]
        p = c.get(f"/api/sky/clouds/{id}?after=0.04").json()
        r = np.linalg.norm(np.array(p["places"]).reshape(-1, 3), axis=1) - 6378137
        assert len(r) == p["shown"] and np.median(r) == pytest.approx(700e3, abs=150e3)
        with s.db.begin() as tx, pytest.raises(Exception, match="cannot be rewritten"):
            tx.sql("UPDATE cloud SET mass=1 WHERE id=:i", i=id)
        # the sum: brought near to one, a few days are enough
        with s.db.begin() as tx:
            projects.set_setting(tx, "sky_sums", {**projects.get_setting(tx, "sky_sums", {}), "harm": 1.0 - 1e-9, "day": days.now(tx)})
        assert c.post("/api/yard/day", json={"to": round(v["day"] + 30)}).json()["orbit"]
        hit = next(x for x in c.get(f"/api/sky?project_id={project}").json()["craft"] if x["harmed"])
        assert next(x for x in c.get("/api/orbit").json()["satellites"] if x["id"] == hit["id"])["state"] == "lost"
        # two sums that are full on the same day, and one craft for both: it is struck once, and the world goes on
        with s.db.begin() as tx:
            projects.set_setting(tx, "sky_sums", {**projects.get_setting(tx, "sky_sums", {}), "hit": 1.0 - 1e-9, "burst": 1.0 - 1e-9})
            now = days.now(tx)
        assert c.post("/api/yard/day", json={"to": round(now + 30)}).json()["orbit"] == ["Second"]
        for more in (60, 90):
            assert c.post("/api/yard/day", json={"to": round(now + more)}).status_code == 200
        v = c.get(f"/api/sky?project_id={project}").json()
        assert len(v["clouds"]) == 2 and not v["craft"]
