"""Does a payload fit on a rocket (D-110)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from conftest import needs_data

from cortexa.flight import fit
from cortexa.flight.fit import Load
from cortexa.flight.fit_reference import PAIRS, answers, cases
from cortexa.industry.register import register


def on(rocket: str, load: Load):
    r = register()
    return fit.choose(fit.spaces(r.get(rocket), r.fairings), load)


def test_real_pairs_are_judged_as_in_reality():
    """"Finished only when" of stage 1: none that goes there is refused, every one that is too large is, for its reason."""
    assert len(PAIRS) >= 25 and sum(p.goes for p in PAIRS) >= 19
    for p, a in answers():
        assert a is not None, p.what
        assert (a["state"] != "no") == p.goes, (p.what, a["reasons"])
        if not p.goes:
            assert a["reasons"][0]["state"] == "no" and "too wide" in a["reasons"][0]["text"], p.what
    assert sum(a["state"] == "fits" for p, a in answers() if p.goes) >= 12, "most real ones are clearly inside"
    assert all(c.agrees for c in cases())


def test_the_shell_of_mars_2020_has_its_36_mm():
    a = next(a for p, a in answers() if p.what.startswith("Mars 2020"))
    assert a["how"]["out_m"] / -2 == pytest.approx(0.036, abs=0.001)


def test_the_profile_is_followed_upwards():
    p = next(f for f in register().fairings if f["id"] == "ariane-6-long")["profile_mm"]
    assert fit.allowed(p, 3) == 4.6 and fit.allowed(p, 8) == 4.7 and fit.allowed(p, 14.327) == pytest.approx(3.45) and fit.allowed(p, 18.1) == 0
    assert fit.room(p, 3.45) == pytest.approx(14.327, abs=0.01)
    assert on("ariane-64", Load("x", 5000, 14.3, 3.45, cg_m=3))["state"] == "fits"
    assert on("ariane-64", Load("x", 5000, 14.6, 3.45, cg_m=3))["state"] == "no"
    assert on("ariane-64", Load("x", 5000, 15.2, 4.4, top_m=2.8, cg_m=3))["state"] == "fits", "narrower at the top"


def test_a_refusal_names_the_amount():
    a = on("falcon-9", Load("Your station", 9000, 5.0, 5.05))
    assert a["state"] == "no" and "40 cm too wide" in a["reasons"][0]["text"]
    a = on("electron", Load("Your satellite", 200, 2.2, 0.3))
    assert "too tall" in a["reasons"][0]["text"]


def test_corners_count():
    """A square of 3.4 m is 4.8 m from corner to corner."""
    assert on("falcon-9", Load("Box", 3000, 3, 3.4, 3.4))["state"] == "no"
    assert on("falcon-9", Load("Box", 3000, 3, 3.2, 3.2))["state"] == "fits"
    assert on("falcon-9", Load("Box", 3000, 3, 3.4, 3.4, exact=False))["state"] == "open", "of a real one only the box is known"


def test_many_are_stacked_and_the_greatest_number_is_named():
    a = on("falcon-9", Load("Sat", 8000, 0.5, 1.5, count=40))
    assert a["state"] == "fits" and a["how"]["per_layer"] * a["how"]["layers"] >= 40
    b = on("falcon-9", Load("Sat", 8000, 1.5, 2.0, count=40))
    assert b["state"] == "no" and "at most" in b["reasons"][0]["text"]
    n = b["how"]["most"]
    assert on("falcon-9", Load("Sat", 8000, 1.5, 2.0, count=n))["state"] == "fits"
    assert on("falcon-9", Load("Sat", 8000, 1.5, 2.0, count=n + 1))["state"] == "no"


def test_adapter_centre_of_mass_and_stiffness():
    base = Load("Tall", 14000, 9.0, 2.0, cg_m=4.5)
    a = on("falcon-9", base)
    assert a["state"] == "no" and "50 cm higher than allowed" in " ".join(r["text"] for r in a["reasons"])
    assert on("falcon-9", replace(base, cg_m=3.9))["state"] == "fits"
    assert on("falcon-9", replace(base, cg_m=None))["state"] == "open", "half the height is only taken, not known"
    a = on("falcon-9", replace(base, kg=25000, cg_m=1.0))
    assert a["state"] == "no" and "5,950 kg more" in " ".join(r["text"] for r in a["reasons"])
    a = on("falcon-9", replace(base, cg_m=3.0, lateral_hz=8))
    assert a["state"] == "no" and "10 Hz" in " ".join(r["text"] for r in a["reasons"])
    assert "8.5 g" in on("falcon-9", Load("Light", 1500, 2, 2))["loads"]


def test_without_a_size_nothing_is_refused():
    """A weight without form is left to the calculation of the flight, which says how many kilograms are missing."""
    assert on("falcon-9", Load("x", 35000))["state"] == "none"
    a = on("falcon-9", Load("Satellite with its panels out", 2000, 5, 17.5, 3, folded=False))
    assert a["state"] == "open" and "Enter its size folded" in a["reasons"][0]["text"]


def test_where_only_the_outside_is_known_the_answer_stays_open_between():
    assert on("h3-24l", Load("x", 3000, 5, 4.4))["state"] == "fits"
    assert on("h3-24l", Load("x", 3000, 5, 4.7))["state"] == "open"
    assert on("h3-24l", Load("x", 3000, 5, 4.9))["state"] == "no"
    assert on("starship-v3", Load("x", 3000, 5, 4.9)) is None, "nothing is published for the present Starship"


def test_no_prepared_flight_is_refused(client):
    """What the real programmes plan goes under the fairings they plan it for."""
    from cortexa.missions import ledger, tasks
    flights = client.app.state.services.flights
    seen = 0
    for key, t in tasks.TASKS.items():
        for leg in t.legs:
            p = leg.plan
            if not p or "rocket" not in p:
                continue
            craft = [q for c in p.get("craft") or [] for q in ledger.built(c)]
            a = flights.fits({k: p[k] for k in ("rocket", "payload_kg", "fairing", "size") if k in p} | ({"craft": craft} if craft else {}))
            assert a is None or a["state"] != "no", (key, a and a["reasons"])
            seen += 1
    assert seen > 40


@needs_data
def test_the_flight_is_refused_before_it_is_calculated(client):
    project = client.post("/api/projects", json={"name": "Fit"}).json()["id"]
    body = {"project_id": project, "plan": {"rocket": {"register": "falcon-9"}, "pad": {"place": "ccsfs", "pad": "slc-40"}, "payload_kg": 5000, "size": {"high_m": 6, "wide_m": 5.0}, "steps": []}}
    r = client.post("/api/flights/fly", json=body)
    assert r.status_code == 400
    said = r.json()["message"]
    assert said.startswith("It does not fit.") and "35 cm too wide" in said and "New Glenn" in said, said
    a = client.post("/api/flights/fit", json={k: v for k, v in body["plan"].items() if k in ("rocket", "payload_kg", "size")}).json()
    assert a["state"] == "no" and a["profile"][0][1] == 4646 and "New Glenn" in a["instead"]
