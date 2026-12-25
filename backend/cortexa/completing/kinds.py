"""The four kinds of real things that the owner can complete. Each says how it is read, judged, tested and where it is used afterwards."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cortexa.completing import suits
from cortexa.completing.suit_full import place as suit_place
from cortexa.core.errors import CortexaError
from cortexa.gaps import craft_full, craft_options, craft_ranges, craft_trial, crafts, options, trial
from cortexa.gaps import facts as F
from cortexa.gaps import ranges as G
from cortexa.gaps.options import Option
from cortexa.gaps.pads import pads
from cortexa.gaps.quick import most
from cortexa.gaps.stages import NAMES, Slot, every, filled, read, told
from cortexa.industry.register import FIGURES, Register, register
from cortexa.simulation import stations

ALWAYS = [
    "A published fact can prove a part wrong. It cannot prove one right: other parts may agree with the same facts just as well.",
    "The register never changes. What you complete is yours, not the real one.",
]


@dataclass(slots=True)
class Look:
    """Everything that can be said at once about a thing and the figures put into it."""

    ranges: G.Answer
    before: dict[str, G.Prior]
    facts: list[F.Fact] = field(default_factory=list)
    word: str = "incomplete"
    text: str = ""
    ignored: tuple[str, ...] = ()


class Kind:
    """What the page and the service ask of every kind."""

    id, word, group = "", "", ""
    whole, parts_word, use = "The whole thing", "Its parts", ""  # headings, and what is done with a finished one
    method, assumptions, limits = "", list[str](), list[str]()

    def things(self) -> list[Any]:
        raise NotImplementedError

    def left_out(self) -> list[dict[str, str]]:
        return []

    def read(self, entry: str) -> Any:
        raise NotImplementedError

    def look(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]]) -> Look:
        raise NotImplementedError

    def explore(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]], free: tuple[str, ...]) -> G.Answer:
        raise NotImplementedError

    def offer(self, x: Any, slot: Slot, used: dict[str, float], tests: list[dict[str, Any]], own: list[dict[str, Any]]) -> tuple[G.Range, list[Option]]:
        raise NotImplementedError

    def prior(self, x: Any, slot: Slot) -> G.Prior:
        raise NotImplementedError

    def pieces(self, x: Any) -> list[dict[str, Any]]:
        """The parts as the page draws them, from the lowest up, each with what is published."""
        raise NotImplementedError

    def trust(self) -> dict[str, Any]:
        raise NotImplementedError

    def trust_row(self, x: Any, slot: Slot, used: dict[str, float]) -> dict[str, Any] | None:
        return next((r for r in self.trust()["rows"] if r["key"] == slot.key), None)

    def place(self, x: Any) -> dict[str, Any]:
        """Where the full test takes place."""
        return {"name": "", "at": ""}

    def inputs(self, x: Any) -> dict[str, Any]:
        """What the full test needs beyond the figures."""
        return {}

    def said(self, x: Any) -> str:
        """What is published of the way or the day by which it is judged."""
        return ""

    def cures(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Which single part could be changed so that nothing contradicts any more, and to what: the next step on the way."""
        out = []
        open_ = tuple(s.id for s in x.open if s.id not in used)
        for s in x.slots:
            if s.id not in used:
                continue
            a = self.explore(x, {k: v for k, v in used.items() if k != s.id}, tests, (s.id, *open_))
            r = next(r for r in a.ranges if r.slot.id == s.id)
            if r.low is not None and r.high is not None and not r.low * 0.999 <= used[s.id] <= r.high * 1.001:
                out.append({"slot": s.id, "name": s.name, "stage": self.where(x, s), "now": told(used[s.id], s.key), "low": told(G.neat(r.low), s.key), "high": told(G.neat(r.high), s.key), "middle": G.neat(r.middle or r.low), "way": "less" if used[s.id] > r.high else "more"})
        return out

    def where(self, x: Any, s: Slot) -> str:
        return ""

    @staticmethod
    def aside(facts: list[F.Fact], names: dict[str, str], ignored: tuple[str, ...]) -> None:
        """A published figure that contradicts the other published ones judges nobody. It is still shown."""
        for f in facts:
            if names.get(f.id) in ignored and f.state == "contradicts":
                f.state, f.means = "unknown", "This published figure contradicts the other published figures of the same thing, so it is not counted. " + f.means


def _known(figures: dict[str, Any], x: Any, stage: int, r: Register, skip: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    return [{"key": k, "name": NAMES.get(k, FIGURES.get(k, (k, ""))[0]), "text": told(float(f["value"]), k), "basis": f["basis"], "note": f.get("note", ""), "source": r.sources.get(f.get("source", ""), {}).get("title", "")}
            for k, f in figures.items() if isinstance(f.get("value"), (int, float)) and x.slot(f"{stage}.{k}") is None and k not in skip]


# -- rockets ---------------------------------------------------------------------------------------------------------------------------------

class Rockets(Kind):
    id, word, group = "rocket", "rocket", "Rockets"
    whole, parts_word, use = "The whole rocket", "Its parts", "Fly it"
    method = "Climb of the completed rocket to every orbit with a published payload, compared with what is published of the whole rocket"
    assumptions = [
        "The rocket flies to its end; nothing is kept back for a return.",
        "Where the register names no mass for the nose, 72 kg for each square metre of its width are taken, as in Falcon 9.",
        "The transfer to the geostationary height is one burn of the last stage from a low orbit in the plane of the pad.",
    ]
    limits = [ALWAYS[0], "How often a false part goes unnoticed is measured on rockets whose parts are known, and stands on the page. For empty masses it is most of the time.",
              "What the parts are made of, how they are joined and whether they would survive the flight is not calculated.", ALWAYS[1]]

    def things(self) -> list[Any]:
        return [x for x in every() if not x.entry.get("air_launched") and x.slots]

    def left_out(self) -> list[dict[str, str]]:
        return [{"id": x.id, "name": x.entry["name"], "why": "It starts from an aircraft high in the air. Cortexa calculates starts from the ground only."} for x in every() if x.entry.get("air_launched")]

    def read(self, entry: str) -> Any:
        x = read(entry)
        if not x.stages:
            raise CortexaError("The register names no stages for this rocket.")
        if x.entry.get("air_launched"):
            raise CortexaError(f"{x.entry['name']} starts from an aircraft high in the air. Cortexa calculates starts from the ground only.")
        return x

    @staticmethod
    def _offset(tests: list[dict[str, Any]]) -> tuple[float, bool]:
        """What the last full test of this rocket showed beyond the quick estimate. It holds for its neighbours too."""
        last = next((t for t in tests if (t["metrics"].get("loads") or {}).get("leo")), None)
        return (float(last["metrics"].get("offset") or 0.0), True) if last else (0.0, False)

    def look(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]]) -> Look:
        lat = G.latitude(x, pads())
        without = G.consistent(x, lat)
        offset, exact = self._offset(tests)
        out = Look(G.explore(x, used, lat, offset=offset, without=without, exact=exact), G.priors(x), ignored=without)
        one = G.one(x, used, lat)
        if one is not None:
            loads = {k: float(most(one, k, offset)[0]) for k in F.orbits(x, lat) or ["leo"]}
            out.facts = F.judge(x, one, loads, used, exact=exact)
            self.aside(out.facts, {"mass": G.WHOLE} | {k: f"the published {n[0].lower() + n[1:]}" for k, (_, n) in F.NAMES.items()}, without)
            for f in out.facts:
                if exact and f.id in F.NAMES:
                    f.name = f"{F.NAMES[f.id][1]}, first estimate"
        out.word, out.text = F.verdict(out.facts, len([s for s in x.open if s.id not in used]))
        return out

    def explore(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]], free: tuple[str, ...]) -> G.Answer:
        lat = G.latitude(x, pads())
        offset, exact = self._offset(tests)
        return G.explore(x, used, lat, offset=offset, without=G.consistent(x, lat), exact=exact, free=free, many=1024)

    def offer(self, x: Any, slot: Slot, used: dict[str, float], tests: list[dict[str, Any]], own: list[dict[str, Any]]) -> tuple[G.Range, list[Option]]:
        lat = G.latitude(x, pads())
        offset, exact = self._offset(tests)
        return options.offer(x, slot, used, lat, own=own, without=G.consistent(x, lat), offset=offset, exact=exact)

    def prior(self, x: Any, slot: Slot) -> G.Prior:
        return G.priors(x)[slot.id]

    def pieces(self, x: Any) -> list[dict[str, Any]]:
        r = register()
        return [{"name": s.name, "role": s.role, "count": s.count, "engines": s.engines, "engine": r.entries[s.engine]["name"] if s.engine in r.entries else "", "engine_id": s.engine,
                 "about": "" if s.engine else "Solid motor" if s.propellants == "solid" else f"{s.engines} {'engine' if s.engines == 1 else 'engines'} without an entry in the register", "known": _known(s.figures, x, i, r, ("diameter_m", "length_m", "thrust_peak_sl_n"))}
                for i, s in enumerate(x.stages)]

    def where(self, x: Any, s: Slot) -> str:
        return x.stages[s.stage].name if s.stage >= 0 else ""

    def trust(self) -> dict[str, Any]:
        t = trial.told()
        return t | {"things": t["rockets"]}

    def place(self, x: Any) -> dict[str, Any]:
        own = [p for p in pads() if x.id in p["rockets"]]
        return min(own, key=lambda p: abs(p["lat"])) if own else {"name": "a place at 28.6° north", "at": "no pad is published", "lat": G.PLACE, "lon": -80.6}

    def inputs(self, x: Any) -> dict[str, Any]:
        return {"pad": self.place(x)}


# -- landers and ships -------------------------------------------------------------------------------------------------------------------------

ROLE = {"lander": "stage", "ascent": "stage", "cone": "stage", "capsule": "stage", "service": "core", "trunk": "core"}


class Crafts(Kind):
    use = "Fly it"
    method = "The way that the real one has to fly, second by second with the flight core, and what is left in its tanks"
    parts_word = "Its parts"
    limits = [ALWAYS[0], "Little is published of landers and ships, so there are few judges: often only the whole mass and the way that must be flown.",
              "How often a false part goes unnoticed is measured on craft whose parts are known, and stands on the page. The limits were drawn from the same craft, so true figures pass by design.",
              "Corrections on the way, turning, propellant that boils off and what is held back for safety are not counted. Real craft need them, and have therefore more to spare than nothing.",
              "What the parts are made of and whether they would survive is not calculated.", ALWAYS[1]]
    assumptions = [
        "A strong stage throws the craft on its way, or takes it to where its own work begins: its rocket is another matter.",
        "The way to the Moon takes four days, into an orbit 100 km high. A landing follows the curve of the Apollo lunar module.",
        "Near Mars only the last part is flown, from where the parachute lets go. Shell and parachute weigh the same share as those of Perseverance.",
        "What a lander brings down is counted with it all the way.",
    ]

    def __init__(self, id: str) -> None:
        self.id = self.word = id
        self.group, self.whole = ("Landers", "The whole lander") if id == "lander" else ("Ships", "The whole ship")

    def things(self) -> list[Any]:
        return [c for c in crafts.every() if c.entry["kind"] == self.id and c.slots]

    def left_out(self) -> list[dict[str, str]]:
        return [x | {"why": "Hardly anything is published of it: neither its mass nor how it is divided."} for x in crafts.without_way() if register().get(x["id"])["kind"] == self.id]

    def read(self, entry: str) -> Any:
        c = crafts.read(entry)
        if not c.way:
            raise CortexaError(f"So little is published of {c.entry['name']} that nothing could be judged.")
        return c

    def look(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]]) -> Look:
        without = craft_ranges.ignored(x.id)
        out = Look(craft_ranges.explore(x, used, without=without), craft_ranges.priors(x), craft_ranges.judge(x, used), ignored=without)
        self.aside(out.facts, {"mass": craft_ranges.WHOLE, "change": craft_ranges.CHANGE, "throw": craft_ranges.THROW, "way": craft_ranges.WAY}, without)
        out.word, out.text = F.verdict(out.facts, len([s for s in x.open if s.id not in used]), thing=self.word)
        return out

    def explore(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]], free: tuple[str, ...]) -> G.Answer:
        return craft_ranges.explore(x, used, free=free, many=1024, without=craft_ranges.ignored(x.id))

    def offer(self, x: Any, slot: Slot, used: dict[str, float], tests: list[dict[str, Any]], own: list[dict[str, Any]]) -> tuple[G.Range, list[Option]]:
        return craft_options.offer(x, slot, used, own=own, without=craft_ranges.ignored(x.id))

    def prior(self, x: Any, slot: Slot) -> G.Prior:
        return craft_ranges.priors(x)[slot.id]

    def pieces(self, x: Any) -> list[dict[str, Any]]:
        r = register()
        liquids = {"nto/mmh": "Two liquids that light by themselves", "nto/udmh": "Two liquids that light by themselves", "monopropellant": "One liquid over a catalyst", "lox/ch4": "Oxygen and methane", "lox/lh2": "Oxygen and hydrogen", "other": "Liquids that keep at room temperature"}
        out = [{"name": p.name, "role": ROLE.get(p.look, "stage"), "count": 1, "engines": 1, "engine": "", "engine_id": "", "about": "No engine of its own on this way" if p.passive else liquids[craft_ranges.propellants(x)],
                "known": _known(p.figures, x, i, r, ("diameter_m", "tower_kg"))} for i, p in enumerate(x.parts)]
        extra = []
        if x.load:
            extra.append({"key": "load", "name": "Load that it carries", "text": told(x.load, "dry_mass_kg"), "basis": "published", "note": "", "source": ""})
        if x.mass:
            extra.append({"key": "whole", "name": "Mass of the whole craft", "text": told(x.mass, "dry_mass_kg"), "basis": "published", "note": "", "source": ""})
        out[-1]["known"] += extra
        return out

    def where(self, x: Any, s: Slot) -> str:
        return x.parts[s.stage].name if len(x.parts) > 1 else ""

    def trust(self) -> dict[str, Any]:
        return craft_trial.told()

    def trust_row(self, x: Any, slot: Slot, used: dict[str, float]) -> dict[str, Any] | None:
        pair = {"propellant_kg": "dry_mass_kg", "dry_mass_kg": "propellant_kg"}.get(slot.key)
        twin = x.slot(f"{slot.stage}.{pair}") if pair else None
        both = twin is not None and twin.state == "open"  # with both masses open only their sum is known, and the test is another one
        return next((r for r in self.trust()["rows"] if r["key"] == ("divided" if both else slot.key)), None)

    def place(self, x: Any) -> dict[str, Any]:
        s = craft_full.visits(x)
        if s:
            return {"name": register().get(s)["name"], "at": "in Earth orbit"}
        site = x.way.get("site")
        return {"name": register().get(site)["name"], "at": "Mars" if x.way["start"] == "mars" else "the Moon"} if site else {"name": "an orbit of the Moon" if any(g["do"] == "stop" for g in x.legs) else "no way that can be calculated", "at": ""}

    def inputs(self, x: Any) -> dict[str, Any]:
        s = craft_full.visits(x)
        return {"station": stations.craft(s)} if s else {}

    def said(self, x: Any) -> str:
        return str(x.way.get("said") or "")


# -- suits ----------------------------------------------------------------------------------------------------------------------------------

class Suits(Kind):
    id, word, group = "suit", "suit", "Suits"
    whole, parts_word, use = "The working day", "Its other figures", "Take it to the proving ground"
    method = "The published working day at its own place, minute by minute, with the calculations of the proving ground"
    assumptions = [
        "The wearer works at one steady rate. Garment and pack share the mass as in suits where both are known.",
        "Insulation, outer surface and colours are those of the station suit, because those of other suits are not published.",
        "Outside a station the Sun shines for 57 of every 93 minutes and the Earth lies below.",
    ]
    limits = [ALWAYS[0], "Only what runs out can be judged: oxygen, clean breath, cooling water and battery. Mass, pressure and leak hardly have a judge.",
              "Only three suits have published figures that the test could be tried on, and its limits were drawn from them.",
              "Joints, gloves, comfort, wear and decompression are not calculated. Strength is left out, because no fabric strength of a real suit is published.", ALWAYS[1]]

    def things(self) -> list[Any]:
        return [s for s in suits.every() if s.slots]

    def left_out(self) -> list[dict[str, str]]:
        return [x | {"why": "It breathes and cools through a hose from the ship, so nothing runs out in the suit itself."} for x in suits.without_day()]

    def read(self, entry: str) -> Any:
        s = suits.read(entry)
        if not s.day:
            raise CortexaError(f"{s.entry['name']} breathes and cools through a hose from the ship, so nothing runs out in the suit itself.")
        return s

    def look(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]]) -> Look:
        out = Look(suits.explore(x, used), {s.id: suits.prior(x, s) for s in x.slots}, suits.judge(x, used))
        out.word, out.text = F.verdict(out.facts, len([s for s in x.open if s.id not in used]), thing="suit")
        return out

    def explore(self, x: Any, used: dict[str, float], tests: list[dict[str, Any]], free: tuple[str, ...]) -> G.Answer:
        return suits.explore(x, used, free=free, many=1024)

    def offer(self, x: Any, slot: Slot, used: dict[str, float], tests: list[dict[str, Any]], own: list[dict[str, Any]]) -> tuple[G.Range, list[Option]]:
        return suits.offer(x, slot, used)

    def prior(self, x: Any, slot: Slot) -> G.Prior:
        return suits.prior(x, slot)

    def pieces(self, x: Any) -> list[dict[str, Any]]:
        r = register()
        known = _known(x.entry["figures"], x, 0, r, ("life_years", "umbilical_m"))
        rows = {id: keys for id, _, keys in suits.GROUPS}
        used = {k for keys in rows.values() for k in keys}
        methods = {"lioh": "Lithium hydroxide", "metox": "Metal oxide, baked out", "swing": "Beds that swap", "sublimator": "Ice that turns to vapour", "membrane": "Water through a membrane", "pumped": "Membrane with a pump"}
        about = {"body": x.said_place(), "breath": methods[x.day["co2"]], "heat": methods[x.day["cooler"]], "power": ""}
        return [{"name": name, "role": "stage", "count": 1, "engines": 1, "engine": "", "engine_id": "", "about": about[id], "keys": list(rows[id]), "known": [k for k in known if k["key"] in rows[id] or id == "body" and k["key"] not in used]} for id, name, _ in suits.GROUPS]

    def trust(self) -> dict[str, Any]:
        return suits.trial()

    def place(self, x: Any) -> dict[str, Any]:
        name, where = suit_place(x)
        return {"name": name, "at": {"moon": "the Moon", "mars": "Mars"}.get(str(where.get("body")), "in Earth orbit")}

    def said(self, x: Any) -> str:
        return str(x.day.get("said") or "")


KINDS: dict[str, Kind] = {k.id: k for k in (Rockets(), Crafts("lander"), Crafts("ship"), Suits())}


def kind_of(entry: str) -> Kind:
    k = KINDS.get(register().get(entry)["kind"])
    if k is None:
        raise CortexaError("Only rockets, landers, ships and suits can be completed.")
    return k


__all__ = ["KINDS", "Kind", "Look", "filled", "kind_of"]
