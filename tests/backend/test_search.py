"""The search over designs: it finds published best answers, nothing grows for nothing, and a proposal passes the same gates (D-91)."""

import numpy as np
import pytest
from cortexa.core.errors import CortexaError
from cortexa.evidence import ranges
from cortexa.proving import trials
from cortexa.proving.judges import JUDGES, judge
from cortexa.search import parts, reference, run
from cortexa.search.hands import together
from cortexa.search.problem import Question, axes
from cortexa.search.seek import Axis, beats, seek


@pytest.fixture(scope="module")
def desk(shared):
    return run.Held(shared.environment)


def begin(id, **more):
    j = judge(id)
    return j, j.KIND.clean(j.KIND.begin() | ({"strength": 1750.0} if id == "suit" else {}) | more)


def question(desk, id, names=None, goal="mass", figures=None, most=None, **more):
    j, v = begin(id, **more)
    shown = {f.id for f in j.KIND.shown(v)}
    change = {f: s for f in names or parts.USUAL[id] if f in shown and (s := run.span(j.KIND, f, v))}
    every, daily = run.cases(desk, j, v, ())
    return Question(j, v, axes(j.KIND, v, change), every, daily, goal, 0.1, most, figures or {})


# -- the method ----------------------------------------------------------------------------------------------------------------------------
def test_the_published_best_answers_are_found():
    for c in reference.cases():
        assert c.agrees, (c.name, c.real, c.calculated)


def test_a_problem_solved_by_hand():
    """The least x + y with x·y at least 4: both are 2."""
    x, (fails, goal), _ = seek([Axis("x", 0.1, 100, log=True), Axis("y", 0.1, 100, log=True)], lambda d: d["x"] + d["y"], lambda d, _: (max(4 - d["x"] * d["y"], 0.0), d["x"] + d["y"]), [{"x": 50, "y": 50}])
    assert fails == 0 and goal == pytest.approx(4, rel=0.01) and x["x"] == pytest.approx(2, rel=0.1)


def test_a_design_that_holds_beats_every_one_that_fails():
    assert beats((0, 100), (0.01, 1)) and not beats((0.01, 1), (0, 100)) and beats((0.1, 9), (0.2, 1)) and beats((0, 1), (0, 2))


def test_the_same_question_has_the_same_answer_with_one_process_or_three():
    def work(n, tell):
        tell(0.5)
        return seek([Axis("x", 0, 10), Axis("y", 0, 10)], lambda d: d["x"], lambda d, _: (max(n - d["x"] * d["y"], 0.0), d["x"]), [{"x": 5, "y": 5}], 20)[:2]
    said = []
    assert together([1, 2, 3, 4], work, said.append, 3) == together([1, 2, 3, 4], work, lambda _: None, 1)
    assert said[-1] == 1.0


def test_an_error_in_one_of_the_processes_is_not_lost():
    def work(n, _):
        if n == 2:
            raise CortexaError("two")
        return n
    with pytest.raises(CortexaError, match="two"):
        together([1, 2, 3], work, lambda _: None, 3)


# -- what parts weigh ----------------------------------------------------------------------------------------------------------------------
def test_every_size_that_may_grow_weighs_something_or_says_what_holds_it_back():
    for id, j in JUDGES.items():
        free = parts.FREE.get(id, {})
        for c in run.combinations(j.KIND, begin(id)[1], {k: [o.id for o in j.KIND.get(k).options if o.id != "own"] for k in parts.CHOICES[id]}, 0):
            v = begin(id)[1] | c
            v |= {f.id: f.start for f in j.KIND.missing(v) if f.start is not None}
            made = parts.of(id, v)
            light = parts.weigh(made, v)
            for size in {s for p in made for s in p.fields}:
                heavy = parts.weigh(made, v | {size: (v.get(size) or 1.0) * 1.5})
                assert sum(heavy.values()) >= sum(light.values()), (id, size)
            shown = {f.id for f in j.KIND.shown(v)}
            for size in parts.USUAL[id]:
                assert size not in shown or size in free or any(size in p.fields for p in made), (id, size)


def test_every_figure_names_its_source():
    for id in JUDGES:
        for p in parts.of(id, begin(id)[1]):
            for f in p.figures:
                assert f.basis in ("published", "estimate") and f.source and f.value > 0, (id, f.id)
                assert f.basis != "published" or any(x in f.source for x in ("JPL", "NASA", "ICES", "SAE", "Aluminium", "table")), f.source


def test_the_mass_on_the_form_follows_the_parts(desk):
    """A battery twice as large adds its mass to the rover, by the figure of Curiosity's battery."""
    q = question(desk, "rover")
    here = {a.id: q.base[a.id] for a in q.axes}
    assert q.values(here)["mass"] == q.base["mass"]
    assert q.values(here | {"battery": here["battery"] + 1040})["mass"] == pytest.approx(q.base["mass"] + 10, abs=0.1)
    own = question(desk, "rover", figures={"battery.energy": 208.0})
    assert own.values(here | {"battery": here["battery"] + 1040})["mass"] == pytest.approx(q.base["mass"] + 5, abs=0.1)


# -- the search -----------------------------------------------------------------------------------------------------------------------------
def test_no_design_on_a_fine_grid_is_better(desk):
    """Panels and battery of a power station: every pair on a grid of 40 by 40 is calculated and compared."""
    q = question(desk, "power", ["area", "battery"])
    x, s = q.best(40, lambda *_: None)
    assert s.fails == 0
    better = [(a, b) for a in np.geomspace(10, 160, 40) for b in np.geomspace(2500, 40000, 40)
              if q.kg(q.values({"area": a, "battery": b})) < 0.985 * s.kg and q.look({"area": a, "battery": b}, q.cases, limit=0.0).fails == 0]
    assert not better, (s.kg, better[:3])


def test_every_proposal_holds_in_all_tests_with_its_reserve(desk):
    q = question(desk, "plant")
    x, s = q.best(20, lambda *_: None)
    v = q.values(x)
    for step in run.STEPS:
        r = trials.run(q.j, desk.cases(q.j, step, v))
        assert r["outcome"] == "within_limits", (step, r["summary"])
        assert all(k["margin"] is None or k["margin"] >= 0.0999 for c in r["cases"] for k in c["checks"]), step


def test_no_range_reaches_beyond_nature(desk):
    q = question(desk, "plant")
    volt = next(x for x in q.spans(q.values({}), {}, {}) if x.id == "volt")
    assert volt.low == 0.98 and volt.high == pytest.approx(1.5)


def test_the_answer_holds_in_95_of_100_combinations_when_it_says_so(desk):
    q = question(desk, "plant")
    x, _ = q.best(20, lambda *_: None)
    alone = min(c["holds"] for c in q.spread(x, {})["cases"])
    y, s, ok = q.robust(20, {}, lambda *_: None, x)
    after = min(c["holds"] for c in q.spread(y, {})["cases"])
    assert ok and s.fails == 0 and alone < ranges.ENOUGH <= after
    assert q.kg(q.values(y)) > q.kg(q.values(x)), "certainty weighs something"


def test_a_better_battery_makes_a_lighter_station(desk):
    v = begin("power")[1]
    ask = {"kind": "power", "values": v, "origins": {}, "change": {"area": (10, 160), "battery": (2500, 40000)}, "choices": {}, "figures": {}, "goal": "mass", "reserve": 0.1, "most": None, "level": 0, "leave": [], "unknown": []}
    said = []
    r = run.Search(desk, ask, lambda f, t: said.append((f, t))).run()
    assert r["outcome"] == "within_limits" and r["robust"]["robust"] and not r["now"]["holds"]
    gain = {g["id"]: g["gain"] for g in r["improve"]}
    assert gain["battery.energy"] > gain["fades"] > 0 and r["improve"] == sorted(r["improve"], key=lambda g: -g["gain"])
    assert all(b[0] >= a[0] - 1e-9 for a, b in zip(said, said[1:], strict=False)), "the progress never goes back"
    assert r == run.Search(desk, ask, lambda *_: None).run()


def test_parts_that_cannot_work_at_the_place_are_named(desk):
    """A sublimator does not work in the air of Mars (NASA), and beds cleared by a vacuum do not either."""
    j, v = begin("suit")
    ask = {"kind": "suit", "values": v, "origins": {}, "change": {"battery": (190, 3000)}, "choices": {}, "figures": {}, "goal": "mass", "reserve": 0.1, "most": None, "level": 0, "leave": [], "unknown": []}
    s = run.Search(desk, ask, lambda *_: None)
    assert s.impossible(s.question({"cooler": "sublimator"})) == ["Heat of the body"]
    assert "Carbon dioxide" in s.impossible(s.question({"scrubber": "swing"}))
    assert s.impossible(s.question({"cooler": "membrane"})) == []


def test_what_cannot_be_reached_is_said(desk):
    j, v = begin("power")
    ask = {"kind": "power", "values": v, "origins": {}, "change": {"area": (1, 5), "battery": (100, 500)}, "choices": {}, "figures": {}, "goal": "mass", "reserve": 0.1, "most": None, "level": 0, "leave": [], "unknown": []}
    r = run.Search(desk, ask, lambda *_: None).run()
    assert r["outcome"] == "exceeds_limit" and r["single"] is None and r["nearest"]["why"] and "largest value allowed" in r["summary"]


def test_choices_below_the_readiness_asked_for_are_left_out():
    j, v = begin("suit")
    choices = {"insulation": ["foil", "fibre", "aerogel"]}
    every, ready = run.combinations(j.KIND, v, choices, 0), run.combinations(j.KIND, v, choices, 6)
    level = run.levels(j.KIND, "insulation")
    assert level["foil"] == 9 and level["own"] is None
    assert len(every) == 3 and [c["insulation"] for c in ready] == [o for o in ("foil", "fibre", "aerogel") if o == v["insulation"] or (level[o] or 0) >= 6] and len(ready) < 3
    with pytest.raises(CortexaError, match="combinations"):
        run.combinations(j.KIND, v, {"insulation": ["foil", "fibre", "aerogel", "own"], "scrubber": ["lioh", "metox", "swing", "own"], "cooler": ["sublimator", "membrane", "pumped", "radiator"]}, 0)


def test_a_part_that_is_almost_nothing_is_left_out(desk):
    """A heater of a few watts and a radiator of a few square centimetres save less than they complicate."""
    q = question(desk, "suit", ["water", "battery", "radiator", "heater"], insulation="fibre", cooler="membrane", oxygen=1.4, reserve=1.6, co2_capacity=1.4, thickness=9.0)
    x, s = q.best(20, lambda *_: None)
    assert s.fails == 0
    near = x | {"radiator": 0.03}
    p, y, t = q.plainer(near, q.look(near, q.cases), lambda *_: None)
    assert y["radiator"] == 0 and t.fails == 0 and p.score(y)[1] <= 1.003 * q.score(near)[1]
