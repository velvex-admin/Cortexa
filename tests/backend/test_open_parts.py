"""Landers, ships and suits with open parts: the way and the day that are published judge them, and the page says how often they fail to (D-93)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from cortexa.astro import frozen
from cortexa.astro.service import Astronomy
from cortexa.completing import suits
from cortexa.completing.kinds import KINDS, kind_of
from cortexa.core.errors import CortexaError
from cortexa.flight.vehicle import G0
from cortexa.gaps import craft_full, craft_options, craft_ranges, craft_trial, crafts, facts, ledger, way
from cortexa.industry.register import register
from tests.backend.conftest import DATA, needs_data


def craft(id):
    return next(c for c in crafts.every() if c.id == id)


# -- what is known and what is open ---------------------------------------------------------------------------------------------------------
def test_only_what_is_missing_or_estimated_can_be_filled():
    for k in KINDS.values():
        for x in k.things():
            assert x.slots and len({s.id for s in x.slots}) == len(x.slots)
            pieces = k.pieces(x)
            open_ = {s.id for s in x.slots}
            shown = {f"{i}.{f['key']}" for i, p in enumerate(pieces) for f in p["known"]}
            assert not open_ & shown, x.id  # a figure stands either among the known ones or among the gaps
    assert [len([x for x in k.things() if x.open]) for k in KINDS.values()] == [41, 19, 8, 7]


def test_what_is_left_out_has_a_reason():
    left = [x for k in KINDS.values() for x in k.left_out()]
    assert {"pegasus-xl", "spacex-eva-suit", "nyx"} <= {x["id"] for x in left} and all(len(x["why"]) > 30 for x in left)
    with pytest.raises(CortexaError, match="hose"):
        KINDS["suit"].read("spacex-eva-suit")
    with pytest.raises(CortexaError, match="Only rockets"):
        kind_of("iss")


# -- the way against real flights ------------------------------------------------------------------------------------------------------------
def test_the_way_agrees_with_real_craft():
    c = craft("apollo-lm")
    m = craft_ranges.measure(c, crafts.stack(c, {}))
    assert float(m.way.short[0]) == 0 and 100 < float(m.way.spare[0, 0]) < 500 and 100 < float(m.way.spare[1, 0]) < 300  # Apollo 11 landed with 349 kg left, and rose with some to spare
    for id, real in (("soyuz-ms", 390), ("progress-ms", 382), ("shenzhou", 380), ("crew-dragon", 675)):
        c = craft(id)
        assert float(craft_ranges.measure(c, crafts.stack(c, {})).speed[0]) == pytest.approx(real, rel=0.05), id


def test_an_empty_part_is_left_behind_and_the_next_goes_on():
    x = way.Stack(np.array([[2000.0], [3000.0]]), np.array([[12000.0], [6000.0]]), np.array([[78000.0], [30000.0]]), np.array([[315.0], [313.0]]))
    f = way.march(x, [{"do": "stop", "by": [0]}, {"do": "land", "by": [0, 1]}, {"do": "rise", "by": [1]}])
    first = 315 * G0 * math.log(23000 / 11000)
    assert float(f.asked[0, 0]) == pytest.approx(first, rel=1e-6)  # everything the first part has
    assert float(f.asked.sum()) + float(f.short[0]) == pytest.approx(sum(float(s[0]) for _, s in f.legs), rel=1e-6)


@needs_data
@pytest.mark.parametrize("id", ["apollo-lm", "blue-ghost"])
def test_the_quick_estimate_comes_near_the_flight(id):
    c = craft(id)
    astro = Astronomy(DATA)
    try:
        out = craft_full.run(astro, astro.et(frozen.ARRANGEMENT), id, {}, 1, lambda *_: None)
    finally:
        astro.close()
    quick = craft_ranges.measure(c, crafts.stack(c, {})).way
    last = c.legs[-1]["by"][-1]
    assert out["spare_ms"] == pytest.approx(float(quick.spare[last, 0]), abs=60) and out["verdict"] == "agrees" and out["steps"]


@needs_data
def test_a_craft_with_too_little_propellant_is_told_how_much_is_lacking():
    c = craft("griffin")
    good = craft_ranges.explore(c, {}).version
    astro = Astronomy(DATA)
    try:
        out = craft_full.run(astro, astro.et(frozen.ARRANGEMENT), "griffin", good | {"0.propellant_kg": 2000.0, "0.dry_mass_kg": 2200.0}, 1, lambda *_: None)
    finally:
        astro.close()
    assert out["verdict"] == "contradicts" and "cannot be the real lander" in out["summary"]
    lacking = next(f for f in out["facts"] if f["id"] == "way")
    assert lacking["state"] == "contradicts" and "too few" in lacking["calculated"]


# -- ranges, recommendations and answers -------------------------------------------------------------------------------------------------------
def test_every_one_gets_a_version_to_begin_with_that_nothing_contradicts():
    for k in KINDS.values():
        if k.id == "rocket":
            continue
        for x in k.things():
            if not x.open:
                continue
            look = k.look(x, {}, [])
            assert look.word == "incomplete" and set(look.ranges.version) == {s.id for s in x.open}, x.id
            then = k.look(x, look.ranges.version, [])
            assert then.word in ("agrees", "doubtful"), (x.id, then.text)
            assert "does not prove" in then.text or then.word == "doubtful"
            for r in look.ranges.ranges:
                assert r.low <= r.middle <= r.high


def test_published_figures_that_contradict_each_other_judge_nobody():
    k = KINDS["ship"]
    x = k.read("qingzhou")  # empty mass and cargo already make up the whole mass: nothing is left for propellant
    look = k.look(x, k.look(x, {}, []).ranges.version, [])
    assert craft_ranges.WHOLE in look.ignored and next(f for f in look.facts if f.id == "mass").state == "unknown" and look.word == "agrees"


def test_a_sister_lander_lies_in_the_range_that_is_left():
    """The empty mass of Chandrayaan-3's lander is not published. That of the lander before it, built almost alike, is: 626 kg."""
    r = next(r for r in craft_ranges.explore(craft("chandrayaan-3"), {}).ranges if r.slot.key == "dry_mass_kg")
    assert r.low < 626 < r.high and r.middle == pytest.approx(626, rel=0.12)


def test_a_part_that_does_not_fit_is_named_with_the_way_out():
    k = KINDS["lander"]
    x = k.read("argonaut")
    good = k.look(x, {}, []).ranges.version
    bad = good | {"0.dry_mass_kg": 4000.0, "0.propellant_kg": 4400.0}
    look = k.look(x, bad, [])
    assert look.word == "contradicts" and "lander" in look.text
    a = k.cures(x, good | {"0.dry_mass_kg": 5000.0}, [])
    assert any(c["slot"] == "0.dry_mass_kg" and c["way"] == "less" for c in a)


def test_recommendations_keep_the_published_mass():
    c = craft("starliner")
    _, offered = craft_options.offer(c, c.slot("0.dry_mass_kg"), {})
    pairs = [o.values for o in offered if len(o.values) == 2]
    assert pairs and all(sum(v.values()) == pytest.approx(5000, rel=0.02) for v in pairs)  # 13,000 kg less the capsule of 8,000 kg
    assert any(o.group == "built" for o in offered) and all(o.why for o in offered)


def test_true_figures_pass_and_the_page_admits_how_many_false_ones_do():
    t = craft_trial.told()
    rows = {r["key"]: r for r in t["rows"]}
    assert t["count"] > 50 and t["accepted"] == t["count"] and t["inside"] / t["count"] > 0.95
    assert rows["divided"]["noticed"][0]["count"] / rows["divided"]["count"] > 0.8  # half the propellant: the way cannot be flown
    assert sum(n["count"] for n in rows["thrust_n"]["noticed"]) <= 2  # a false thrust is hardly ever noticed: this must stay visible
    assert all(c["agrees"] for c in craft_trial.cases())


# -- suits --------------------------------------------------------------------------------------------------------------------------------------
def test_real_suits_live_through_their_published_day():
    for id in ("a7lb", "emu", "xemu"):
        s = suits.read(id)
        x = {k: np.array([s.value(k) or math.sqrt(math.prod(suits.ends(s, k)))]) for k in s.keys}
        assert all(int(g[0]) < 2 for _, g in suits.grades(s, x).values()), id


def test_a_suit_without_enough_oxygen_is_contradicted():
    s = suits.read("orlan-mks")
    good = suits.explore(s, {}).version
    found = suits.judge(s, good | {"0.oxygen_kg": 0.35})
    bad = next(f for f in found if f.id == "oxygen")
    assert bad.state == "contradicts" and "would not live" in bad.means
    assert facts.verdict(found, 0, thing="suit")[1].startswith("This cannot be the real suit")


@needs_data
def test_the_full_day_of_a_suit(shared):
    from cortexa.completing import suit_full

    s = suits.read("mars-suit-study")
    out = suit_full.run(shared.environment, s.id, suits.explore(s, {}).version, lambda *_: None)
    assert out["place"] == "Jezero crater" and out["verdict"] in ("agrees", "doubtful") and {"oxygen", "water", "battery", "heat", "load"} <= {f["id"] for f in out["facts"]}
    assert out["series"]["charts"]


# -- where a completed one goes ---------------------------------------------------------------------------------------------------------------------
def test_a_completed_lander_flies_in_the_real_programme(db, project):
    from cortexa.missions import ledger as programmes

    c = craft("griffin")
    with db.begin() as tx:
        plain = programmes.prepare(tx, project["id"], programmes.find("moon-base", "griffin-1"), "landing", [])
        assert plain["completed"] == [] and plain["plan"]["craft"][0]["dry_kg"] == 1765
        ledger.keep(tx, project["id"], c.id, {"0.dry_mass_kg": 1200.0, "0.propellant_kg": 3700.0, "0.isp_s": 310.0}, {})
        v = ledger.commit(tx, project["id"], c, "")
        same = programmes.prepare(tx, project["id"], programmes.find("moon-base", "griffin-1"), "landing", [])
        assert same["plan"]["craft"][0]["dry_kg"] == 1765 and same["completed"][0]["entry"] == "griffin"  # nothing changes unless it is asked for
        mine = programmes.prepare(tx, project["id"], programmes.find("moon-base", "griffin-1"), "landing", [], completed=True)
        p = mine["plan"]["craft"][0]
        assert p["dry_kg"] == 1700 and p["propellant_kg"] == 3700 and p["completion"] == v["id"] and p["basis"] == "entered" and "as you completed it" in mine["assumed"][0]


def test_the_register_stays_as_it_is():
    before = register().get("griffin")["figures"]["dry_mass_kg"]["value"]
    rows = crafts.flown(craft("griffin"), {"0.dry_mass_kg": 1200.0, "0.propellant_kg": 3700.0, "0.isp_s": 310.0}, 1)
    assert rows[0]["dry_kg"] == 1825 and register().get("griffin")["figures"]["dry_mass_kg"]["value"] is before is None
