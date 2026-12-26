"""Programmes: the real order of steps, the assessment of flights, and programmes of the owner's own (D-87).

"Finished only when: an impossible or out-of-order mission is always refused, with the reason.\""""

from __future__ import annotations

import copy
import time

import pytest
from conftest import DATA, needs_data

from cortexa.core.errors import CortexaError
from cortexa.flight import gates
from cortexa.industry.register import register
from cortexa.missions import ledger, own, proof, tasks
from cortexa.missions.proof import Need


# -- the ladder, without a flight -------------------------------------------------------------------------------------------------------------

def take(tx, project: str, *keys: str) -> None:
    for k in keys:
        ledger.take(tx, project, ledger.find(*k.split("/")), "")


def test_every_open_step_has_a_task_and_every_task_a_step():
    steps = {k: s for k, s in ledger.ladder().items()}
    waiting = {k for k, s in steps.items() if s.raw["state"] != "done" and not s.raw.get("made_of")}
    assert waiting - set(tasks.TASKS) == set(), "a step without anything to do"
    assert set(tasks.TASKS) - set(steps) == set(), "a task without a step"
    for k, t in tasks.TASKS.items():
        assert t.legs or t.why, k


def test_what_a_task_names_exists():
    r = register()
    for k, t in tasks.TASKS.items():
        for leg in t.legs:
            for n in leg.proves:
                if n.data.get("id"):
                    assert r.get(str(n.data["id"]).split("/")[0]), k
                assert n.text(), k
            p = leg.plan
            if not p:
                continue
            if "pad" in p and "place" in p["pad"]:
                place = r.get(p["pad"]["place"])
                assert any(x["id"] == p["pad"].get("pad") and "lat" in x for x in place["pads"]), f"{k}: {p['pad']}"
            if "rocket" in p:
                stages = {s["name"] for s in r.get(p["rocket"]["register"])["stages"]}
                assert set(p["rocket"].get("without") or []) <= stages, k


def test_the_ladders_lead_somewhere():
    """No step waits for itself, and taking every step in its turn reaches the end of every programme."""
    steps = ledger.ladder()
    done = {k for k, s in steps.items() if s.raw["state"] == "done"}
    while True:
        new = {k for k, s in steps.items() if k not in done and all(n in done for n in s.needs) and all(any(n in done for n in g) for g in s.any)
               and all(n in done for n in s.made_of)}
        if not new:
            break
        done |= new
    assert done == set(steps), sorted(set(steps) - done)


def test_a_step_before_its_turn_is_refused_with_the_reason(db, project):
    p = project["id"]
    with db.begin() as tx:
        with pytest.raises(CortexaError, match="First: “Artemis III: core stage|First: “Artemis III: short stack"):
            take(tx, p, "artemis/a3-tanking-test")
        with pytest.raises(CortexaError, match="turn"):
            ledger.may_fly(tx, p, "artemis/a4-landing#lander" if "artemis/a4-landing" in tasks.TASKS else "artemis/a3-return#flight")
        with pytest.raises(CortexaError):
            ledger.prepare(tx, p, ledger.find("artemis", "a3-return"), "flight", [])
        take(tx, p, "artemis/a3-short-stack-rollout")
        with pytest.raises(CortexaError):
            take(tx, p, "artemis/a3-short-stack-rollout")  # done already
        take(tx, p, "artemis/a3-tanking-test")
        with pytest.raises(CortexaError, match="Later steps rest on this one"):
            ledger.withdraw(tx, p, ledger.find("artemis", "a3-short-stack-rollout"))
        ledger.withdraw(tx, p, ledger.find("artemis", "a3-tanking-test"), "leak")
        ledger.withdraw(tx, p, ledger.find("artemis", "a3-short-stack-rollout"))


def test_a_flight_cannot_be_taken_as_done(db, project):
    with db.begin() as tx:
        with pytest.raises(CortexaError):
            take(tx, project["id"], "artemis/new-glenn-return")


def test_what_is_done_before_the_freeze_cannot_be_undone(db, project):
    with db.begin() as tx, pytest.raises(CortexaError, match="not done by you"):
        ledger.withdraw(tx, project["id"], ledger.find("artemis", next(s["id"] for s in register().get("artemis")["steps"] if s["state"] == "done")))


# -- what a flight has shown ---------------------------------------------------------------------------------------------------------------------

SEEN = {
    "ok": True, "rocket": "falcon-9", "without": [], "place": "ksc", "pad": "lc-39a", "models": {"crew-dragon"}, "versions": set(), "docked": ["International Space Station"], "stations": {"International Space Station": "iss"},
    "met": {}, "filled": [("Depot", 100e3)], "left": [{"world": "earth", "parts": [{"name": "Tug", "dry_kg": 900.0, "propellant_kg": 100.0}], "orbit": {"low_m": 380e3, "high_m": 420e3}}],
    "down": [{"world": "moon", "at": (-89.0, 10.0), "t": 5.0, "mass_kg": 1000.0}], "stays": [{"world": "moon", "hours": 20.0}], "rose": {"moon"}, "rests": [5.0], "worlds": ["earth", "moon"], "crew": 4,
    "rings": [("earth", 380.0)], "orbit": None, "speed": 1.0, "touched": {"moon": 1000.0}, "rockets": set(),
}


@pytest.mark.parametrize(("need", "ok"), [
    (Need("rocket", id="falcon-9"), True), (Need("rocket", id="ariane-64"), False), (Need("pad", id="ksc"), True), (Need("pad", id="ksc/lc-39b"), False), (Need("carries", id="crew-dragon"), True), (Need("carries", id="orion"), False),
    (Need("orbit", world="earth", low_km=350, high_km=450), True), (Need("orbit", world="earth", low_km=400), False), (Need("orbit", world="moon", low_km=1), False), (Need("docked", station="iss"), True), (Need("docked", station="tiangong"), False),
    (Need("landed", world="moon"), True), (Need("landed", world="mars"), False), (Need("landed", world="moon", near=(-89.0, 12.0), km=5), True), (Need("landed", world="moon", near=(0.0, 12.0), km=5), False), (Need("rose", world="moon"), True),
    (Need("stayed", world="moon", hours=19), True), (Need("stayed", world="moon", hours=40), False), (Need("rested", hours=5), True), (Need("rested", hours=6), False), (Need("crew", n=4), True), (Need("crew", n=5), False), (Need("uncrewed"), False),
])
def test_a_need_is_judged_by_what_was_flown(need, ok):
    assert proof.shown(need, copy.deepcopy(SEEN))[0] is ok


def test_a_requirement_is_measured():
    c = own.clean({"goal": "moon", "crew": 0})
    x = copy.deepcopy(SEEN)
    assert own.judge({"measure": "down_kg", "value": 900}, c, x, 86400)[0] and not own.judge({"measure": "down_kg", "value": 1100}, c, x, 86400)[0]
    assert own.judge({"measure": "stay_h", "value": 20}, c, x, 86400)[0] and own.judge({"measure": "days", "value": 1}, c, x, 86400)[0] and not own.judge({"measure": "days", "value": 0.5}, c, x, 86400)[0]
    assert not own.judge({"measure": "within_km", "value": 5}, c, x, 86400)[0]


# -- the review before a launch --------------------------------------------------------------------------------------------------------------------

def test_directions_and_weather_come_from_published_rules():
    east = gates.direction("ksc", 90.0, 28.6)
    west = gates.direction("ksc", 270.0, 151.0)
    assert east["state"] == "met" and west["state"] == "open"
    assert all(p["state"] in ("met", "open", "action", "note") for p in gates.weather("ksc", "falcon-9", 4))


# -- a programme of the owner's own, up to the point where it must fly ------------------------------------------------------------------------------

AIM = "A small craft is brought into orbit to show that my plans can be flown and what they need."


def test_an_own_programme_goes_through_the_reviews_in_their_order(db, project):
    with db.begin() as tx:
        row = own.create(tx, project["id"], "First light", "")
        id = row["id"]
        assert own.following(tx, row) == "mcr" and "uncrewed" not in own.path(row)
        first = own.review(tx, row, "mcr", [], lambda *_: [])
        assert first["answer"] == "not ready" and sum(p["state"] == "open" for p in first["points"]) == 4
        with pytest.raises(CortexaError, match="First: “Concept review”"):
            own.review(tx, row, "pdr", [], lambda *_: [])
        with pytest.raises(CortexaError, match="First: “Concept review”"):
            own.may_fly(tx, id, "mission")
        with pytest.raises(CortexaError, match="needs a number"):
            own.change(tx, id, choices={"requirements": [{"measure": "orbit_kg", "value": None}]})
        row = own.change(tx, id, aim=AIM, choices={"goal": "earth_orbit", "hardware": ["falcon-9"], "requirements": [{"measure": "orbit_kg", "value": 500}]})
        for step in ("mcr", "srr", "mdr", "pdr"):
            result = own.review(tx, row, step, [], lambda *_: [])
            assert result["answer"] == "ready", result
            own.decide(tx, row, step, "reviewed", [], result)
        assert own.following(tx, row) == "rehearsal"
        own.may_fly(tx, id, "rehearsal")
        with pytest.raises(CortexaError, match="Withdraw them first"):
            own.change(tx, id, choices={"crew": 3})
        own.change(tx, id, name="Second light")
        own.withdraw(tx, row, "srr")
        assert own.following(tx, row) == "srr" and set(own.done(tx, row)) == {"mcr"}


def test_a_real_step_is_withdrawn_beside_a_programme_of_my_own(db, project):
    with db.begin() as tx:
        row = own.create(tx, project["id"], "First light", AIM)
        own.decide(tx, row, "mcr", "reviewed", [], {"answer": "ready", "points": []})
        s = next(s for s in ledger.ladder().values() if s.key not in ledger.Standing(tx, project["id"]).own and ledger.Standing(tx, project["id"]).state(s.key) == "open" and not s.task.legs)
        ledger.take(tx, project["id"], s, "Assumed done")
        assert s.key in ledger.Standing(tx, project["id"]).own
        ledger.withdraw(tx, project["id"], s, "Begin again")
        assert s.key not in ledger.Standing(tx, project["id"]).own


def test_people_need_a_ship_a_way_home_and_a_flight_without_them(db, project):
    with db.begin() as tx:
        row = own.create(tx, project["id"], "To the Moon", AIM)
        row = own.change(tx, row["id"], choices={"goal": "moon", "crew": 4, "hardware": ["falcon-heavy"], "requirements": [{"measure": "stay_h", "value": 10}]})
        assert "uncrewed" in own.path(row)
        for step, words in (("mcr", ""), ("srr", "nothing says that they come back"), ("mdr", "No lander is named")):
            result = own.review(tx, row, step, [], lambda *_: [])
            if words:
                assert result["answer"] == "not ready" and any(words in p["text"] for p in result["points"]), result
                result = {**result, "answer": "ready"}
            own.decide(tx, row, step, "reviewed", [], result)


def test_unready_technology_needs_a_backup(db, project):
    weak = next(e for e in register().entries.values() if e["kind"] in own.HARDWARE and (e.get("trl") or 9) < 6)
    with db.begin() as tx:
        row = own.create(tx, project["id"], "New thing", AIM)
        for backup, answer in (({}, "not ready"), ({weak["id"]: "The older one that has flown."}, "ready")):
            row = own.change(tx, row["id"], choices={"goal": "earth_orbit", "hardware": ["falcon-9", weak["id"]], "requirements": [{"measure": "days", "value": 3}], "backups": backup})
            for s in ("mcr", "srr", "mdr"):
                own.decide(tx, row, s, "reviewed", [], {"answer": "ready", "points": []})
            assert own.review(tx, row, "pdr", [], lambda *_: [])["answer"] == answer
            own.withdraw(tx, row, "mcr")


def test_the_category_of_protection_follows_the_place():
    def of(**c) -> str:
        return own.category(own.clean(c))["name"]

    assert own.category(own.clean({"goal": "earth_orbit"})) is None
    assert of(goal="mars") == "IVa" and of(goal="mars", life=True) == "IVb" and of(goal="mars_orbit") == "III"
    assert "V with restricted return" in of(goal="mars", requirements=[{"measure": "return"}])
    assert of(goal="moon", place="de-gerlache-rim-2") != of(goal="moon", place="rimae-bode")


# -- the whole way through the server ----------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def web(tmp_path_factory):
    from cortexa.api.app import create_app
    from fastapi.testclient import TestClient

    r = tmp_path_factory.mktemp("programmes")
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


def fly(c, project: str, plan: dict, mission: str) -> dict:
    r = c.post("/api/flights/fly", json={"project_id": project, "plan": plan, "mission_id": mission})
    if r.status_code == 400 and r.json().get("kind") == "busy":  # the pad or the booster is not free yet: let the days pass
        good(c.post("/api/yard/day", json={"to": r.json()["day"]}))
        return fly(c, project, plan, mission)
    job = good(r)["job_id"]
    for _ in range(600):
        j = good(c.get(f"/api/jobs/{job}"))
        if j.get("experiment_id"):
            return good(c.get(f"/api/tests/{j['experiment_id']}"))
        assert j["state"] in ("queued", "starting", "running", "succeeded"), j
        time.sleep(0.1)
    raise AssertionError("still running")


@needs_data
def test_a_real_step_is_flown_judged_and_opens_the_next(web):
    p = good(web.post("/api/projects", json={"name": "Artemis"}))["id"]
    at = "/api/programmes/artemis/new-glenn-return"
    step = good(web.get(at, params={"project_id": p}))
    assert step["state"] == "open" and step["legs"][0]["ready"]
    nothing = web.post(f"{at}/assess", json={"project_id": p})
    assert nothing.status_code >= 400 or nothing.json()["answer"] == "not accepted"
    made = good(web.post(f"{at}/prepare", json={"project_id": p, "leg": step["legs"][0]["id"]}))
    # another rocket flies, but it does not prove the step
    pad = {"place": "ccsfs", "pad": "slc-40"}
    other = fly(web, p, {"rocket": {"register": "falcon-9"}, "pad": pad, "payload_kg": 1000, "orbit": {"height_km": 400}, "steps": []}, made["mission_id"])
    assert other["verdict"] == "holds"
    refused = good(web.post(f"{at}/assess", json={"project_id": p}))
    assert refused["answer"] == "not accepted" and any(x["state"] == "open" and "New Glenn" in x["text"] for x in refused["legs"][0]["points"])
    good(web.post(f"{at}/assess", json={"project_id": p, "accept": True}))
    assert good(web.get(at, params={"project_id": p}))["state"] == "open"  # asking for it does not make it so
    right = fly(web, p, made["plan"], made["mission_id"])
    assert right["verdict"] == "holds", right["assessment"]["summary"]
    done = good(web.post(f"{at}/assess", json={"project_id": p, "accept": True}))
    assert done["answer"].startswith("accepted")
    assert good(web.get(at, params={"project_id": p}))["state"] == "flown"
    good(web.post(f"{at}/withdraw", json={"project_id": p, "note": "once more"}))
    again = good(web.get(at, params={"project_id": p}))
    assert again["state"] == "open" and len(again["past"]) == 1


@needs_data
def test_a_flight_for_a_step_before_its_turn_is_refused(web):
    p = good(web.post("/api/projects", json={"name": "Too early"}))["id"]
    plan = {"rocket": {"register": "falcon-9"}, "pad": {"place": "ccsfs", "pad": "slc-40"}, "payload_kg": 1000, "orbit": {"height_km": 400}, "steps": []}
    r = web.post("/api/flights/fly", json={"project_id": p, "plan": plan, "mission_id": "artemis/a3-launch#flight"})
    assert r.status_code >= 400 and "First" in r.text
    assert web.post("/api/flights/fly", json={"project_id": p, "plan": plan, "mission_id": "artemis/no-such-step#flight"}).status_code >= 400


@needs_data
def test_an_own_programme_from_the_aim_to_the_assessment(web):
    p = good(web.post("/api/projects", json={"name": "Mine"}))["id"]
    offer = good(web.get("/api/own/choices"))
    assert {g["id"] for g in offer["goals"]} == set(own.GOALS)
    o = good(web.post("/api/own", json={"project_id": p, "name": "First light"}))
    at = f"/api/own/{o['id']}"
    good(web.put(at, json={"aim": AIM, "choices": {"goal": "earth_orbit", "hardware": ["falcon-9"], "requirements": [{"measure": "orbit_kg", "value": 500}, {"measure": "days", "value": 3}]}}))
    assert web.post(f"{at}/mission/prepare").status_code >= 400
    for step in ("mcr", "srr", "mdr", "pdr"):
        assert good(web.post(f"{at}/{step}/assess", json={"accept": True}))["answer"] == "ready"
    first = good(web.post(f"{at}/rehearsal/prepare"))
    assert first["plan"] is None
    craft = [{"name": "Test craft", "dry_kg": 800, "propellant_kg": 0}]
    plan = {"rocket": {"register": "falcon-9"}, "pad": {"place": "ccsfs", "pad": "slc-40"}, "craft": craft, "orbit": {"height_km": 400}, "steps": [{"do": "cast", "parts": ["Second stage"]}]}
    small = fly(web, p, {**plan, "craft": [{**craft[0], "dry_kg": 300}]}, first["mission_id"])
    refused = good(web.post(f"{at}/rehearsal/assess", json={"accept": True, "flight": small["id"]}))
    assert refused["answer"] == "not ready" and any("at least 500 kg" in x["text"] and x["state"] == "open" for x in refused["points"])
    fly(web, p, plan, first["mission_id"])
    assert good(web.post(f"{at}/rehearsal/assess", json={"accept": True}))["answer"].startswith("ready")
    assert good(web.post(f"{at}/cdr/assess", json={"accept": True}))["answer"].startswith("ready")
    ready = good(web.post(f"{at}/frr/assess", json={"accept": True}))
    assert ready["answer"].startswith("ready"), ready
    real = good(web.post(f"{at}/mission/prepare"))
    assert real["plan"]["craft"][0]["dry_kg"] == 800
    fly(web, p, real["plan"], real["mission_id"])
    assert good(web.post(f"{at}/mission/assess", json={"accept": True}))["answer"].startswith("ready")
    assert good(web.post(f"{at}/pfar/assess", json={"accept": True}))["answer"].startswith("ready")
    end = good(web.get(at))
    assert end["next"] is None and all(s["decision"] for s in end["steps"])
    assert "mission" not in {s["id"] for s in end["steps"] if s["state"] == "open"}
