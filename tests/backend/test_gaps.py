"""Rockets with open parts: what is published stays, false parts are noticed as often as the page says, and nothing is ever called found (D-92)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.flight.ascent import Goal, Pad, most
from cortexa.flight.vehicle import NEEDED, from_register
from cortexa.gaps import facts, full, ledger, options, quick, ranges, trial, usual
from cortexa.gaps.pads import pads
from cortexa.gaps.stages import every, filled, read
from cortexa.industry.register import register


def lat(r):
    return ranges.latitude(r, pads())


# -- what is known and what is open -------------------------------------------------------------------------------------------------------
def test_only_what_is_missing_or_estimated_can_be_filled():
    rockets = every()
    assert len([r for r in rockets if r.open]) >= 40
    for r in rockets:
        for s in r.slots:
            if s.stage < 0:
                assert r.whole("diameter_m") is None
                continue
            stage = r.stages[s.stage]
            assert s.key in NEEDED and (stage.value(s.key) is None if s.state == "open" else stage.basis(s.key) == "estimate"), (r.id, s.id)


def test_a_completed_rocket_leaves_the_register_as_it_is():
    before = json.dumps(register().get("nuri"), sort_keys=True)
    r = read("nuri")
    e = filled(r, {"0.dry_mass_kg": 12000.0, "0.thrust_vac_n": 1.0})  # the thrust is published: it is not touched
    assert e["stages"][0]["figures"]["dry_mass_kg"]["basis"] == "entered" and e["stages"][0]["figures"]["thrust_vac_n"]["value"] == 3376000
    assert json.dumps(register().get("nuri"), sort_keys=True) == before


def test_a_flight_says_which_figures_were_entered():
    r = read("long-march-3b")
    a = ranges.explore(r, {}, lat(r))
    engines = {s["engine"]: register().get(s["engine"]) for s in r.entry["stages"] if s.get("engine")}
    v = from_register(filled(r, a.version), engines, 5000.0)
    assert v.basis == "entered" and sum("entered by you" in n for n in v.notes) == 4
    with pytest.raises(CortexaError):
        from_register(r.entry, engines, 5000.0)


# -- the quick estimate against the full calculation ----------------------------------------------------------------------------------------
@pytest.mark.parametrize(("id", "place"), [("long-march-5b", (19.6, 110.95)), ("soyuz-2-1a", (45.9, 63.3)), ("falcon-heavy", (28.6, -80.6))])
def test_the_quick_estimate_comes_near_the_full_climb(id, place):
    r = read(id)
    engines = {s["engine"]: register().get(s["engine"]) for s in r.entry["stages"] if s.get("engine")}
    guess = float(quick.most(ranges.one(r, {}, place[0]))[0])
    kg, _ = most(from_register(r.entry, engines, guess), Pad("earth", *place, 3), Goal(200e3, place[0]), first=guess)
    assert guess / kg == pytest.approx(1.0, abs=1 - facts.SLACK)


def test_the_heaviest_load_leaves_nothing_over():
    r = read("long-march-7")
    x = ranges.fixed(r, "2.dry_mass_kg", 6000 * np.linspace(0.5, 2, 50), 19.6)
    for o in ("leo", "sso", "gto"):
        kg = quick.most(x, o)
        assert (np.diff(kg) <= 1e-6).all()  # a heavier stage never lifts more
        assert np.abs(quick.spare(x, kg, o, 0.0)[kg > 0]).max() < 3.0


# -- how far the answer can be trusted --------------------------------------------------------------------------------------------------------
def test_true_figures_pass_and_the_page_admits_how_many_false_ones_do():
    t = trial.told()
    rows = {r["key"]: r for r in t["rows"]}
    assert t["count"] > 140 and t["accepted"] / t["count"] > 0.95 and t["inside"] / t["count"] > 0.93
    twice = {k: r["noticed"][3]["count"] / r["count"] for k, r in rows.items()}
    assert twice["propellant_kg"] > 0.9  # twice the propellant is nearly always noticed
    assert max(n["count"] for n in rows["dry_mass_kg"]["noticed"]) / rows["dry_mass_kg"]["count"] < 0.5  # a false empty mass is not: this must stay visible
    assert all(c["agrees"] for c in trial.cases())


def test_the_true_empty_masses_are_recommended_where_a_real_stage_has_them():
    r = read("long-march-3b")
    _, offered = options.offer(r, r.slot("1.dry_mass_kg"), {}, lat(r))
    twin = next(o for o in offered if "Long March 2F" in o.name and "first stage" in o.name)
    assert twin.values == {"1.dry_mass_kg": 9500.0} and "same amount of propellant, the same engines" in twin.why


# -- the answers ----------------------------------------------------------------------------------------------------------------------------------
def test_every_open_rocket_gets_a_version_to_begin_with_or_a_reason():
    without = []
    for r in every():
        if not r.open:
            continue
        aside = ranges.consistent(r, lat(r))
        a = ranges.explore(r, {}, lat(r), without=aside)
        assert a.version or a.blocked, r.id
        assert set(a.version) in ({s.id for s in r.open}, set())
        if aside:
            without.append(r.id)
        for x in a.ranges:
            assert x.low is None or x.low <= x.middle <= x.high
    assert {"long-march-2d", "long-march-4c"} <= set(without)  # there the stages hold more propellant than the whole rocket is said to weigh
    assert len(without) <= 6


def test_a_part_that_is_too_heavy_is_contradicted_and_one_that_agrees_is_never_called_right():
    r, at = read("long-march-3b"), lat(read("long-march-3b"))
    good = ranges.explore(r, {}, at).version

    def answer(values):
        x = ranges.one(r, values, at)
        return facts.verdict(facts.judge(r, x, {k: float(quick.most(x, k)[0]) for k in facts.orbits(r, at)}, values, exact=False), 0)

    word, text = answer(good)
    assert word == "agrees" and "does not prove" in text
    word, text = answer(good | {"3.dry_mass_kg": 12000.0})
    assert word == "contradicts" and "cannot be the real rocket" in text
    assert facts.verdict([], 2)[0] == "incomplete"
    assert not any(w in text.lower() for w in ("proven right", "is correct", "found the real"))


def test_filling_one_place_narrows_another():
    r = read("long-march-10b")
    open_ = {x.slot.id: x for x in ranges.explore(r, {}, lat(r)).ranges}
    then = {x.slot.id: x for x in ranges.explore(r, {"0.propellant_kg": 470000.0}, lat(r)).ranges}
    a, b = open_["1.propellant_kg"], then["1.propellant_kg"]
    assert b.high / b.low < 0.8 * a.high / a.low


def test_the_ranges_are_the_same_every_time():
    r = read("kinetica-1")
    assert ranges.explore(r, {}, 41.0).version == ranges.explore(r, {}, 41.0).version


def test_real_stages_lie_around_the_fit():
    low, a, b, high = usual.spread(False)
    assert low < a < 1 < b < high < 3 and len(usual.built()) > 30


def test_a_full_test_ends_with_facts_and_an_offset():
    r = read("long-march-9")
    a = ranges.explore(r, {}, lat(r), without=ranges.consistent(r, lat(r)))
    out = full.run(r.id, a.version, {"lat": 19.6, "lon": 110.95, "name": "Pad", "at": "Wenchang"}, lambda *_: None)
    assert out["loads"]["leo"] > 100e3 and abs(out["offset"]) < 600 and out["verdict"] in ("agrees", "doubtful") and any(f["id"] == "leo" for f in out["facts"])


# -- what is kept -----------------------------------------------------------------------------------------------------------------------------------
def test_a_version_needs_every_part_and_never_changes(db, project):
    r = read("long-march-2c")
    with db.begin() as tx:
        with pytest.raises(CortexaError, match="published"):
            ledger.clean(r, {"0.propellant_kg": 1.0})
        with pytest.raises(CortexaError, match="above zero"):
            ledger.clean(r, {"0.dry_mass_kg": -4})
        ledger.keep(tx, project["id"], r.id, {"0.dry_mass_kg": 9500.0}, {"0.dry_mass_kg": "Built like a real one"})
        with pytest.raises(CortexaError, match="still open"):
            ledger.commit(tx, project["id"], r.id, "")
        ledger.keep(tx, project["id"], r.id, {"0.dry_mass_kg": 9500.0, "1.dry_mass_kg": 4000.0}, {"0.dry_mass_kg": "Built like a real one"})
        v = ledger.commit(tx, project["id"], r.id, "First")
        assert v["number"] == 1 and v["choices"]["from"] == {"0.dry_mass_kg": "Built like a real one"}
        assert ledger.commit(tx, project["id"], r.id, "Again")["id"] == v["id"]  # nothing has changed: no second version
        with pytest.raises(CortexaError, match="at least one"):  # a rocket that holds only estimates, untouched
            ledger.commit(tx, project["id"], "falcon-9", "")
    with pytest.raises(Exception, match="cannot be changed"), db.begin() as tx:
        tx.sql("UPDATE completion_version SET message='x' WHERE id=:i", i=v["id"])


def test_a_flight_takes_the_owners_figures_and_names_them(db, project):
    from cortexa.simulation.flights import Flights

    r = read("long-march-2c")
    with db.begin() as tx:
        ledger.keep(tx, project["id"], r.id, {"0.dry_mass_kg": 9500.0, "1.dry_mass_kg": 4000.0}, {})
        v = ledger.commit(tx, project["id"], r.id, "")
        out, lock = Flights._rocket(tx, {"register": r.id, "completion": v["id"]})
        assert lock["name"].endswith("completed by you") and lock["entered"] == 2 and out["entry"]["stages"][0]["figures"]["dry_mass_kg"]["value"] == 9500
        with pytest.raises(CortexaError, match="another entry"):
            Flights._rocket(tx, {"register": "nuri", "completion": v["id"]})


# -- the report on speed and space --------------------------------------------------------------------------------------------------------------------
def test_the_report_says_what_was_measured(tmp_path: Path):
    from cortexa.data import report

    (tmp_path / "logs").mkdir()
    assert "nothing measured yet" in report.text(tmp_path)
    for n in (300, 600):
        report.used(tmp_path / "logs", {"pictures": n, "frame_ms_median": 25, "frame_ms_p95": 60, "renderer": "Test", "screen": "1366x768@1", "quality": "medium", "pace": 2, "drawn": "1366x768", "place": "earth 0 0 1"})
    text = report.text(tmp_path)
    assert "40 pictures a second" in text and "Graphics: Test" in text and text.count("Moving the view") == 1
