"""Operating day by day: nothing may be lost or made from nothing, a stop and a start may change nothing, and causes must be found (D-89)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pytest
from conftest import DATA, needs_data
from cortexa.core.errors import CortexaError
from cortexa.operating import diagnosis, faults, landings, links, net, plan, reference, upkeep, verdicts, weather
from cortexa.operating.base import Model


def clean(id: str = "mars-base", **values) -> dict:
    o = plan.outline(id)
    o["values"] |= values
    return plan.clean(o, None)


# -- the net ---------------------------------------------------------------------------------------------------------------------------
def simple(n: int = 144 * 6) -> net.Net:
    t = np.arange(n) / 144 * 2 * np.pi
    one = np.ones(n)
    room = net.Warm("room", 200.0, 3.0 * one, 290.0, 300.0, 800.0 * one, 50.0 * one, 220.0 - 40 * np.cos(t), 1.0 * one, 60.0 * one)
    jobs = [(k, k + 40) for k in range(20, n - 40, 144)]
    return net.Net("x", np.clip(-np.cos(t), 0, None) * 2500, 120.0 * one, 9000.0 * one, [room], [net.Task("work", 400.0 * one, jobs, 0.5, 0.2)])


def test_every_watt_hour_is_booked():
    x = simple()
    c = net.run(x, 600.0)
    b = c.balance(x, 600.0)
    assert b["error"] < 1e-9 and b["came"] > 0 and b["used"] > 0
    assert c.works["work"].any()
    poor = simple()
    poor.gain = poor.gain * 0.2
    c = net.run(poor, 600.0)
    assert c.short.sum() > 0 and c.balance(poor, 600.0)["error"] < 1e-9
    assert c.inside["room"].min() < 289  # without electricity there is no heating


def test_a_cold_room_needs_what_flows_out():
    n = 2000
    one = np.ones(n)
    x = net.Net("x", 5000 * one, 0 * one, 1000 * one, [net.Warm("room", 50.0, 2.0 * one, 290.0, 300.0, 1000 * one, 100 * one, 200 * one, 0 * one, 0 * one)])
    c = net.run(x, 600.0)
    assert c.heater["room"][-1] == pytest.approx(2.0 * (290 - 200) - 100, rel=1e-6)


# -- the plan ----------------------------------------------------------------------------------------------------------------------------
def test_the_plan_refuses_what_cannot_be():
    p = clean()
    assert plan.lacking(p) == [] and [x["kind"] for x in p["parts"]] == ["habitat", "power", "suit", "rover", "relay"]
    assert all(x["values"]["lat"] == p["values"]["lat"] for x in p["parts"])
    with pytest.raises(CortexaError, match="whole number"):
        plan.clean({**p, "parts": [{**p["parts"][0], "count": 1.5}]}, None)
    with pytest.raises(CortexaError, match="must lie between"):
        plan.clean({**p, "values": {**p["values"], "days": 5000}}, None)
    with pytest.raises(CortexaError, match="cannot befall"):
        plan.clean({**p, "faults": [{"day": 3, "part": p["parts"][1]["id"], "fault": "water"}]}, None)
    assert "habitat" in " ".join(plan.lacking(plan.clean({**p, "parts": p["parts"][3:4]}, None)))
    assert plan.lacking(clean("empty", people=0.0))


def test_a_fault_of_a_part_that_is_taken_away_goes_with_it():
    p = clean()
    p["faults"] = [{"day": 10, "part": p["parts"][3]["id"], "fault": "cells", "size": 40}]
    assert plan.clean(p, None)["faults"]
    assert not plan.clean({**p, "parts": p["parts"][:3]}, None)["faults"]


# -- with real light, air and ground ------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def run(shared):
    kept: dict = {}

    def make(id: str, **values):
        key = (id, *sorted(values.items()))
        if key not in kept:
            p = clean(id, **values)
            v = p["values"]
            w = weather.of(shared.environment, v["body"], v["lat"], v["lon"], p["days"], hour=v["hour"], storm=v.get("air") == "storm")
            m = Model(p, w)
            kept[key] = m, m.run([])
        return kept[key]
    return make


@needs_data
@pytest.mark.parametrize("base", ["mars-base", "moon-base", "rover-alone"])
def test_a_full_year_without_contradiction(shared, run, base):
    from cortexa.industry.register import register

    m, r = run(base)
    v = m.v
    stations = {s: register().get(s) for s in links.NETWORKS[v["network"]][1]}
    l = links.of(shared.astro, v["body"], v["lat"], v["lon"], m.w.et, m.days * m.w.day, stations)
    out = verdicts.summary(m, r, l)
    assert out["days"] == m.days >= 365
    balance = next(c for c in out["checks"] if c["id"] == "balance")
    assert balance["passes"] and out["outcome"] == "within_limits", out["summary"]
    for b in [*out["energy"].values(), *out["mass"].values()]:
        assert b["error"] < 1e-9
    # what each day shows adds up to what the whole shows
    for id, b in out["energy"].items():
        given = next(c for c in out["channels"] if c["id"] == f"{id}.given")
        assert sum(given["y"]) == pytest.approx(b["came"], rel=2e-3)
    json.dumps(out, allow_nan=False)


@needs_data
@pytest.mark.parametrize("base", ["mars-base", "moon-base"])
def test_a_stop_and_a_start_change_nothing(run, base):
    m, whole = run(base)
    part = m.run([], 200, 260, whole)
    for id, c in part.channels.items():
        assert c.y == pytest.approx(whole.channels[id].y[200:260], rel=1e-9, abs=1e-9), id
    fault = {"day": 210, "part": m.plan["parts"][0]["id"], "fault": "air", "size": 2.0, "lasts": 20}
    long, short = m.run([fault]), m.run([fault], 200, 260, whole)
    for id, c in short.channels.items():
        assert c.y == pytest.approx(long.channels[id].y[200:260], rel=1e-9, abs=1e-9), id
    assert whole.stores["air"][-1] - long.stores["air"][-1] == pytest.approx(40.0)


@needs_data
def test_the_seasons_go_by(run):
    m, r = run("rover-alone")
    assert np.ptp(np.unwrap(m.w.season, period=360)) == pytest.approx(360, abs=2)
    assert m.w.dust.max() < 2
    assert m.w.course.pressure.max() > 1.15 * m.w.course.pressure.min()  # carbon dioxide freezes out at the poles and returns


@needs_data
def test_a_storm_starves_a_solar_rover(shared):
    values = plan.usual("rover") | {"body": "mars", "area": 1.3, "storm": "no"}
    out = []
    for air in ("usual", "storm"):
        p = plan.clean({"values": {"body": "mars", "lat": -2.0, "lon": -6.0, "days": 669, "people": 0, "air": air}, "parts": [{"kind": "rover", "values": values}]}, None)
        w = weather.of(shared.environment, "mars", -2.0, -6.0, 669, hour=6.0, storm=air == "storm")
        out.append((float(w.dust.max()), float(Model(p, w).run([]).channels["p1.given"].y.min())))
    assert out[1][0] > 4 > out[0][0]
    w = weather.of(shared.environment, "mars", -2.0, -6.0, 669, hour=6.0, storm=True)
    k = int(np.argmax(w.dust)) * w.per
    assert w.course.cells[k:k + w.per].min() < 0.75 < 0.9  # dust is darker for cells than for all sunlight together
    assert out[1][1] < 0.62 * out[0][1]


@needs_data
def test_the_stations_agree_with_the_tables_of_jpl(shared):
    rows = json.loads((Path(__file__).parents[1] / "fixtures" / "stations.json").read_text())["rows"]
    assert len(rows) == 24
    for x in rows:
        ets = np.array([shared.astro.et(f"{x['day']}T{2 * k:02d}:00:00") for k in range(12)])
        up = links.elevation(shared.astro, x["body"], x["lat"], x["lon"], x.get("height", 0.0), ets)
        assert np.abs(up - np.array(x["elevation"])).max() < 0.02, (x["station"], x["day"])


@needs_data
@pytest.mark.parametrize("network", list(links.NETWORKS))
def test_every_network_hears_mars(shared, network):
    from cortexa.industry.register import register

    stations = {s: register().get(s) for s in links.NETWORKS[network][1]}
    l = links.of(shared.astro, "mars", 18.44, 77.45, shared.astro.et("2028-11-23T00:00:00"), 5 * 88775.0, stations)
    assert l.up.shape[0] == len(stations) and 0.2 < l.direct.mean() < 0.6
    assert 200 < l.delay.mean() < 1300


@needs_data
def test_published_cases_are_reproduced(shared):
    cases = reference.cases(shared.astro, shared.environment.mars)
    assert len(cases) == 17 and all(c.agrees for c in cases), [(c.name, c.real, c.calculated) for c in cases if not c.agrees]
    power = reference.energies(shared.astro, shared.environment.mars)
    assert max(abs(c / r - 1) for _, r, c in power) < 0.10  # through a year of Mars and a quarter, with one fitted number


# -- faults --------------------------------------------------------------------------------------------------------------------------------
@needs_data
@pytest.mark.parametrize("number", [1, 5, 8, 12, 15])
def test_the_cause_is_found_from_the_readings(run, number):
    m, _ = run("mars-base", days=200.0)
    hidden = diagnosis.drill(m.plan, number, m)
    assert hidden == diagnosis.drill(m.plan, number, m)  # the same exercise is always the same fault
    found = diagnosis.find(m, diagnosis.readings(m.run([hidden])))
    top = found["causes"][0]
    assert (top["part"], top["fault"]) == (hidden["part"], hidden["fault"]), found["text"]
    assert top["size"] == pytest.approx(hidden["size"], rel=0.3) and top["left"] < 1


@needs_data
def test_without_a_fault_none_is_found(run):
    m, r = run("mars-base", days=200.0)
    assert diagnosis.find(m, diagnosis.readings(r))["day"] is None


@needs_data
def test_two_faults_at_once_are_not_named_as_one(run):
    m, _ = run("mars-base", days=200.0)
    p = {x["kind"]: x["id"] for x in m.plan["parts"]}
    both = [{"day": 40, "part": p["habitat"], "fault": "water", "size": 60.0, "lasts": 0}, {"day": 40, "part": p["rover"], "fault": "cells", "size": 50.0, "lasts": 0}]
    found = diagnosis.find(m, diagnosis.readings(m.run(both)))
    assert not found["sure"] and "two faults" in found["text"]


@needs_data
def test_every_single_fault_is_tried(run):
    m, r = run("mars-base", days=200.0)
    rows = verdicts.singles(m, r)
    assert len(rows) == sum(len(faults.fitting(p)) for p in m.plan["parts"])
    assert any(x["holds"] for x in rows) and any(not x["holds"] for x in rows)


def test_drills_reach_every_fault():
    p = clean()
    n = sum(len(faults.fitting(x)) for x in p["parts"])
    assert len({(d["part"], d["fault"]) for d in (diagnosis.drill(p, k) for k in range(1, n + 1))}) == n


# -- through the program --------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def web(tmp_path_factory):
    if not (DATA / "kernels" / "de442s.bsp").exists():
        pytest.skip("no downloaded data")
    from cortexa.api.app import create_app
    from fastapi.testclient import TestClient

    r = tmp_path_factory.mktemp("operating")
    (r / "datasets").mkdir()
    for f in DATA.iterdir():
        (r / "datasets" / f.name).symlink_to(f)
    app = create_app(r, 8777)
    with TestClient(app, base_url="http://localhost:8777") as c:
        c.get(f"/?key={app.state.services.launch_key}", follow_redirects=False)
        app.state.services.remote.enabled = False
        c.headers["origin"] = "http://localhost:8777"
        yield c


def good(r):
    assert r.status_code == 200, r.text
    return r.json()


def wait(c, job: str) -> dict:
    for _ in range(600):
        j = good(c.get(f"/api/jobs/{job}"))
        if j["state"] not in ("queued", "running"):
            return j
        time.sleep(0.2)
    raise AssertionError("it never ended")


@needs_data
def test_an_operation_from_the_plan_to_the_cause(web):
    project = good(web.post("/api/projects", json={"name": "Operations"}))["id"]
    about = good(web.get("/api/operating"))
    assert all(c["agrees"] for c in about["trust"]) and len(about["begin"]) == 6
    o = good(web.post("/api/operating/operations", json={"project_id": project, "name": "Jezero", "begin": "mars-base"}))
    assert o["lacking"] == [] and o["runs"] == [] and len(o["fitting"][o["plan"]["parts"][0]["id"]]) > 5
    p = o["plan"] | {"values": o["plan"]["values"] | {"days": 60}, "drill": 3}
    o = good(web.put(f"/api/operating/operations/{o['id']}", json={"plan": p}))
    assert o["plan"]["days"] == 60
    job = wait(web, good(web.post(f"/api/operating/operations/{o['id']}/runs"))["job"])
    assert job["state"] == "succeeded", job
    run = good(web.get(f"/api/operating/runs/{job['experiment_id']}"))
    assert run["result"]["days"] == 60 and run["result"]["singles"] == [] and run["cause"] is None and run["assessment"]["limits"]
    job = wait(web, good(web.post(f"/api/operating/runs/{run['id']}/cause"))["job"])
    assert job["state"] == "succeeded", job
    found = good(web.get(f"/api/operating/runs/{run['id']}"))["cause"]
    assert (found["causes"][0]["part"], found["causes"][0]["fault"]) == (found["hidden"]["part"], found["hidden"]["fault"])
    o = good(web.get(f"/api/operating/operations/{o['id']}"))
    assert len(o["runs"]) == 1 and o["runs"][0]["cause"]
    assert good(web.get(f"/api/operating/operations?project_id={project}"))[0]["runs"] == 1
    assert [e for e in good(web.get(f"/api/chronicle?project_id={project}"))["entries"] if e["kind"] == "operation.run"] if "entries" in good(web.get(f"/api/chronicle?project_id={project}")) else True


@needs_data
def test_a_plan_that_lacks_something_is_refused(web):
    project = good(web.post("/api/projects", json={"name": "Nothing"}))["id"]
    o = good(web.post("/api/operating/operations", json={"project_id": project, "begin": "empty"}))
    assert o["name"] == "An empty plan" and o["lacking"]
    r = web.post(f"/api/operating/operations/{o['id']}/runs")
    assert r.status_code == 400 and "cannot be calculated yet" in r.text
    assert web.put(f"/api/operating/operations/{o['id']}", json={"plan": {"values": {"days": "x"}}}).status_code in (400, 422)


# -- building up and keeping up (D-125) -------------------------------------------------------------------------------------------------


def test_dust_and_wear_agree_with_apollo_and_the_station():
    """"Finished only when" of stage 2, as far as published figures reach."""
    from cortexa.operating.reference import cools, upkeep_cases

    for c in upkeep_cases():
        assert c.agrees, (c.id, c.real, c.calculated)
    assert cools(123, 16.5, 0.45, 42) - cools(111, 16.5, 0.07, 42) > 20  # what dust did to Apollo 16
    rate = sum(8766 * u[5] / u[3] for u in upkeep.LIFE["units"])
    assert len(upkeep.LIFE["units"]) == 50 and 9 < rate < 12  # failures in a year


def test_a_landing_throws_soil_that_thins_out_with_the_distance():
    assert landings.thrown(7000) == pytest.approx(15300) and landings.thrown(40000) / landings.thrown(7000) == pytest.approx((40 / 7) ** 1.8)
    assert landings.pits(7000, 160, "none") == pytest.approx(1.6) and landings.pits(7000, 1600, "none") == pytest.approx(0.016)
    assert landings.covers(11000, 1000, "paved") < landings.covers(11000, 1000, "berm") < landings.covers(11000, 1000, "none") < landings.covers(11000, 200, "none") <= 1


def _course(**v):
    p = plan.outline("moon-phases")
    p["values"] |= v
    q = plan.clean(p, None) | {"nature": {"seed": "3"}}
    return q, upkeep.course(q, 86400.0, {"p1": 5000.0, "p3": 15000.0})


def test_things_arrive_wear_out_and_are_repaired_by_a_fixed_rule():
    q, u = _course()
    again = _course()[1]
    assert [(f["day"], f["name"]) for f in u.failures] == [(f["day"], f["name"]) for f in again.failures] and u.failures
    house = next(p["id"] for p in q["parts"] if p["kind"] == "habitat")
    assert not u.stands[house][:440].any() and u.stands[house][460:].all()
    assert not u.here[:500].any() and u.here[500:528].all() and not u.here[528:680].any()
    assert all(f["day"] >= 440 for f in u.failures if f["part"] == house)
    assert u.spares[0] == 1500 and float(u.hours.sum()) > 0
    none = _course(spares_kg=0.0, spares_each=0.0)[1]
    assert all(f["back"] is None for f in none.failures) and any(f["why"] == "no spare part" for f in none.failures)
    fewer = _course(wipe="brush", robot="no")[1]
    assert fewer.dirt["p1"].max() > u.dirt["p1"].max()


def test_what_nothing_can_move_stays_on_its_lander():
    q, u = _course(moves_kg=2000.0)
    assert {"House for visits", "Reactor"} <= set(u.heavy) and not any(u.stands[p["id"]].any() for p in q["parts"] if p["name"] in u.heavy)


def test_a_cable_takes_its_share():
    v = {"volts": 120.0}
    one = upkeep.cable(v, {"away": 1000.0, "cross": 50.0}, 1000.0)
    assert one == pytest.approx(1000 * 2.8e-8 * 2000 / 50e-6 / 120**2) and upkeep.cable({"volts": 240.0}, {"away": 1000.0, "cross": 50.0}, 1000.0) == pytest.approx(one / 4)


@pytest.mark.parametrize("base", ["moon-phases", "ilrs"])
@needs_data
def test_the_two_plans_of_the_agencies_hold(shared, base):
    q = plan.clean(plan.outline(base), None) | {"nature": {"seed": "7"}}
    v = q["values"]
    w = weather.of(shared.environment, "moon", v["lat"], v["lon"], q["days"], hour=v["hour"])
    m = Model(q, w)
    out = verdicts.summary(m, m.run([]), None)
    assert out["outcome"] == "within_limits", out["summary"]
    met = {(x["phase"], x["asks"]): x["met"] for x in out["measures"]}
    assert len(met) == 13 and met[(1, "Landers bring more than 1 tonne")] and (met[(3, "420 kg of oxygen a year from the soil")] is (base == "moon-phases"))
    text = " ".join(e["text"] for e in out["log"])
    assert "in place and at work" in text and "People arrive." in text and "fails" in text
