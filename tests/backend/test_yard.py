"""Days, single things and work (D-107)."""

from __future__ import annotations

import pytest

from cortexa.core.errors import CortexaError
from cortexa.fleet import days
from cortexa.fleet.yard import Yard, real
from cortexa.registry import projects


@pytest.fixture
def yard(db):
    return Yard(db)


def test_the_real_fleet_of_the_freeze_stands_there():
    """"Finished only when" of stage 0: the real things of 31 December 2026 with their real numbers of flights."""
    t = real()
    boosters = {x["serial"]: x["flights"] for x in t.values() if x["kind"] == "booster" and x["type"].startswith("falcon")}
    assert len(boosters) == 26 and boosters["B1067"] == 37 and boosters["B1063"] == 36 and boosters["B1099"] == 0
    assert sum(boosters.values()) == 447  # the sum of the numbers stated on the page
    assert {x["serial"]: x["flights"] for x in t.values() if x["kind"] == "capsule"} == {"C206": 6, "C207": 4, "C208": 5, "C209": 6, "C210": 4, "C211": 4, "C212": 5, "C213": 2}
    assert t["real:c213"]["state"] == "in_use" and t["real:lz-1"]["state"] == "retired" and t["pad:ccsfs.lc-36"]["state"] == "damaged"
    assert all(x["source"] for x in t.values())


def test_days_only_go_on(db):
    with db.begin() as tx:
        assert days.now(tx) == 0
        days.go(tx, 5)
        with pytest.raises(CortexaError):
            days.go(tx, 4.9)
        assert days.now(tx) == 5
    assert days.since("2026-12-19") == -12 and days.dated(42) == "2027-02-11"


def test_a_booster_that_just_landed_is_not_ready(db, yard):
    """B1080 landed on a ship on 19 December 2026; no booster has ever left again in under 20.5 days after a ship."""
    with db.begin() as tx:
        b = yard.one(tx, "real:b1080")
        assert not b["ready"] and b["free_day"] == 9
        assert yard.one(tx, "real:b1067")["ready"]
        assert yard.one(tx, "real:b23")["free_day"] is None, "no version 3 booster of Starship has flown twice"
        assert yard.ahead(tx)[0]["day"] >= 0
        days.go(tx, 9)
        assert yard.one(tx, "real:b1080")["ready"]


def test_work_keeps_a_thing_busy(db, yard):
    with db.begin() as tx:
        w = yard.begin(tx, kind="inspection", title="Inspection of B1067", things=["real:b1067"], steps=[{"name": "Look", "days": 2}, {"name": "Report", "days": 1}])
        t = yard.one(tx, "real:b1067")
        assert t["state"] == "busy" and t["work"]["step"] == "Look" and t["free_day"] == 3 and not t["ready"]
        assert yard.one(tx, "real:b1067", 2.5)["work"]["step"] == "Report"
        with pytest.raises(CortexaError, match="busy until day 3"):
            yard.begin(tx, kind="x", title="Other", things=["real:b1067"], steps=[{"name": "y", "days": 1}], first=1)
        assert any(a.get("work") == w["id"] for a in yard.ahead(tx))
        days.go(tx, 3)
        assert yard.one(tx, "real:b1067")["ready"]


def test_what_happened_cannot_be_rewritten_and_a_flight_set_aside_leaves_no_trace(db, yard, project):
    from cortexa.experiments import records
    pid = project if isinstance(project, str) else project["id"]
    with db.begin() as tx:
        row = records.create(tx, project_id=pid, kind="flight", title="t", lock={}, setup={}, fidelity="L1", evidence="E0", parent_id=None, mission_id=None, execution={}, assumptions=[], limits=[], site_id=None, metrics={"headline": {}}, outcome="within_limits", summary="")
        id = yard.make(tx, kind="booster", type="falcon-9", flight=None, mark="N")
        yard.happen(tx, id, "flown", "Flight", flight=row["id"], flown=True, state="between")
        assert yard.one(tx, id)["flights"] == 1 and yard.one(tx, id)["serial"] == "N001"
        projects.set_setting(tx, "flights_aside", [row["id"]])
        assert yard.one(tx, id)["flights"] == 0 and yard.one(tx, id)["state"] == "new"
    for statement in ("DELETE FROM thing_event", "UPDATE thing_event SET day=3", "UPDATE thing SET serial='x'", "DELETE FROM work", "DELETE FROM thing"):
        with pytest.raises(Exception, match="cannot|keeps"), db.begin() as tx:
            if "work" in statement:
                yard.begin(tx, kind="x", title="w", things=[], steps=[{"name": "y", "days": 1}])
            tx.sql(statement)


def test_a_work_ends_on_the_day_it_names(db, yard):
    """3 + 1.88 is a hair more than 4.88 for a computer: going on to that day must end the work all the same."""
    with db.begin() as tx:
        days.go(tx, 3)
        w = yard.begin(tx, kind="pad", title="Pad", things=["pad:ccsfs.slc-40"], steps=[{"name": "Ready", "days": 1.88}])
        yard.go(tx, w["last"])
        assert yard.one(tx, "pad:ccsfs.slc-40")["ready"]
