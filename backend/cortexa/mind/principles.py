"""Principles that help a store that is too cold, too hot, too empty, too slow (D-127).

Each one only says which blocks it adds and which sizes are open. Whether it helps, and how large it must be, is always calculated.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from cortexa.laboratory import matter
from cortexa.laboratory.known import does, store

COLD, HOT = ("body", "at_least"), ("body", "at_most")
EMPTY, FULL = ("tank", "at_least"), ("tank", "at_most")
POWER, SPEED, FAST = ("bus", "at_least"), ("mover", "at_least"), ("mover", "at_most")


@dataclass
class Need:
    """What is wrong with one store, and with what the machine has."""

    m: dict[str, Any]
    at: str  # the store
    watt: float  # power of the order that matters here
    goal: dict[str, Any]

    def ids(self, kind: str, but: str = "") -> list[str]:
        return [s["id"] for s in self.m["stores"] if s["kind"] == kind and s["id"] != but]

    def store(self, id: str) -> dict[str, Any]:
        return next(s for s in self.m["stores"] if s["id"] == id)

    @property
    def seconds(self) -> float:
        return self.m["hours"] * 3600

    @property
    def sun(self) -> float:
        a = self.m["around"]
        return a["sun"] * a["lit"] / 100

    @property
    def air(self) -> bool:
        return self.m["around"]["air_pa"] > 0


@dataclass
class Idea:
    adds: list[dict[str, Any]]  # stores
    does: list[dict[str, Any]]  # processes
    sizes: list[tuple[str, str, float, float]]  # id, value, from, to
    joins: dict[str, dict[str, str]] = field(default_factory=dict)  # ports of present processes that are set


@dataclass(frozen=True)
class Principle:
    id: str
    name: str
    helps: tuple[tuple[str, str], ...]
    says: str
    real: tuple[str, ...]  # entries of the register that use it
    make: Callable[[Need], list[Idea]]


def _w(n: Need, id: str, value: str = "watt", low: float = 0.05, high: float = 30.0, each: float = 1.0) -> tuple[str, str, float, float]:
    return id, value, n.watt / each * low, n.watt / each * high


def _heater(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "heater", "Heater", ports={"bus": b, "body": n.at}, watt=n.watt, until=n.goal["value"] + 4)], [_w(n, "n1")]) for b in n.ids("bus")]


def _isotope(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "nuclear", "Heat of a radioisotope", ports={"body": n.at}, watt=n.watt, half=87.7)], [_w(n, "n1")])]


def _waste(n: Need) -> list[Idea]:
    out = []
    for p in n.m["processes"]:
        for port in ("waste", "warms"):
            if p["kind"] in ("motor", "ion", "brake") and port == "waste" or p["kind"] in ("turn", "press", "load") and port == "warms":
                if p["ports"].get(port) != n.at:
                    out.append(Idea([], [], [], {p["id"]: {port: n.at}}))
    return out


def _mirror(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "mirror", "Mirrors", ports={"body": n.at}, m2=1, share=80)], [_w(n, "n1", "m2", each=n.sun * 0.8)])] if n.sun > 0 else []


def _stock(n: Need) -> list[Idea]:
    """Warmth kept from the day in a melting block."""
    if n.sun <= 0:
        return []
    melts = n.goal["value"] + 15
    kg = n.watt * n.seconds / 200e3
    return [Idea([store("n0", "body", "Melting block", kg=kg, cp=2000, t0=melts, bears=melts + 120, melts=melts, latent=200)],
                 [does("n1", "mirror", "Mirrors on the block", ports={"body": "n0"}, m2=1, share=80), does("n2", "conduct", "Heat strap", ports={"from": "n0", "to": n.at}, wk=n.watt / 10)],
                 [("n0", "kg", kg * 0.02, kg * 3), _w(n, "n1", "m2", 0.3, 20, n.sun * 0.8), _w(n, "n2", "wk", 0.1, 10, 10)])]


def _radiator(n: Need) -> list[Idea]:
    t = n.goal["value"]
    return [Idea([], [does("n1", "radiate", "Radiator", ports={"body": n.at}, m2=1, emits=0.88, takes=0.1, seen=10)], [_w(n, "n1", "m2", 0.1, 30, 5e-8 * t**4)])]


def _boil(n: Need) -> list[Idea]:
    if n.air and n.m["around"]["air_pa"] > 5000:
        return []
    flow = n.watt * 3600 / 2.5e6
    return [Idea([store("n0", "tank", "Cooling water", "H2O", kg=flow * n.m["hours"], room=1e6)], [does("n1", "boil", "Evaporator", ports={"tank": "n0", "body": n.at}, flow=flow, latent=2500, above=max(n.goal["value"] - 4, 274))],
                 [("n0", "kg", flow * n.m["hours"] * 0.1, flow * n.m["hours"] * 20), ("n1", "flow", flow * 0.2, flow * 30)])]


def _wax(n: Need) -> list[Idea]:
    melts = n.goal["value"] - 12
    kg = n.watt * n.seconds / 200e3
    return [Idea([store("n0", "body", "Block of wax", kg=kg, cp=2000, t0=melts - 5, bears=melts + 80, melts=melts, latent=200)], [does("n1", "conduct", "Heat strap", ports={"from": n.at, "to": "n0"}, wk=n.watt / 5)],
                 [("n0", "kg", kg * 0.03, kg * 5), _w(n, "n1", "wk", 0.2, 30, 10)])]


def _lift(n: Need) -> list[Idea]:
    out = n.goal["value"] + 25
    return [Idea([store("n0", "body", "Warm radiator", kg=max(n.watt / 50, 0.5), cp=900, t0=out - 15, bears=out + 90)],
                 [does("n1", "pump", "Heat pump", ports={"cold": n.at, "hot": "n0", "bus": b}, watt=n.watt / 3, share=35, until=n.goal["value"] - 4), does("n2", "radiate", "Radiator", ports={"body": "n0"}, m2=1, emits=0.88, takes=0.1, seen=10)],
                 [_w(n, "n1", "watt", 0.05, 5), _w(n, "n2", "m2", 0.2, 20, 5e-8 * out**4)]) for b in n.ids("bus")]


def _strap(n: Need) -> list[Idea]:
    way = (lambda a, b: {"from": a, "to": b})
    return [Idea([], [does("n1", "conduct", "Heat strap", ports=way(n.at, o) if n.goal["is"] == "at_most" else way(o, n.at), wk=n.watt / 10)], [_w(n, "n1", "wk", 0.05, 30, 10)]) for o in [*n.ids("body", n.at), *(["ground"] if n.goal["is"] == "at_most" and n.m["around"]["on"] else [])]]


def _breeze(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "convect", "Fins in the air", ports={"body": n.at}, m2=1, h=1.5 if n.m["around"]["air_pa"] < 5000 else 10)], [_w(n, "n1", "m2", 0.1, 50, 20)])] if n.air else []


def _panels(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "cells", "Solar cells", ports={"bus": n.at}, m2=1, share=30)], [_w(n, "n1", "m2", 0.2, 30, n.sun * 0.3), (n.at, "wh", *_more(n))])] if n.sun > 0 else []


def _more(n: Need) -> tuple[float, float]:
    """Sizes of a battery that may grow."""
    now = n.store(n.at)["values"]["wh"]
    return now, max(now * 4, n.watt * min(n.m["hours"], 400) * 1.5)


def _isotope_power(n: Need) -> list[Idea]:
    q = n.watt / 0.065
    return [Idea([store("n0", "body", "Heat source", kg=max(q / 220, 0.1), cp=600, t0=1200, bears=1600), store("n9", "body", "Cold shoe with fins", kg=max(q / 180, 0.1), cp=900, t0=480, bears=650)],
                 [does("n1", "nuclear", "Decay of plutonium-238", ports={"body": "n0"}, watt=q, half=87.7), does("n2", "thermo", "Thermoelectric couples", ports={"hot": "n0", "cold": "n9", "bus": n.at}, wk=q / 750, zt=0.7), does("n3", "radiate", "Fins", ports={"body": "n9"}, m2=q / 2600, emits=0.88, takes=0.2, seen=15)],
                 [("n1", "watt", q * 0.3, q * 6), ("n2", "wk", q / 750 * 0.3, q / 750 * 6), ("n3", "m2", q / 2600 * 0.3, q / 2600 * 6), (n.at, "wh", *_more(n))])]


def _reactor(n: Need) -> list[Idea]:
    q = n.watt / 0.28
    return [Idea([store("n0", "body", "Reactor core", kg=max(q / 190, 5), cp=150, t0=1050, bears=1200), store("n9", "body", "Cold end and radiator", kg=max(q / 220, 5), cp=900, t0=390, bears=480)],
                 [does("n1", "nuclear", "Fission", ports={"body": "n0"}, watt=q, half=0, holds=1075), does("n2", "engine", "Stirling engines", ports={"hot": "n0", "cold": "n9", "bus": n.at}, wk=q / 680, share=50), does("n3", "radiate", "Radiator", ports={"body": "n9"}, m2=q / 900, emits=0.85, takes=0.3, seen=20)],
                 [("n1", "watt", q * 0.3, q * 6), ("n2", "wk", q / 680 * 0.3, q / 680 * 6), ("n3", "m2", q / 900 * 0.3, q / 900 * 6), (n.at, "wh", *_more(n))])]


def _fuel_cell(n: Need) -> list[Idea]:
    rate = n.watt * 3600 / (0.62 * 15.866e6)  # kg of water an hour
    kg = rate * n.m["hours"]
    return [Idea([store("n0", "tank", "Hydrogen", "H2", kg=kg * 0.112, room=1e6), store("n8", "tank", "Oxygen", "O2", kg=kg * 0.888, room=1e6)], [does("n1", "turn", "Fuel cell", "2 H2 + O2 -> 2 H2O", {"energy": n.at}, rate=rate, share=62)],
                 [("n0", "kg", kg * 0.112 * 0.3, kg * 0.112 * 8), ("n8", "kg", kg * 0.888 * 0.3, kg * 0.888 * 8), ("n1", "rate", rate * 0.3, rate * 10)])]


def _between(kind: str, name: str, **values: float) -> Callable[[Need], list[Idea]]:
    def make(n: Need) -> list[Idea]:
        warm = sorted(n.ids("body"), key=lambda b: -n.store(b)["values"]["t0"])
        return [Idea([], [does("n1", kind, name, ports={"hot": a, "cold": b, "bus": n.at}, wk=1, **values)], [_w(n, "n1", "wk", 0.5, 60, 100)]) for i, a in enumerate(warm) for b in warm[i + 1:]][:4]
    return make


def _hot_rock(n: Need) -> list[Idea]:
    if n.sun <= 0:
        return []
    q = n.watt / 0.25
    kg = max(q * min(n.seconds, 400 * 3600) / (1100 * 500), 10)
    return [Idea([store("n0", "body", "Hot block of soil", kg=kg, cp=1100, t0=900, bears=1450), store("n9", "body", "Cold end and radiator", kg=max(q / 200, 1), cp=900, t0=320, bears=480)],
                 [does("n1", "mirror", "Mirrors on the block", ports={"body": "n0"}, m2=1, share=75), does("n2", "engine", "Stirling engine", ports={"hot": "n0", "cold": "n9", "bus": n.at}, new=True, wk=q / 600, share=45), does("n3", "radiate", "Radiator", ports={"body": "n9"}, m2=q / 500, emits=0.88, takes=0.15, seen=10)],
                 [("n0", "kg", kg * 0.1, kg * 5), ("n1", "m2", q / n.sun * 0.5, q / n.sun * 10), ("n2", "wk", q / 600 * 0.3, q / 600 * 5), ("n3", "m2", q / 500 * 0.3, q / 500 * 6)])]


def _beam(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "beam", "Beam of light", ports={"from": b, "to": n.at}, watt=n.watt * 6, laser=45, cells=50, km=5, wave=1070, sends=0.3, gets=1, blur=1.5)], [_w(n, "n1", "watt", 1, 60)]) for b in n.ids("bus", n.at)]


def _brake(n: Need) -> list[Idea]:
    if n.goal["is"] == "at_most":
        s = n.store(n.at)["values"]
        f = s["kg"] * max(abs(s["v0"]), 1) / n.seconds
        return [Idea([], [does("n1", "brake", "Brake", ports={"mover": n.at, "bus": b}, newton=f, share=80)], [("n1", "newton", f * 0.3, f * 100)]) for b in n.ids("bus")]
    return [Idea([], [does("n1", "brake", "Brake", ports={"mover": v, "bus": n.at}, newton=10, share=80)], [("n1", "newton", 0.1, 1e5)]) for v in n.ids("mover")]


REACTIONS = ("2 H2O -> 2 H2 + O2", "2 H2O -> O2 + 2 H2", "CO2 + 4 H2 -> CH4 + 2 H2O", "CO2 + 4 H2 -> 2 H2O + CH4", "2 CO2 -> 2 CO + O2", "2 CO2 -> O2 + 2 CO", "2 H2 + O2 -> 2 H2O", "FeTiO3 + H2 -> H2O + Fe + TiO2", "CH4 -> 2 H2 + C", "2 LiOH + CO2 -> Li2CO3 + H2O", "2 H2O2 -> O2 + 2 H2O")


def _react(n: Need) -> list[Idea]:
    """Every known reaction that gives, or takes, the substance. What it needs beside is stocked."""
    out, want = [], n.store(n.at)["substance"]
    have = {s["substance"]: s["id"] for s in n.m["stores"] if s["kind"] == "tank"}
    gives = n.goal["is"] == "at_least"
    much = max(abs(n.goal["value"]), n.store(n.at)["values"]["kg"], 1e-3)
    for text in REACTIONS:
        r = matter.turning(text)
        if want not in (r.gives if gives else r.takes) or gives and next(iter(r.gives)) != want:
            continue
        per = 1.0 if gives else 1 / r.takes[want]  # kg of the first product for each kilogram of what is wanted
        adds, sizes = [], []
        for k, (id, kg) in enumerate((i, x) for i, x in r.takes.items() if i not in have):
            adds.append(store(f"n{5 + k}", "tank", matter.SUBSTANCES[id].name, id, kg=kg * much * per, room=1e6))
            sizes.append((f"n{5 + k}", "kg", kg * much * per * 0.3, kg * much * per * 8))
        rate = much * per / n.m["hours"]
        power = n.ids("bus") or [""]
        for b in power[:2] if r.joule > 0 else [""]:
            if r.joule > 0 and not b:
                continue
            out.append(Idea(adds, [does("n1", "turn", text, text, {"energy": b} if b else {}, rate=rate, share=60)], [("n1", "rate", rate * 0.2, rate * 20), *sizes]))
    return out


def _from_air(n: Need) -> list[Idea]:
    if n.store(n.at)["substance"] != "CO2" or n.m["place"] != "mars":
        return []
    f = max(abs(n.goal["value"]), 1e-3) / n.m["hours"]
    return [Idea([], [does("n1", "press", "Compressor for the air of Mars", ports={"from": "air", "to": n.at, "bus": b}, flow=f, to_kpa=100, share=40)], [("n1", "flow", f * 0.3, f * 20)]) for b in n.ids("bus")]


def _vent(n: Need) -> list[Idea]:
    return [Idea([], [does("n1", "leak", "Bed that is emptied into space", ports={"tank": n.at}, share=100)], [("n1", "share", 10, 1e5)])]


def _kg(n: Need) -> float:
    s = n.store(n.at)
    return s["values"]["kg"] + sum(n.store(t)["values"]["kg"] for t in s.get("carries", []))


def _gas(n: Need) -> list[Idea]:
    m, v = _kg(n), max(n.goal["value"], 1)
    kg = m * (min(2.718 ** min(v / 720, 6), 400) - 1)
    return [Idea([store("n0", "tank", "Nitrogen", "N2", kg=kg, room=1e9)], [does("n1", "nozzle", "Cold gas nozzle", ports={"tank": "n0", "mover": n.at}, flow=kg / n.seconds, share=95)], [("n0", "kg", kg * 0.5, kg * 5), ("n1", "flow", kg / n.seconds, kg / n.seconds * 100)], {"+carries": {n.at: "n0"}})]


def _nuclear_rocket(n: Need) -> list[Idea]:
    m, v = _kg(n), max(n.goal["value"], 1)
    kg = m * (min(2.718 ** min(v / 8000, 5), 150) - 1)
    f = kg / min(n.seconds, 1800)
    return [Idea([store("n0", "tank", "Hydrogen", "H2", kg=kg, room=1e9, t=20), store("n9", "body", "Reactor core", kg=max(f * 120, 1), cp=1900, t0=2300, bears=2900)],
                 [does("n1", "nozzle", "Nozzle", ports={"tank": "n0", "body": "n9", "mover": n.at}, flow=f, takes_up=97, ratio=2000, share=97), does("n2", "nuclear", "Fission", ports={"body": "n9"}, watt=f * 38e6, half=0, holds=2500)],
                 [("n0", "kg", kg * 0.6, kg * 4), ("n1", "flow", f, f * 10), ("n2", "watt", f * 20e6, f * 380e6)], {"+carries": {n.at: "n0"}})]


def _ion(n: Need) -> list[Idea]:
    m, v = _kg(n), max(n.goal["value"], 1)
    kg = m * (2.718 ** min(v / 30000, 3) - 1)
    w = kg * 30000**2 / 2 / 0.6 / n.seconds
    buses = n.ids("bus")
    out = [Idea([store("n0", "tank", "Xenon", "Xe", kg=kg, room=1e9)], [does("n1", "ion", "Ion engine", ports={"bus": b, "tank": "n0", "mover": n.at}, watt=w, speed=30000, share=60)], [("n0", "kg", kg * 0.6, kg * 5), ("n1", "watt", w, w * 8)], {"+carries": {n.at: "n0"}}) for b in buses]
    if n.sun > 0:
        out.append(Idea([store("n0", "tank", "Xenon", "Xe", kg=kg, room=1e9), store("n8", "bus", "Lines of the engine", wh=max(w / 10, 1))], [does("n1", "ion", "Ion engine", ports={"bus": "n8", "tank": "n0", "mover": n.at}, watt=w, speed=30000, share=60), does("n2", "cells", "Solar cells", ports={"bus": "n8"}, m2=w / n.sun / 0.3, share=30)],
                        [("n0", "kg", kg * 0.6, kg * 5), ("n1", "watt", w, w * 8), ("n2", "m2", w / n.sun / 0.3, w / n.sun / 0.3 * 12)], {"+carries": {n.at: "n0"}}))
    return out


def _sail(n: Need) -> list[Idea]:
    if n.sun <= 0 or n.air:
        return []
    m2 = _kg(n) * max(n.goal["value"], 0.1) / n.seconds / (1.85 * n.sun / 3e8)
    return [Idea([], [does("n1", "sail", "Sail for sunlight", ports={"mover": n.at}, m2=m2, mirrors=85)], [("n1", "m2", m2 * 0.7, m2 * 5)])]


def _rail(n: Need) -> list[Idea]:
    f = _kg(n) * max(n.goal["value"], 1) / n.seconds
    return [Idea([], [does("n1", "motor", "Motor", ports={"bus": b, "mover": n.at}, newton=f, watt=f * max(n.goal["value"], 1), share=85)], [("n1", "newton", f, f * 200), ("n1", "watt", f * max(n.goal["value"], 1) * 0.5, f * max(n.goal["value"], 1) * 200)]) for b in n.ids("bus")]


PRINCIPLES: tuple[Principle, ...] = (
    Principle("heater", "Electric warmth", (COLD,), "A heater that switches itself off when it is warm enough.", ("curiosity", "viper"), _heater),
    Principle("isotope", "Warmth of a radioisotope", (COLD,), "A few grams of plutonium stay warm for decades and need no electricity.", ("yutu-2", "lunokhod-2", "perseverance"), _isotope),
    Principle("waste", "Waste heat that is not thrown away", (COLD,), "What one machine loses warms another.", ("curiosity", "mmrtg"), _waste),
    Principle("mirror", "Gathered sunlight", (COLD,), "Mirrors throw sunlight on it.", ("regolith-solar-printing",), _mirror),
    Principle("stock", "Warmth kept from the day", (COLD,), "A block melts in the light and gives its warmth back while it freezes in the dark.", (), _stock),
    Principle("strap", "A strap to a warmer or colder body", (COLD, HOT), "Warmth flows by itself to where it is wanted.", ("curiosity",), _strap),
    Principle("radiator", "A radiator", (HOT,), "A bright surface glows its warmth into space.", ("iss", "krusty"), _radiator),
    Principle("boil", "Water that boils away", (HOT,), "Light and strong, but the water is lost.", ("a7lb", "emu", "suit-water-membrane-evaporator"), _boil),
    Principle("wax", "A block that melts", (HOT,), "It takes up warmth without growing hotter and freezes again in a pause.", ("apollo-lrv",), _wax),
    Principle("lift", "A heat pump with a warm radiator", (HOT,), "Warmth is lifted to where a small radiator can throw it off.", (), _lift),
    Principle("breeze", "Fins in the air", (HOT,), "Thin air carries warmth off all the same.", ("ingenuity",), _breeze),
    Principle("panels", "Solar cells and a larger battery", (POWER,), "", ("iss-rosa", "vsat"), _panels),
    Principle("isotope-power", "A radioisotope generator", (POWER,), "Heat of plutonium, couples of metal, no moving part.", ("mmrtg", "ngrtg"), _isotope_power),
    Principle("reactor", "A small reactor with heat engines", (POWER,), "Works through every night.", ("krusty", "lunar-reactor-1"), _reactor),
    Principle("fuel-cell", "A fuel cell with its tanks", (POWER,), "Hydrogen and oxygen carry the energy; water is left.", ("orion", "apollo-csm", "regenerative-fuel-cells"), _fuel_cell),
    Principle("engine", "An engine between a warm and a cold body that are there already", (POWER,), "Any difference of warmth can turn a machine.", ("krusty",), _between("engine", "Stirling engine", share=45)),
    Principle("couples", "Thermoelectric couples between a warm and a cold body that are there already", (POWER,), "The same without moving parts.", ("mmrtg",), _between("thermo", "Thermoelectric couples", zt=0.7)),
    Principle("rock", "Sunlight kept in hot soil, and an engine", (POWER,), "Mirrors heat a block by day; an engine lives on it by night.", ("carbothermal-reduction",), _hot_rock),
    Principle("beam", "A beam of light from another station", (POWER,), "Power without a cable.", ("power-beaming",), _beam),
    Principle("brake", "Motion that is won back", (POWER, FAST), "A brake that charges a battery.", ("apollo-lrv",), _brake),
    Principle("react", "Another substance turned into it, or it into another", (EMPTY, FULL), "Chemistry, with every atom counted.", ("moxie", "sabatier-methane", "hydrogen-reduction", "water-recovery", "oxygen-recovery"), _react),
    Principle("air", "Out of the air of Mars", (EMPTY,), "Its air is carbon dioxide.", ("moxie",), _from_air),
    Principle("vent", "A bed that is emptied into space", (FULL,), "It takes up the gas and gives it to the vacuum.", ("suit-swing-bed",), _vent),
    Principle("gas", "Cold gas", (SPEED,), "The simplest rocket there is.", ("slim",), _gas),
    Principle("nuclear-rocket", "Hydrogen through a reactor", (SPEED,), "Twice the speed of a chemical exhaust.", ("nuclear-thermal-propulsion",), _nuclear_rocket),
    Principle("ion", "An ion engine", (SPEED,), "Very little push for a very long time.", ("psyche", "high-power-hall-thruster", "nuclear-electric-propulsion"), _ion),
    Principle("sail", "A sail for sunlight", (SPEED,), "It uses up nothing.", (), _sail),
    Principle("rail", "A motor or a rail", (SPEED,), "The power stays on the ground.", ("apollo-lrv",), _rail),
)
