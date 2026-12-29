"""How a rocket sounds: compared with measurements, and what a flight carries of it (D-117)."""

from types import SimpleNamespace

import numpy as np
import pytest
from cortexa.flight import hearing, sound, waves, wind
from cortexa.flight.vehicle import from_register
from cortexa.industry.register import register

UNMET = {"sls-31900", "sls-49500", "saturn-pitch", "antares-near", "antares-pitch"}


def test_measured_launches_come_out():
    cases = sound.cases()
    assert {c.id for c in cases if not c.agrees} == UNMET and len(cases) == 40
    assert all("Not met" in c.note for c in cases if c.id in UNMET)
    assert {c.id: abs(c.calculated - c.real) < 5 for c in cases if c.id.startswith("sls-") and c.unit == "dB"} == {**{c.id: True for c in cases if c.id.startswith("sls-") and c.unit == "dB"}, "sls-31900": False}


def test_distance_and_power_follow_their_laws():
    assert sound.level(1e7, 1000) - sound.level(1e7, 2000) == pytest.approx(6.02, abs=0.01)
    assert sound.power(2e7) - sound.power(1e7) == pytest.approx(3.01, abs=0.01)
    assert sound.nozzle(1000.0, 1000.0) is None  # an engine without a difference tells nothing of its nozzle


def test_a_flight_carries_its_sound_and_a_lost_engine_is_heard():
    v = from_register(register().get("falcon-9"), {e["id"]: e for e in register().entries.values() if e["kind"] == "engine"}, 10000.0)
    climb = lambda *more: SimpleNamespace(end=500.0, table=SimpleNamespace(events=[{"kind": "lit", "stage": 0, "t": 0.0}, *more, {"kind": "burnt out", "stage": 0, "t": 150.0}, {"kind": "lit", "stage": 1, "t": 155.0}]))  # noqa: E731
    whole = sound.tell(climb(), v, [])
    assert [(r["from"], r["to"]) for r in whole["climb"]] == [(0.0, 150.0)]  # the upper stage burns where no air carries its sound
    assert whole["climb"][0]["jet"] == pytest.approx(2828, abs=60) and len(whole["far"]["loss"]) == 8
    assert sound.power(whole["climb"][0]["watts"]) == pytest.approx(195.4, abs=1) and 15 < whole["climb"][0]["hz"] < 35
    a, b = sound.tell(climb({"kind": "engine out", "stage": 0, "t": 80.0}), v, [])["climb"]
    assert a["to"] == b["from"] == 80.0 and b["watts"] == pytest.approx(a["watts"] * 8 / 9) and b["hz"] > a["hz"]


def test_the_horizon_of_sound():
    still, day = hearing.tables(21.0), hearing.tables(21.0, wind.usual("ksc"))
    a = [r[3] for r in still["loss"][0]]
    assert a[2] > -1.5 and a == sorted(a, reverse=True) and a[-1] <= -50  # 700 m up it is heard 4 km away, and not at 55 km
    assert all(r == still["loss"][0] for r in still["loss"])  # without wind no direction is better than another
    west, east = day["horizon"][6], day["horizon"][2]
    assert east[8] > west[8] * 1.3  # the wind of December blows to the east and carries the sound with it
    assert still["loss"][0][5][12] > -3  # from 50 km up everything is seen
    low, high = hearing.behind(np.array([5.0, 50.0]), 12100.0, 1.0, 2500.0)
    assert low > high + 10  # low tones come through, high ones do not


def test_direction_and_speed_make_it_weaker():
    assert hearing.away(65) == 0 and hearing.away(20) == pytest.approx(-10.4) and hearing.away(180) < -15
    assert hearing.moving(0, 2700) == 0 and hearing.moving(1350, 2700) == pytest.approx(-9.03, abs=0.01)


def test_the_kept_waves_are_those_of_the_calculation():
    """The table that every flight reads, calculated once more for one tone, one site and one direction."""
    w = wind.usual("ksc")
    warm = np.array([hearing.atmosphere.earth(float(z)).temperature for z in hearing.Z])
    kept = waves.known(w.key)
    assert kept is not None and set(wind.keys()) <= set(waves._kept())
    again = waves.carried(hearing.toward(90, warm, *w.at(hearing.Z)), hearing.Z, waves.TONES[0], (7000.0, 25000.0), hearing.HIGH)
    assert np.abs(again - kept[0][2][[2, 6]]).max() < 0.3
    # still, even air carries a sound as distance alone lets expect
    assert np.abs(waves.carried(np.full(len(hearing.Z), 340.0), hearing.Z, 2.5, (7000.0,), hearing.HIGH)).max() < 0.1
    # the wind of December carries it to the east
    assert kept[1][2][6][3] > kept[1][6][6][3] + 5


def test_a_rocket_sounds_deeper_the_higher_it_flies():
    assert hearing.deeper(0) == pytest.approx(1, abs=0.01) and 0.1 < hearing.deeper(30000) < 0.2
    assert hearing.tables(20.0)["deeper"][0] == 1
