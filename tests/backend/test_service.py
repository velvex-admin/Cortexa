"""Satellites that work, or do not (D-112)."""

from __future__ import annotations

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.fleet import days
from cortexa.fleet.yard import Yard
from cortexa.ground.coverage import HIGH, Orbit, contact, path
from cortexa.ground.needs import LICENCE, PURPOSES
from cortexa.ground.reference import cases
from cortexa.ground.service import Service, relays_of

LOW = {"id": "f.0", "flight": None, "name": "Sat", "project_id": None, "day": 0.0, "orbit": {"low_m": 600e3, "high_m": 600e3, "inclination_deg": 97.8, "period_s": 5800}, "path": [[7e6, 0, 0]]}
STILL = LOW | {"id": "g.0", "name": "High", "orbit": {"low_m": 35786e3, "high_m": 35786e3, "inclination_deg": 0.1, "period_s": 86164}, "path": [[HIGH, 0, 0]]}


@pytest.fixture
def service(db):
    return Service(Yard(db))


def judge(s, tx, c=LOW, craft=None, relays=None):
    plans = s.plans(tx)
    return s.judge(tx, c, [], relays or {}, s.licences(tx, craft or [c], plans), plans)


def need(j, id):
    return next(n for n in j["needs"] if n["id"] == id)


def test_the_published_shares_of_contact_come_out():
    """"Finished only when" of stage 3."""
    got = cases()
    assert len(got) == 6 and all(c.agrees for c in got), [(c.name, c.real, c.calculated) for c in got if not c.agrees]


def test_an_orbit_keeps_its_height_and_a_still_one_its_place():
    _, x = path(Orbit(500e3, 1500e3, 63.4), 1, 30)
    r = np.linalg.norm(x, axis=1) - 6378137
    assert r.min() == pytest.approx(500e3, abs=2e3) and r.max() == pytest.approx(1500e3, abs=2e3)
    k = contact(Orbit(35786e3, 35786e3, 0.05, 19.0), [{"name": "Esrange", "lat": 67.9, "lon": 21.1}, {"name": "Hawaii", "lat": 19, "lon": -155.7}])
    assert k["still"] and k["share"] == 1 and k["stations"][1]["minutes_day"] == 0


def test_a_satellite_in_orbit_serves_nobody_until_everything_is_there(db, service, project):
    pid = project if isinstance(project, str) else project["id"]
    with db.begin() as tx:
        j = judge(service, tx)
        assert j["service"] == 0 and j["state"] == "idle" and all(n["share"] == 0 for n in j["needs"])
        with pytest.raises(CortexaError, match="what the satellite is for"):
            service.begin(tx, LOW, [], {})
        service.arrange(tx, "f.0", {"purpose": "observation", "gb_day": 40})
        with pytest.raises(CortexaError, match="no control station"):
            service.begin(tx, LOW, [], {})
        service.arrange(tx, "f.0", {"control": ["svalbard"], "data": ["svalbard", "troll"], "users": 1})
        lic = service.apply(tx, pid, name="Eyes", purpose="observation", satellites=1, size_m=2, height_km=600, steers=True)
        service.arrange(tx, "f.0", {"licence": lic})
        w = service.begin(tx, LOW, [], {})
        assert 90 < w["last"] < 90.2 and judge(service, tx)["state"] == "commissioning"
        with pytest.raises(CortexaError, match="cannot be changed"):
            service.arrange(tx, "f.0", {"purpose": "relay"})
        days.go(tx, 91)
        j = judge(service, tx)
        assert need(j, "commissioning")["share"] == 1 and need(j, "licence")["share"] == 0 and j["service"] == 0
        days.go(tx, sum(s["days"] for s in LICENCE))
        j = judge(service, tx)
        assert j["service"] == 1 and j["state"] == "serving", j["needs"]


@pytest.mark.parametrize(("missing", "id"), [({"users": 0}, "users"), ({"control": []}, "control"), ({"data": []}, "data"), ({"licence": ""}, "licence")])
def test_the_real_cases_of_useless_satellites(db, service, project, missing, id):
    """MUOS had no telephones, GPS no control system for its new signals, others no licence: take away the same element and the service is gone."""
    pid = project if isinstance(project, str) else project["id"]
    with db.begin() as tx:
        lic = service.apply(tx, pid, name="x", purpose="broadcast", satellites=1, size_m=5, height_km=35786, steers=True)
        service.arrange(tx, "g.0", {"purpose": "broadcast", "control": ["esrange"], "data": ["esrange", "stockholm"], "users": 1000, "licence": lic})
        service.begin(tx, STILL, [], {})
        days.go(tx, 300)
        assert judge(service, tx, STILL)["service"] == 1
        service.arrange(tx, "g.0", missing)
        j = judge(service, tx, STILL)
        assert j["service"] == 0 and need(j, id)["share"] == 0 and sum(n["share"] == 0 for n in j["needs"]) == 1


def test_one_that_waits_for_a_command_dies_unheard(db, service):
    with db.begin() as tx:
        service.arrange(tx, "f.0", {"purpose": "trial", "waits": True, "battery_h": 6, "control": ["svalbard"]})
        assert not service.lost(tx, LOW, service.plans(tx)["f.0"])
        days.go(tx, 0.3)
        assert judge(service, tx)["state"] == "lost"
        with pytest.raises(CortexaError, match="It is lost"):
            service.begin(tx, LOW, [], {})


def test_a_single_low_satellite_carries_talk_only_while_a_gateway_is_in_view(db, service):
    with db.begin() as tx:
        service.arrange(tx, "f.0", {"purpose": "broadband", "control": ["svalbard"], "data": ["clewiston"], "users": 10})
        j = judge(service, tx)
        assert 0.005 < need(j, "data")["share"] < 0.06 and 10 < j["user_minutes_day"] < 90


def test_an_own_relay_closes_the_gaps(db, service, project):
    pid = project if isinstance(project, str) else project["id"]
    with db.begin() as tx:
        lic = service.apply(tx, pid, name="r", purpose="relay", satellites=1, size_m=5, height_km=35786, steers=True)
        service.arrange(tx, "g.0", {"purpose": "relay", "control": ["esrange"], "data": ["esrange"], "users": 1, "licence": lic})
        service.begin(tx, STILL, [], {})
        days.go(tx, 250)
        r = relays_of([judge(service, tx, STILL)], [STILL])
        assert r == {"g.0": pytest.approx(0, abs=1e-6)}
        service.arrange(tx, "f.0", {"purpose": "observation", "control": ["svalbard"], "data": ["svalbard"], "relays": ["g.0"]})
        assert judge(service, tx, LOW, relays=r)["data_contact"]["share"] > 0.5 > 0.15 > judge(service, tx, LOW)["data_contact"]["share"]


def test_licences_are_refused_and_lapse_by_their_rules(db, service, project):
    pid = project if isinstance(project, str) else project["id"]
    ask = {"name": "x", "purpose": "trial", "satellites": 1, "size_m": 1, "height_km": 500, "steers": True}
    with db.begin() as tx:
        with pytest.raises(CortexaError, match="hardly be tracked"):
            service.apply(tx, pid, **{**ask, "size_m": 0.03})
        with pytest.raises(CortexaError, match="does not come down"):
            service.apply(tx, pid, **{**ask, "height_km": 900, "steers": False})
        service.apply(tx, pid, **ask)
        service.apply(tx, pid, **{**ask, "satellites": 100})
        rows = service.licences(tx, [LOW], {"f.0": {"licence": ""}})
        assert [r["state"] for r in rows] == ["asked", "asked"]
        days.go(tx, 2700)
        rows = {r["satellites"]: r for r in service.licences(tx, [LOW], {"f.0": {"licence": next(r["id"] for r in rows if r["satellites"] == 100)}})}
        assert rows[1]["state"] == "lapsed" and rows[100]["state"] == "cut"


def test_every_purpose_says_how_long_and_why():
    for p in PURPOSES.values():
        assert p["told"] and p["steps"] and all(s["days"] > 0 and s["basis"] in ("published", "estimate") for s in p["steps"])


def test_the_page_of_the_orbit(client):
    d = client.get("/api/orbit").json()
    assert d["satellites"] == [] and len(d["networks"]) == 3 and d["closed"][0]["name"].startswith("TDRS")
    k = client.post("/api/orbit/contact", json={"height_km": 705, "inclination": 98.2, "stations": ["svalbard"]}).json()
    assert k["passes_day"] >= 14
    p = client.post("/api/projects", json={"name": "Sky"}).json()["id"]
    assert client.post("/api/orbit/licences", json={"project_id": p, "purpose": "trial", "satellites": 1}).status_code == 200
    assert client.put("/api/orbit/nothing", json={"users": 1}).status_code == 404
    assert client.get("/api/orbit").json()["licences"][0]["state"] == "asked"
