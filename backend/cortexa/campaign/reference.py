"""Starship as it really flew, and the way to the Moon, against what comes out here (D-114)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from cortexa.campaign import depot, flown, objectives
from cortexa.core.cases import Case

PAGES = "SpaceX, mission pages and updates of flights 12 to 16"
NRHO = "NASA, near-rectilinear halo orbit: approximate speed changes of a lander"
SAID = "Published: 4 to 8 (Musk), about 10 (SpaceX), 14 (bid), 16 (GAO), up to 22 (safety panel)"


@lru_cache(maxsize=1)
def story() -> dict[str, Any]:
    return dict(json.loads((Path(__file__).parent / "starship.json").read_text()))


def scored() -> list[dict[str, Any]]:
    """Every published objective with the outcome that was read and the one that the rule gives."""
    return [o | {"flight": f["n"], "ours": objectives.rule(o["kind"], o["facts"], o.get("value"))} for f in story()["flights"] for o in f["objectives"]]


@lru_cache(maxsize=1)
def tanker_kg() -> float:
    """What a tanker brings that comes home with its booster: calculated climb to 300 km without a load, less what the ship keeps for its return."""
    from cortexa.flight.ascent import Goal, Pad, Problem, refine, tell
    from cortexa.flight.plan import rocket
    from cortexa.industry.register import register
    v = rocket({"entry": register().get("starship-v3"), "keep": {"0": 250000, "1": 20000}}, 0.0, fairing=False)
    p = Problem(v, Pad("earth", 28.608, -80.604, 5), Goal(300e3, 28.6), again=False)
    return float(tell(p, refine(p, p.begin())[0], 0).margin_kg)


def engine_out() -> bool:
    """Flight 14: one of the ship's six engines stops early. Does it still reach its orbit?"""
    from cortexa.flight import built
    from cortexa.flight.ascent import Goal, Pad, Problem, refine, tell
    from cortexa.flight.plan import rocket
    from cortexa.industry.register import register
    v = rocket({"entry": register().get("starship-v3"), "keep": {"0": 250000, "1": 20000}}, 50000.0, fairing=False)
    p = Problem(v, Pad("earth", 25.997, -97.155, 5), Goal(200e3, 26.4), again=False)
    plan = tell(p, refine(p, p.begin())[0], 0)
    return bool(plan.ok and built.fly(plan, built.apply(v, {"stages": {"1": {"loses": [0.6, 5 / 6]}}}), None).ok)


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    rows = scored()
    each = tanker_kg()
    out = [Case("ss-score", "Starship, flights 12 to 16", "Objectives scored as they were published, of 24", 24, sum(r["ours"] == r["outcome"] for r in rows), "", 0.5, PAGES, "The rule that scores your flights, applied to what was read of the real ones. The outcomes were read, not calculated."),
           Case("ss-engine", "Starship, flight 14", "Reaches its orbit though one of six engines stops early", 1, float(engine_out()), "", 0.1, PAGES, "1: yes. When the engine stopped is not published; 60 percent of its burn are taken.")]
    for loss in (0.05, 0.5):
        n = depot.fill(1200e3, each, 6, loss)["tankers"]
        out.append(Case(f"depot-{loss:g}", "Depot for a lunar Starship of 1,200 t of propellant, a tanker every 6 days", f"Tankers, if {loss:g} percent boil away each day", 13, float(n or 99), "", 9, SAID, f"Inside the published range of 4 to 22. A tanker brings {each / 1000:,.0f} t as calculated here; the makers state about 100 t."))
    return out + flown.cases(story()["flights"])
