"""How a rocket sounds: compared with measurements, and what a flight carries of it (D-117)."""

from types import SimpleNamespace

import pytest
from cortexa.flight import sound
from cortexa.flight.vehicle import from_register
from cortexa.industry.register import register

UNMET = {"sls-12100", "sls-49500", "saturn-pitch", "antares-near"}


def test_measured_launches_come_out():
    cases = sound.cases()
    assert {c.id for c in cases if not c.agrees} == UNMET and len(cases) == 25
    assert all(c.note.startswith("Not met") for c in cases if c.id in UNMET)


def test_distance_and_power_follow_their_laws():
    assert sound.level(1e7, 1000) - sound.level(1e7, 2000) == pytest.approx(6.02, abs=0.01)
    assert sound.power(2e7) - sound.power(1e7) == pytest.approx(3.01, abs=0.01)
    assert sound.nozzle(1000.0, 1000.0) is None  # an engine without a difference tells nothing of its nozzle


def test_a_flight_carries_its_sound_and_a_lost_engine_is_heard():
    v = from_register(register().get("falcon-9"), {e["id"]: e for e in register().entries.values() if e["kind"] == "engine"}, 10000.0)
    climb = lambda *more: SimpleNamespace(end=500.0, table=SimpleNamespace(events=[{"kind": "lit", "stage": 0, "t": 0.0}, *more, {"kind": "burnt out", "stage": 0, "t": 150.0}, {"kind": "lit", "stage": 1, "t": 155.0}]))  # noqa: E731
    whole = sound.tell(climb(), v, [])
    assert [(r["from"], r["to"]) for r in whole["climb"]] == [(0.0, 150.0)]  # the upper stage burns where no air carries its sound
    assert sound.power(whole["climb"][0]["watts"]) == pytest.approx(195.4, abs=1) and 15 < whole["climb"][0]["hz"] < 30
    a, b = sound.tell(climb({"kind": "engine out", "stage": 0, "t": 80.0}), v, [])["climb"]
    assert a["to"] == b["from"] == 80.0 and b["watts"] == pytest.approx(a["watts"] * 8 / 9) and b["hz"] > a["hz"]
