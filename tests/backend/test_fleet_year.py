"""The life of a booster (D-111)."""

from __future__ import annotations

import pytest

from cortexa.core.errors import CortexaError
from cortexa.fleet import days, flows, launch, year
from cortexa.fleet.launch import Busy
from cortexa.fleet.yard import Yard
from cortexa.industry.register import register

F9, FH = {"entry": register().get("falcon-9")}, {"entry": register().get("falcon-heavy")}
SEA, PAD = [{"stage": 0, "to": "sea"}], [{"stage": 0, "to": "pad"}]


@pytest.fixture
def yard(db):
    return Yard(db)


def fly(yard, tx, things, *, ok=True, home="sea", flight=None, crew=False, day=None, under=True):
    """What a calculated flight tells, without calculating one."""
    drops = [{"part": b["stage"], "which": n, "home": {"to": home, "place": "a place", "used_kg": 1}} for b in things["boosters"] for n in range(b["count"]) if home and b["to"]]
    launch.leave(yard, tx, flight, things, {"ok": ok, "climb": {"dropped": drops}, "left": {}, "stretches": []}, day=days.now(tx) if day is None else day, who="Falcon 9", place="ccsfs", project_id=None, crew=crew, under=under)


def test_the_real_year_of_falcon_is_served_by_the_rules():
    """"Finished only when" of stage 2."""
    a = year.served()
    assert a["of"] == 135 and a["served"] == 135, a["broken"]
    west, real = year.fewest(("SLC-4E",))
    assert 5 <= west <= real == 10
    assert all(c.agrees for c in year.cases()), [(c.name, c.real, c.calculated) for c in year.cases()]


def test_with_one_ship_fewer_the_year_would_not_have_worked():
    alone = year.served({"JRTI": "ASOG"})
    assert alone["served"] < 135 and alone["broken"]["ship"] and not alone["broken"]["booster"]


def test_the_steps_add_up_to_the_shortest_turns_that_were_shown():
    assert flows.whole(flows.booster("falcon-9", "sea", 5)) == pytest.approx(20.49, abs=0.5)
    assert flows.whole(flows.booster("falcon-9", "land", 5)) == pytest.approx(9.15, abs=0.5)
    assert flows.whole(flows.booster("new-glenn", "sea", 2)) == 157
    assert flows.whole(flows.capsule("crew-dragon")) == 137 and flows.whole(flows.fairing()) == pytest.approx(9.35)
    assert [flows.inspection(n, False)[0] for n in (1, 6, 7, 12, 36)] == ["A", "B", "A", "B", "C"] and flows.inspection(2, True)[0] == "C"


def test_the_same_booster_flies_again_only_after_its_way(db, yard):
    with db.begin() as tx:
        t = launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", [], {"boosters": {"0": ["real:b1067"]}})
        assert t["boosters"][0]["ids"] == ["real:b1067"] and t["ship"] == "real:asog" and t["pad"] == "pad:ccsfs.slc-40"
        fly(yard, tx, t)
        b = yard.one(tx, "real:b1067")
        assert b["flights"] == 38 and b["state"] == "busy" and b["work"]["step"] == "At sea, towed to port" and b["free_day"] == 20
        with pytest.raises(Busy, match="not ready: at sea") as e:
            launch.choose(yard, tx, F9, SEA, "ksc", "lc-39a", [], {"boosters": {"0": ["real:b1067"]}})
        assert e.value.detail["day"] == 20
        with pytest.raises(Busy, match="Complex 40 is not free"):
            launch.choose(yard, tx, F9, PAD, "ccsfs", "slc-40", [], {})
        with pytest.raises(Busy, match="still at sea") as e:
            launch.choose(yard, tx, F9, SEA, "ksc", "lc-39a", [], {})
        assert e.value.detail["day"] == pytest.approx(3.76)
        days.go(tx, 4)
        assert launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", [], {})["boosters"][0]["ids"] != ["real:b1067"]
        days.go(tx, 20)
        assert launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", [], {"boosters": {"0": ["real:b1067"]}})
        assert [h["kind"] for h in yard.history(tx, "real:b1067")] == ["flown", "work"]


def test_a_booster_that_does_not_come_back_is_gone(db, yard):
    with db.begin() as tx:
        t = launch.choose(yard, tx, F9, None, "ccsfs", "slc-40", [], {"boosters": {"0": ["real:b1078"]}})
        fly(yard, tx, t)
        assert yard.one(tx, "real:b1078")["state"] == "expended"
        with pytest.raises(CortexaError, match="does not belong"):
            launch.choose(yard, tx, F9, SEA, "ksc", "lc-39a", [], {"boosters": {"0": ["real:b1078"]}})


def test_new_boosters_come_one_every_59_days(db, yard):
    new = {"boosters": {"0": ["new"]}}
    with db.begin() as tx:
        fly(yard, tx, launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", [], new))
        mine = [t for t in yard.every(tx).values() if t["origin"] == "own" and t["kind"] == "booster"]
        assert len(mine) == 1 and mine[0]["flights"] == 1 and mine[0]["serial"] == "C001"
        days.go(tx, 10)
        with pytest.raises(Busy, match="on|comes on day 59"):
            launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", [], new)
        days.go(tx, 59)
        assert launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", [], new)


def test_the_coasts_have_boosters_and_ships_of_their_own(db, yard):
    with db.begin() as tx:
        t = launch.choose(yard, tx, F9, SEA, "vandenberg", "slc-4e", [], {})
        assert t["ship"] == "real:ocisly" and yard.one(tx, t["boosters"][0]["ids"][0])["place"] == "vandenberg"
        with pytest.raises(CortexaError, match="stands in Florida"):
            launch.choose(yard, tx, F9, SEA, "vandenberg", "slc-4e", [], {"boosters": {"0": ["real:b1067"]}})


def test_falcon_heavy_needs_two_side_boosters_and_a_core(db, yard):
    with db.begin() as tx:
        t = launch.choose(yard, tx, FH, PAD, "ksc", "lc-39a", [], {})
        side, core = t["boosters"]
        assert len(set(side["ids"])) == 2 and set(side["ids"]) <= {"real:b1072", "real:b1075", "real:b1104"} and core["ids"] == ["real:b1099"]
        fly(yard, tx, t, home="pad")
        assert yard.one(tx, "real:b1099")["state"] == "expended" and yard.one(tx, side["ids"][0])["free_day"] == pytest.approx(8.7)


def test_a_wrecked_pad_is_closed_until_it_is_rebuilt(db, yard):
    ng = {"entry": register().get("new-glenn")}
    with db.begin() as tx:
        with pytest.raises(Busy, match="31") as e:
            launch.choose(yard, tx, ng, SEA, "ccsfs", "lc-36", [], {})
        days.go(tx, e.value.detail["day"])
        t = launch.choose(yard, tx, ng, SEA, "ccsfs", "lc-36", [], {"boosters": {"0": ["real:gs1-2"]}})
        fly(yard, tx, t)
        assert yard.one(tx, "real:gs1-2")["free_day"] == 31 + 157


def test_a_rebuilt_pad_stays_in_use_after_its_first_launch(db, yard):
    with db.begin() as tx:
        days.go(tx, 60)
        yard.happen(tx, "pad:ccsfs.lc-36", "flown", "Lift-off", day=60, flown=True)
        days.go(tx, 120)
        t = yard.one(tx, "pad:ccsfs.lc-36")
        assert t["ready"] and t["state"] == "ready" and t["flights"] == 1


def test_a_pad_that_is_being_built_counts_as_finished_once_it_was_used(db, yard):
    id = "pad:ksc.lc-39a-starship"
    with db.begin() as tx:
        assert yard.one(tx, id)["state"] == "building"
        yard.happen(tx, id, "flown", "Lift-off", day=0, flown=True)
        yard.begin(tx, kind="pad", title="Made ready", things=[id], steps=[{"name": "Checked", "days": 5, "basis": "estimate"}])
        t = yard.one(tx, id)
        assert t["state"] == "busy" and not t["ready"] and t["free_day"] == 5
        days.go(tx, 6)
        assert yard.one(tx, id)["ready"]


def test_a_capsule_in_space_is_not_promised_for_a_day_that_has_passed(db, yard):
    with db.begin() as tx:
        days.go(tx, 5)
        every = yard.every(tx)
        t = every["real:c213"]
        assert t["state"] == "in_use" and not t["ready"] and t["free_day"] is None
        assert launch.capsules(every, t["type"])[0]["id"] != "real:c213"  # what is free, or will be on a known day, is offered first


def test_a_capsule_is_in_use_until_it_comes_home(db, yard, project):
    from cortexa.experiments import records
    craft = [{"name": "Dragon", "model": "crew-dragon.0"}]
    pid = project if isinstance(project, str) else project["id"]
    with db.begin() as tx:
        t = launch.choose(yard, tx, F9, SEA, "ccsfs", "slc-40", craft, {})
        id = t["capsule"]
        assert yard.one(tx, id)["type"] == "crew-dragon" and yard.one(tx, id)["ready"]
        row = records.create(tx, project_id=pid, kind="flight", title="t", lock={}, setup={}, fidelity="L1", evidence="E0", parent_id=None, mission_id=None, execution={}, assumptions=[], limits=[], site_id=None, metrics={"headline": {}}, outcome="within_limits", summary="")
        up = {"ok": True, "left": {"Dragon": {"world": "earth", "parts": [{"model": "crew-dragon.0"}], "orbit": {}}}, "stretches": []}
        launch.capsule(yard, tx, id, row["id"], up, day=0, who="Crew", start=True)
        c = yard.one(tx, id)
        assert c["state"] == "in_use" and c["craft"] == f"{row['id']}.0" and not c["ready"]
        down = {"ok": True, "left": {"Dragon": {"world": "earth", "parts": [{"model": "crew-dragon.0"}], "ground": {"latitude": 29}}}, "stretches": [{"t": [0, 86400]}]}
        days.go(tx, 100)
        launch.capsule(yard, tx, id, row["id"], down, day=100, who="Home")
        c = yard.one(tx, id)
        assert c["state"] == "busy" and c["free_day"] == pytest.approx(100 + 1 + 137)
