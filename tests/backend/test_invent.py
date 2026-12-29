"""What a machine weighs, and the second mind that invents from an empty sheet (D-130)."""

from __future__ import annotations

import pytest

from cortexa.laboratory import known, machine, reference
from cortexa.laboratory.blocks import PROCESSES
from cortexa.laboratory.tasks import TASKS
from cortexa.mind import invent


def test_weights_beside_machines_that_were_built_or_drawn():
    c = {x.id: x for x in reference.weights()}
    assert {i for i, x in c.items() if not x.agrees} == {"weight-ogs"} and c["weight-ogs"].note.startswith("Not met")
    w = machine.answer(machine.clean(known.kilopower()))["weight"]
    assert w["whole"] == pytest.approx(sum(p["kg"] for p in w["parts"]) + w["frame"] + w["growth"]) and all(p["source"] for p in w["parts"])


def test_what_lies_there_is_not_brought_and_a_limit_counts():
    m = known.shuttle()
    whole = machine.answer(machine.clean(m))
    assert whole["weight"]["contents"] == pytest.approx(41.7 + 354)
    m["stores"][1]["found"] = True
    assert machine.answer(machine.clean(m))["weight"]["contents"] == pytest.approx(41.7)
    m["most_kg"] = 100
    heavy = machine.answer(machine.clean(m))
    assert heavy["outcome"] == "exceeds_limit" and "would weigh" in heavy["summary"]


def test_the_sun_never_shines_on_what_stands_in_the_dark():
    m = known.ion()
    m["goals"] = []
    lit = machine.answer(machine.clean(m))
    m["stores"][0]["dark"] = True
    dark = machine.answer(machine.clean(m))
    assert any(f["name"] == "Solar cells" for f in lit["flows"]) and not any(f["name"] == "Solar cells" for f in dark["flows"])


def test_it_finds_out_by_itself_what_a_block_can_do():
    e = invent.effects()
    assert e["pump", "cold"] == -1 and e["pump", "hot"] == 1 and e["cells", "bus"] == 1 and e["engine", "hot"] == -1 and e["engine", "bus"] == 1 and e["nozzle", "mover"] == 1
    assert {k for k, _ in e} >= set(PROCESSES) - set(invent.PASSIVE) - {"turn", "load"}


def test_every_open_task_is_open_and_can_be_calculated():
    for t in TASKS.values():
        m = machine.clean(t.make())
        a = machine.answer(m)
        assert not a["lacks"] and not a["never"] and a["outcome"] == "exceeds_limit", t.id
        assert t.gap.startswith("TG-") and t.asks and t.ours


def test_from_an_empty_sheet_to_a_cooled_tank():
    """Oxygen that stays liquid: a heat pump, and then the electricity that the heat pump wants. No recipe says so."""
    r = invent.invent(TASKS["cold-tank"].make(), seconds=240.0)
    best = r["found"][0]
    kinds = {a["kind"] for a in best["added"]}
    assert best["holds"] and best["held"] >= 6 and {"pump", "cells"} <= kinds, r["text"]
    assert machine.answer(best["plan"])["outcome"] == "within_limits" and best["kg"] > 20000
    assert any("Battery and lines" in w for w in best["why"])


def test_nothing_is_invented_without_a_goal():
    assert invent.invent({"stores": [], "processes": [], "goals": []})["found"] == []
