"""The second mind: it reads by calculating, proposes what it has calculated, and beats the search in blind trials (D-127)."""

from __future__ import annotations

import pytest
from conftest import needs_data

from cortexa.industry.register import register
from cortexa.laboratory import known, machine
from cortexa.mind import blind, inventions, thinking
from cortexa.mind.principles import PRINCIPLES
from cortexa.proving.judges import judge
from cortexa.search import run


def night():
    """The station that lives on hot soil through a lunar night, without its mirrors."""
    m = known.rock()
    m["processes"] = [p for p in m["processes"] if p["kind"] != "mirror"]
    return machine.clean(m)


def test_every_example_stands_in_the_register():
    entries = register()
    assert len({p.id for p in PRINCIPLES}) == len(PRINCIPLES) == 28
    for p in PRINCIPLES:
        for id in p.real:
            assert entries.get(id)["name"], id


def test_it_reads_by_differences_of_calculations():
    m = night()
    r = thinking.read(m)
    power = r["goals"][0]
    assert not power["met"] and power["limits"] and power["rests"] and r["test"]["of"] and 0 <= r["held"] <= r["tries"]
    # what it says can be calculated again: a tenth more of the first value moves the margin as it said
    top = power["limits"][0]
    old = next(x for x in (*m["stores"], *m["processes"]) if x["id"] == top["at"])
    value = next(v for v in old["values"] if next(q for x, q in thinking.values_of(m) if x["id"] == top["at"] and q.id == v).name == top["name"])
    new = machine.changed(m, [(top["at"], value, old["values"][value] * 1.1)])
    assert (thinking.lacks(m) - thinking.lacks(new)) * top["gain"] > 0
    assert not thinking.read(machine.clean(known.empty()))["ready"]


def test_its_proposals_are_calculations():
    p = thinking.propose(night())
    assert p["looked"] >= 6 and p["found"][0]["holds"] and len({f["principles"][0]["id"] for f in p["found"]}) == len(p["found"])
    for f in p["found"]:
        again = machine.answer(f["plan"])
        assert (again["outcome"] == "within_limits") == f["holds"] and [g["found"] for g in again["goals"]] == [g["found"] for g in f["goals"]]
    assert thinking.propose(machine.clean(known.kilopower()))["found"] == []


def test_blind_trials_against_the_search():
    """Two kinds of machine here; all ten were tried once for the decision (D-127)."""
    r = blind.trials("test", "test built", only=("rtg", "suit"))
    assert len(r) >= 4 and all(x["spent"][1] >= 0.8 * x["spent"][0] or x["search"] == blind.ARTICLES for x in r)
    assert sum(x["mind"] for x in r) > sum(x["search"] for x in r)


@needs_data
def test_it_reads_an_invention(shared):
    j = judge("rover")
    v = j.KIND.clean(j.KIND.begin() | {"battery": 300.0})
    ask = {"kind": "rover", "values": v, "origins": {}, "leave": [], "unknown": []}
    r = inventions.read(run.Held(shared.environment), ask)
    assert r["goals"] and not r["goals"][0]["met"] and r["goals"][0]["limits"] and r["changes"]
    c = next(c for c in r["changes"] if c["all"])
    eye = inventions.Eye(run.Held(shared.environment), j, v, ())
    assert inventions._bad(eye.look(v)) > 0 and inventions._bad(eye.look(v | {c["id"]: c.get("option") or c["to"]})) == pytest.approx(0, abs=1e-9)
