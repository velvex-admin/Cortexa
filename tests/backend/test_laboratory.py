"""The laboratory of principles: books that close, the impossible refused, machines that exist rebuilt from blocks (D-126)."""

from __future__ import annotations

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.laboratory import known, machine, matter, reference
from cortexa.laboratory.service import Laboratory
from cortexa.registry import projects


def test_machines_that_exist_come_out_as_measured():
    cases = reference.cases()
    assert len(cases) == 12 and [c.id for c in cases if not c.agrees] == ["weight-ogs"], [c.name for c in cases if not c.agrees]  # the one that is not met is said so (D-130)
    least, real = reference.helicopter()
    assert least < real  # nature's share alone; how much the blades and the motor add is not calculated


@pytest.mark.parametrize("id", [k for k in known.BEGIN if k != "empty"])
def test_every_prepared_machine_runs_and_its_books_close(id):
    a = machine.answer(machine.clean(known.BEGIN[id]["make"]()))
    assert a["outcome"] == "within_limits", a["summary"]
    assert a["error"] < 1e-4
    assert (a["class"] == "Forecast") == (known.BEGIN[id]["group"] == "Forecast")


def test_atoms_neither_appear_nor_vanish():
    t = matter.turning("CO2 + 4 H2 -> CH4 + 2 H2O")
    assert sum(t.takes.values()) == pytest.approx(sum(t.gives.values()), rel=1e-3) and t.joule < 0
    with pytest.raises(CortexaError, match="atoms appear or vanish"):
        matter.turning("H2O -> H2 + O2")
    with pytest.raises(CortexaError, match="not known here"):
        matter.turning("Unobtainium -> H2")


def bench(**more):
    return {"place": "space", "hours": 10, "stores": [known.store("hot", "body", "Hot", kg=50, cp=900, t0=800), known.store("cold", "body", "Cold", kg=50, cp=900, t0=300), known.store("bus", "bus", "Battery", wh=5000, start=0)], "processes": [], "goals": [], **more}


def test_the_impossible_is_refused_with_its_reason():
    m = machine.clean(bench(processes=[known.does("e", "engine", "Wonder", ports={"hot": "hot", "cold": "cold", "bus": "bus"}, share=120)]))
    a = machine.answer(m)
    assert a["outcome"] == "exceeds_limit" and "impossible" in a["never"][0]["text"] and not a["stores"]
    # an engine that is as good as nature allows still gives less than the heat that it takes
    a = machine.answer(machine.clean(bench(processes=[known.does("e", "engine", ports={"hot": "hot", "cold": "cold", "bus": "bus"}, share=100)])))
    into = sum(f["kwh"] for f in a["flows"] if f["to"] == "bus")
    taken = sum(f["kwh"] for f in a["flows"] if f["from"] == "hot")
    hot, cold = (next(s["last"] for s in a["stores"] if s["id"] == k) for k in ("hot", "cold"))
    assert 0 < into < taken * (1 - 300 / 800) and hot > cold
    assert hot * cold == pytest.approx(800 * 300, rel=2e-3)  # without loss the order of nature stays: T1 T2 is kept


def test_what_is_missing_is_named():
    a = machine.answer(machine.clean(bench(processes=[known.does("t", "turn", "Split water", "2 H2O -> 2 H2 + O2"), known.does("r", "rotor", "Rotor")])))
    text = " ".join(x["text"] for x in a["lacks"])
    assert a["outcome"] == "invalid_input" and "no tank holds it" in text and "say where they come from" in text and "there is no air" in text


def test_ice_takes_its_warmth_while_it_melts():
    m = bench(stores=[known.store("ice", "body", "Ice", kg=1, cp=2100, t0=263, bears=400, melts=273, latent=334), known.store("bus", "bus", "Battery", wh=1000, start=100)],
              processes=[known.does("h", "heater", ports={"bus": "bus", "body": "ice"}, watt=100)], hours=1.0)
    a = machine.answer(machine.clean(m))
    ice = next(s for s in a["stores"] if s["id"] == "ice")
    late = np.interp(0.9 * (334000 + 10 * 2100) / 100 / 3600, a["hours"], ice["y"])
    assert 271 < late < 275 and ice["last"] < 280 and a["error"] < 1e-3


def test_a_rocket_obeys_its_equation():
    a = machine.answer(machine.clean({"place": "space", "hours": 0.1, "stores": [known.store("t", "tank", "Nitrogen", "N2", kg=50, room=50), known.store("s", "mover", "Ship", carries=["t"], kg=50)],
                                      "processes": [known.does("n", "nozzle", ports={"tank": "t", "mover": "s"}, flow=0.5, share=95)], "goals": []}))
    ship = next(s for s in a["stores"] if s["id"] == "s")
    leaves = ship["push"]["n"] / 0.5
    assert ship["last"] == pytest.approx(leaves * np.log(2), rel=5e-3) and 650 < leaves < 800


def test_what_is_built_differs_by_a_fixed_rule_and_says_why():
    m = machine.clean(known.rock())
    one, again, other = machine.built(m, "k", "a"), machine.built(m, "k", "a"), machine.built(m, "k", "b")
    assert one["real"]["goals"] == again["real"]["goals"] and one["real"]["goals"] != other["real"]["goals"]
    wide = {(r["at"], r["value"]): r["half"] for r in machine.open_values(m)}
    later = {(r["at"], r["value"]): r["half"] for r in machine.open_values(m, 3)}
    assert max(wide.values()) == machine.WIDER and max(later.values()) == pytest.approx(machine.WIDER / 2)
    found = [s for k in "abcdefgh" for s in machine.built(m, "k", k)["surprises"]]
    assert found and any(s["why"] for s in found)


def test_a_machine_is_kept_built_and_filed(db):
    with db.begin() as tx:
        project = projects.create(tx, "P", "")["id"]
    lab = Laboratory(db)
    id = lab.create(project, "", "empty")
    with pytest.raises(CortexaError, match="what the machine is for"):
        lab.build(id, "holds", "")
    lab.change(id, plan=known.kilopower(), name="Reactor")
    done = lab.test(lab.build(id, "holds", "It has margin"))
    assert done["title"] == "Reactor, number 1" and done["assessment"]["limits"] and done["metrics"]["right"] == (done["verdict"] == "holds")
    assert lab.full(id)["tests"][0]["id"] == done["id"] and lab.listing(project)[0]["built"] == 1
