"""What an operation is made of: a place, a time, people, stores, hardware, supplies that arrive, and faults that are set (D-89)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.industry.register import register
from cortexa.operating import faults
from cortexa.operating.links import NETWORKS
from cortexa.operating.weather import MOST
from cortexa.proving import models
from cortexa.proving.form import PLACE, Field, Kind, Option
from cortexa.proving.judges import JUDGES, judge

BVAD = "NASA, Life Support Baseline Values and Assumptions (2022)"
STORES = (("oxygen", "Oxygen"), ("water", "Water"), ("food", "Food"), ("air", "Air against leaks"))

PLAN = Kind(
    "operation", "Operation", "A base with people, or a machine alone, run day by day.",
    (("aim", "Where and how long", "The place and the time. The operation has its own clock; the date of the world stays 31 December 2026."),
     ("crew", "People and contact", "How many live there, how long each one stays, and who listens on the Earth."),
     ("stores", "Stores on the first day", "Everything is used, won back, made and delivered day by day."),
     ("rules", "Rules of operation", "What is switched off first when electricity runs short.")),
    (
        *PLACE,
        Field("days", "aim", "Length", "days", 1, MOST, start=669.0, basis="published", source="One year of Mars has 668.6 Martian days", about="Martian days of 24 h 39 min on Mars, days of 24 h on the Moon."),
        Field("hour", "aim", "The first day begins at", "o'clock", 0, 23.99, start=6.0, basis="estimate", source="Sunrise", about="By the Sun over the place. On the Moon, 24 of these hours take a whole lunar day of 29.5 days."),
        Field("air", "aim", "Air of Mars", options=(
            Option("usual", "As in a usual year", "Mars year 30: no storm covers the whole planet."),
            Option("storm", "As in the year of the great storm", "Mars year 34, our year 2018: dust hid the Sun for weeks and ended Opportunity.")), start="usual", only=("body", ("mars",))),

        Field("people", "crew", "People", "", 0, 200, start=4.0, basis="estimate", source="Your choice", about="0 for a machine alone."),
        Field("stay", "crew", "Days that each one stays", "days", 1, 10000, start=540.0, basis="estimate", source="Your choice", about="For the radiation: a new crew begins from nothing."),
        Field("network", "crew", "Who listens on the Earth", options=tuple(Option(id, name) for id, (name, _) in NETWORKS.items()), start="dsn"),
        Field("silence", "crew", "Longest time without contact", "h", 0.01, 5000, start=24.0, basis="estimate", source="Your choice", about="The two weeks in which the Sun stands between Mars and the Earth are not counted. They are shown apart."),

        Field("oxygen_kg", "stores", "Oxygen", "kg", 0, 1e8, start=2900.0, basis="estimate", source="Four people for a year of Mars, by NASA's daily values"),
        Field("water_kg", "stores", "Water", "kg", 0, 1e8, start=2000.0, basis="estimate", source="Four people for a year of Mars, if nine tenths are won back"),
        Field("food_kg", "stores", "Food", "kg", 0, 1e8, start=7300.0, basis="estimate", source="Four people for a year of Mars, by NASA's daily values"),
        Field("air_kg", "stores", "Air against leaks", "kg", 0, 1e8, start=400.0, basis="estimate", source="Your choice"),

        Field("reserve", "rules", "Plants and charging stop when the battery falls below", "%", 0, 100, start=50.0, basis="estimate", source="Your choice", about="What people need to live is never switched off."),
    ),
)

# how each part is used from day to day, beyond what its own form says
HOW: dict[str, tuple[Field, ...]] = {
    "suit": (
        Field("walks", "how", "Walks in a week", "", 0, 7, start=2.0, basis="estimate", source="Your choice"),
        Field("pairs", "how", "People on each walk", "", 1, 50, start=2.0, basis="published", source="NASA sends nobody out alone"),
    ),
    "rover": (
        Field("ready", "how", "A drive begins only with a battery of at least", "%", 0, 100, start=60.0, basis="estimate", source="Your choice"),
        Field("settles", "how", "Light lost to dust each day", "%", 0, 5, start=0.2, basis="published", source="Lorenz and others 2021: typical on Mars", only=("source", ("solar",))),
        Field("wiped", "how", "Days between two cleanings", "days", 0, 20000, start=100.0, basis="estimate", source="Your choice", only=("source", ("solar",)), about="0: never. No rover on Mars could clean its panels; now and then the wind did."),
    ),
    "plant": (
        Field("to", "how", "Its oxygen goes to", options=(Option("people", "The store of the people"), Option("tank", "A tank of its own", "For a rocket.")), start="people"),
    ),
    "habitat": (), "power": (), "relay": (),
}
WAYS = {k: Kind(k, JUDGES[k].KIND.name, "", (("how", "How it is used", ""),), f) for k, f in HOW.items()}
MOST_PARTS = 12


# -- plans to begin from ---------------------------------------------------------------------------------------------------------------
# Every value stays the owner's to change. Sizes that are not published are chosen so that the plan holds, and are marked as estimates.
SUIT = {"heater": 200.0, "battery": 2500.0}
OUTLINES: dict[str, dict[str, Any]] = {
    "mars-base": {
        "name": "A base for four people on Mars", "about": "Jezero, one year of Mars: a habitat, three solar power stations, suits, a rover, and a relay satellite.",
        "values": {"body": "mars", "place": "Jezero", "lat": 18.4446, "lon": 77.4508, "days": 669.0},
        "parts": (("habitat", "usual", "Habitat", 1, {}, {}), ("power", "usual", "Solar power station", 3, {"area": 120.0, "battery": 80000.0, "warm_kg": 300.0}, {}),
                  ("suit", "usual", "Suit", 4, SUIT, {}), ("rover", "usual", "Rover", 1, {}, {}), ("relay", "model:mro", "", 1, {}, {})),
    },
    "moon-base": {
        "name": "A base for four people at the south pole of the Moon", "about": "One year on a ridge beside Shackleton crater: a habitat, a small reactor, suits, a rover that is charged at the base, and a relay satellite.",
        "values": {"body": "moon", "place": "Ridge beside Shackleton", "lat": -89.45, "lon": -137.3, "days": 365.0, "hour": 9.0, "stay": 180.0, "silence": 12.0,
                   "oxygen_kg": 1000.0, "water_kg": 900.0, "food_kg": 2300.0, "air_kg": 100.0},
        "supplies": ({"day": 180, "oxygen": 800.0, "water": 800.0, "food": 1900.0, "air": 50.0},),
        "parts": (("habitat", "usual", "Habitat", 1, {"heater": 8000.0, "through": 0.1, "cover_cm": 100.0}, {}), ("power", "usual", "Reactor", 2, {"source": "reactor", "battery": 30000.0, "warm_kg": 300.0, "heater": 600.0, "radiator": 56.0}, {}),
                  ("suit", "usual", "Suit", 4, SUIT, {}), ("rover", "usual", "Rover", 1, {"source": "none", "heater": 400.0}, {}), ("relay", "usual", "Relay satellite", 1, {}, {})),
    },
    "rover-alone": {
        "name": "A rover alone on Mars", "about": "Curiosity's figures at Jezero, through one year of Mars.",
        "values": {"body": "mars", "place": "Jezero", "lat": 18.4446, "lon": 77.4508, "days": 669.0, "people": 0.0},
        "parts": (("rover", "model:curiosity", "", 1, {}, {}),),
    },
    "empty": {"name": "An empty plan", "about": "You add every part yourself.", "values": {}, "parts": ()},
}


def outline(id: str) -> dict[str, Any]:
    """A plan to begin from, not yet cleaned."""
    o = OUTLINES.get(id)
    if o is None:
        raise CortexaError("There is no such plan to begin from.")
    parts = [{"id": f"p{k + 1}", "kind": kind, "source": source, "name": name, "count": count, "values": {**usual(kind), **{"body": o["values"].get("body", "mars")}, **values}, "how": how}
             for k, (kind, source, name, count, values, how) in enumerate(o["parts"])]
    return {"values": PLAN.begin() | o["values"], "parts": parts, "supplies": [dict(s) for s in o.get("supplies", ())], "faults": [], "drill": 0}


Found = tuple[str, str, dict[str, Any], tuple[str, ...], list[str]]  # kind, name, values, checks that cannot be made, what is said about it


def usual(kind: str) -> dict[str, Any]:
    return judge(kind).KIND.begin()


def part(id: str, kind: str, source: str, name: str, values: dict[str, Any], count: float = 1, how: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"id": id, "kind": kind, "source": source, "name": name, "count": count, "values": values, "how": WAYS[kind].begin() | (how or {}), "leave": [], "said": []}


def real(kind: str, model: str) -> Found:
    """Real hardware in the terms of its kind. What is not published is filled as in the proving ground, and said."""
    j = judge(kind)
    if model not in j.KIND.models:
        raise CortexaError("That hardware cannot take part in an operation yet.")
    values, leave, said = models.beside(j.KIND, model, usual(kind))
    return kind, register().get(model)["name"], values, tuple(leave), list(said)


def clean(plan: dict[str, Any], version: Callable[[str], Found]) -> dict[str, Any]:
    """A plan within what it can be. `version`: looks up a saved invention of the owner's."""
    values = PLAN.clean({**PLAN.begin(), **(plan.get("values") or {})})
    where = {k: values.get(k) for k in ("body", "place", "lat", "lon")}
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in (plan.get("parts") or [])[:MOST_PARTS + 1]:
        what, _, which = str(p.get("source") or "usual").partition(":")
        if what == "version":
            kind, name, own, leave, said = version(which)
        elif what == "model":
            kind, name, own, leave, said = real(str(p.get("kind")), which)
        else:
            k = judge(str(p.get("kind"))).KIND
            kind, name, own, leave, said = k.id, " ".join(str(p.get("name") or k.name).split())[:60] or k.name, k.clean({**k.begin(), **(p.get("values") or {})}), (), []
        id = str(p.get("id") or "")
        if not id or id in seen or not id.isalnum() or len(id) > 12:
            id = next(f"p{k}" for k in range(1, 100) if f"p{k}" not in seen)
        seen.add(id)
        try:
            count = float(p.get("count") or 1)
        except (TypeError, ValueError):
            count = 0.0
        if not 1 <= count <= 1000 or count != int(count):
            raise CortexaError("How many there are must be a whole number between 1 and 1,000.")
        same = sum(1 for x in out if x["name"].split(" ·")[0] == name)
        out.append({"id": id, "kind": kind, "source": p.get("source") or "usual", "name": f"{name} · {same + 1}" if same else name, "count": int(count), "values": own | {k: x for k, x in where.items() if x is not None},
                    "how": WAYS[kind].begin() | WAYS[kind].clean(p.get("how") or {}), "leave": list(leave), "said": said})
    if len(out) > MOST_PARTS:
        raise CortexaError(f"An operation can have {MOST_PARTS} parts at most.")
    days = values.get("days") or MOST

    def day(x: Any) -> int:
        try:
            d = int(x)
        except (TypeError, ValueError):
            raise CortexaError("A day is needed.") from None
        if not 0 <= d < MOST:
            raise CortexaError(f"The day must lie between 0 and {MOST - 1}.")
        return d

    def amount(x: Any, what: str, most: float = 1e8) -> float:
        try:
            a = float(x or 0)
        except (TypeError, ValueError):
            raise CortexaError(f"{what}: a number is needed.") from None
        if not 0 <= a <= most:
            raise CortexaError(f"{what} must lie between 0 and {most:,.0f}.")
        return a

    supplies = sorted(({"day": day(s.get("day")), **{k: amount(s.get(k), n) for k, n in STORES}} for s in (plan.get("supplies") or [])[:60]), key=lambda s: s["day"])
    known = {p["id"]: p for p in out}
    set_: list[dict[str, Any]] = []
    for f in (plan.get("faults") or [])[:12]:
        p = known.get(f.get("part"))
        if p is None:
            continue  # the part has been taken away, and its fault with it
        what = faults.of(p, f.get("fault"))
        size = f.get("size")
        set_.append({"day": day(f.get("day")), "part": p["id"], "fault": what.id, "size": what.usual if size is None else what.within(size), "lasts": int(amount(f.get("lasts"), "Length of the fault", MOST))})
    try:
        number = int(plan.get("drill") or 0)
    except (TypeError, ValueError):
        number = 0
    return {"values": values, "parts": out, "supplies": supplies, "faults": sorted(set_, key=lambda f: f["day"]), "days": int(days), "drill": min(max(number, 0), 999)}


def lacking(plan: dict[str, Any]) -> list[str]:
    """What keeps the operation from being calculated."""
    v, parts = plan["values"], plan["parts"]
    out = [f"{f.name}: still empty." for f in PLAN.missing(v)]
    kinds = {p["kind"] for p in parts}
    if not parts:
        out.append("Add at least one part: a rover, or a habitat with a power station.")
    if v.get("people") and "habitat" not in kinds:
        out.append("People need a habitat.")
    if "habitat" in kinds and not v.get("people"):
        out.append("The habitat is empty: enter how many people live in it, or take it away.")
    if kinds & {"suit"} and not v.get("people"):
        out.append("Suits need people.")
    if "plant" in kinds and not kinds & {"power", "habitat"}:
        out.append("An oxygen plant needs a power station.")
    for p in parts:
        k = judge(p["kind"]).KIND
        lacks = [f.name.lower() for f in k.missing(p["values"]) if f.id not in getattr(judge(p["kind"]), "OPEN", {})]
        if lacks:
            out.append(f"{p['name']}: not known: {', '.join(lacks)}.")
    return out
