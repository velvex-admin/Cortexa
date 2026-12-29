"""The basic blocks: stores that hold something, and processes that carry it from one to another (D-126).

A process only names what it takes from where and where it puts it. So nothing can be made from nothing: the books close by the way they are written.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from math import exp, inf, pi, sqrt
from typing import Any

from cortexa.laboratory import matter

SIGMA, LIGHT, G0 = 5.670374419e-8, 299792458.0, 9.80665
OUTSIDE = ("sun", "space", "ground", "air", "fuel", "matter", "unused")  # accounts that are not part of the machine
NAMES = {"sun": "The Sun", "space": "Space", "ground": "The ground", "air": "The air", "fuel": "Nuclear fuel", "matter": "Bonds and gas", "unused": "Not needed"}


@dataclass(frozen=True, slots=True)
class Value:
    """`shown`: the best that a real machine has shown; beyond it a value is a forecast. `most`: what nature allows; beyond it a value is refused."""

    id: str
    name: str
    unit: str
    start: float
    low: float = 0.0
    high: float = 1e12
    shown: float | None = None
    most: float | None = None
    why: str = ""
    about: str = ""
    lower: bool = False  # smaller is better


@dataclass(frozen=True, slots=True)
class Store:
    id: str
    name: str
    about: str
    values: tuple[Value, ...]


STORES = {s.id: s for s in (
    Store("body", "Body", "Something that holds warmth: a block, a room, a heat shield, a mass of soil.", (
        Value("kg", "Mass", "kg", 10, 1e-6), Value("cp", "Warmth held by each kilogram and degree", "J/(kg K)", 900, 1, 20000, about="Aluminium 900, steel 500, water 4,186, lunar soil about 800."),
        Value("t0", "Warmth at the beginning", "K", 293, 1, 6000), Value("bears", "Hottest it can bear", "K", 900, 1, 6000, shown=2900, why="Uranium in graphite reached about 2,750 K in the reactor Pewee; tungsten melts at 3,695 K"),
        Value("melts", "Melts at", "K", 0, 0, 6000, about="0: it does not. Ice 273, paraffin wax about 300, lunar soil about 1,400 to 1,500."), Value("latent", "Warmth taken by melting", "kJ/kg", 0, 0, 5000, about="Ice 334, paraffin wax about 200, lithium hydride 2,800."))),
    Store("bus", "Battery and lines", "Holds electricity and gives it to everything that hangs on it.", (
        Value("wh", "Holds", "Wh", 1000, 0.01), Value("start", "Charge at the beginning", "%", 50, 0, 100))),
    Store("tank", "Tank", "Holds one substance.", (Value("kg", "In it at the beginning", "kg", 10, 0), Value("room", "Room for", "kg", 1000, 1e-6), Value("t", "Warmth of its content", "K", 293, 1, 3000))),
    Store("mover", "Moving mass", "Something that is set in motion along one line: a vehicle, a load on a rail, a rocket.", (
        Value("kg", "Mass", "kg", 100, 1e-6), Value("v0", "Speed at the beginning", "m/s", 0, -1e5, 1e6), Value("rises", "Its way rises by", "°", 0, -90, 90, about="90: straight up."))),
)}


class View:
    """What a process sees of the machine at one moment, and where it writes what it moves."""

    def __init__(self, env: dict[str, float], machine: dict[str, Any]) -> None:
        self.env, self.kind, self.spec = env, {s["id"]: s["kind"] for s in machine["stores"]}, {s["id"]: s for s in machine["stores"]}
        self.level: dict[str, float] = {}
        self.x: dict[str, float] = {}
        self.t = 0.0
        self.clear()

    def clear(self) -> None:
        self.joule: dict[tuple[str, str], float] = {}
        self.kilo: dict[tuple[str, str], float] = {}
        self.force: dict[str, float] = {}

    def lit(self, at: str = "") -> float:
        """Share of full sunlight at this moment, and on this store: some stand where the Sun never shines."""
        if at and self.spec[at].get("dark"):
            return 0.0
        day = self.env["day_h"] * 3600
        if day <= 0:
            return 1.0
        x = (self.t % day) / day
        return 1.0 if x < self.env["lit"] / 100 else 0.0

    def surround(self) -> float:
        """K of what surrounds a body, sky and ground together."""
        ground = self.env["ground_day"] if self.lit() else self.env["ground_night"]
        return ((self.env["sky"] ** 4 + ground**4) / 2) ** 0.25 if self.env["on"] else self.env["sky"]

    def warm(self, id: str) -> float:
        if id == "ground":
            return self.env["ground_day"] if self.lit() else self.env["ground_night"]
        return self.env["air_k"] if id == "air" else self.level[id]

    def has(self, id: str) -> float:
        """1 while a battery or a tank can give, 0 when it is empty, without a jump between."""
        s, y = self.spec[id], self.level[id]
        whole = s["values"]["wh"] * 3600 if self.kind[id] == "bus" else max(s["values"]["room"], 1e-9)
        return min(max(y / (whole * 1e-4), 0.0), 1.0)

    def room(self, id: str) -> float:
        s, y = self.spec[id], self.level[id]
        return min(max((s["values"]["room"] - y) / (s["values"]["room"] * 1e-4), 0.0), 1.0)

    def mass(self, id: str) -> float:
        s = self.spec[id]
        return s["values"]["kg"] + sum(max(self.level[t], 0.0) for t in s.get("carries", []))

    def carry(self, a: str, b: str, watt: float) -> None:
        self.joule[(a, b)] = self.joule.get((a, b), 0.0) + watt

    def pour(self, a: str, b: str, kg: float) -> None:
        self.kilo[(a, b)] = self.kilo.get((a, b), 0.0) + kg

    def push(self, mover: str, newton: float, source: str) -> None:
        """A force does work on what moves; the work comes from `source`."""
        self.force[mover] = self.force.get(mover, 0.0) + newton
        self.carry(source, mover, newton * self.level[mover])


@dataclass(frozen=True, slots=True)
class Port:
    id: str
    name: str
    kinds: tuple[str, ...]  # stores that fit, or accounts outside
    optional: bool = False


@dataclass(frozen=True, slots=True)
class Process:
    id: str
    name: str
    group: str
    about: str
    ports: tuple[Port, ...]
    values: tuple[Value, ...]
    works: Callable[[View, dict[str, str], dict[str, Any]], None]
    texts: tuple[tuple[str, str, str], ...] = field(default_factory=tuple)  # id, name, start


def _conduct(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.carry(a["from"], a["to"], v["wk"] * (s.warm(a["from"]) - s.warm(a["to"])))


def _radiate(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.carry(a["body"], "space", v["m2"] * v["emits"] * SIGMA * (s.warm(a["body"]) ** 4 - s.surround() ** 4))
    s.carry("sun", a["body"], v["m2"] * v["takes"] * v["seen"] / 100 * s.env["sun"] * s.lit(a["body"]))


def _convect(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.carry(a["body"], "air", v["m2"] * v["h"] * (s.warm(a["body"]) - s.env["air_k"]) if s.env["air_pa"] > 0 else 0.0)


def _cells(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.carry("sun", a["bus"], v["m2"] * v["share"] / 100 * s.env["sun"] * s.lit(a["bus"]))


def _mirror(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.carry("sun", a["body"], v["m2"] * v["share"] / 100 * s.env["sun"] * s.lit(a["body"]))


def _nuclear(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    w = v["watt"] * 0.5 ** (s.t / (v["half"] * 365.25 * 86400)) if v["half"] > 0 else v["watt"]
    if v["holds"] > 0:  # a reactor that is steered gives less when it is hot enough
        w *= min(max((v["holds"] - s.warm(a["body"])) / 20 + 0.5, 0.0), 1.0)
    s.carry("fuel", a["body"], w)


def _heater(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    need = min(max((v["until"] - s.warm(a["body"])) / 2 + 0.5, 0.0), 1.0) if v["until"] > 0 else 1.0
    s.carry(a["bus"], a["body"], v["watt"] * need * s.has(a["bus"]))


def _engine(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    hot, cold = s.warm(a["hot"]), s.warm(a["cold"])
    if hot <= cold + 1:
        return
    eta = v["share"] / 100 * (1 - cold / hot)
    heat = v["wk"] * (hot - cold)  # W that the engine can take up
    s.carry(a["hot"], a["bus"], heat * eta)
    s.carry(a["hot"], a["cold"], heat * (1 - eta))


def _thermo(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    hot, cold = s.warm(a["hot"]), s.warm(a["cold"])
    if hot <= cold + 1:
        return
    r = sqrt(1 + v["zt"])
    eta = (1 - cold / hot) * (r - 1) / (r + cold / hot)
    heat = v["wk"] * (hot - cold)
    s.carry(a["hot"], a["bus"], heat * eta)
    s.carry(a["hot"], a["cold"], heat * (1 - eta))


def _pump(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    cold, hot = s.warm(a["cold"]), s.warm(a["hot"])
    need = min(max((cold - v["until"]) / 2 + 0.5, 0.0), 1.0) if v["until"] > 0 else 1.0
    watt = v["watt"] * need * s.has(a["bus"])
    cop = min(v["share"] / 100 * cold / max(hot - cold, 1.0), 30.0)
    s.carry(a["bus"], a["hot"], watt)
    s.carry(a["cold"], a["hot"], watt * cop)


def _motor(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    speed, track = s.level[a["mover"]], v["track"]
    if track > 0 and s.x[a["mover"]] >= track:
        return
    has = s.has(a["bus"])
    pushes = min(v["newton"], v["watt"] * v["share"] / 100 / max(abs(speed), 1e-3)) * has
    s.push(a["mover"], pushes, a["bus"])
    work = pushes * speed
    s.carry(a["bus"], a.get("waste") or "space", max(work, 0.0) * (100 / v["share"] - 1))


def _brake(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    speed = s.level[a["mover"]]
    f = v["newton"] * min(abs(speed) / 0.5, 1.0) * (1 if speed > 0 else -1)
    s.push(a["mover"], -f * v["share"] / 100, a["bus"])
    s.push(a["mover"], -f * (1 - v["share"] / 100), a.get("waste") or "space")


def _rub(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    speed, m = s.level[a["mover"]], s.mass(a["mover"])
    way = min(abs(speed) / 0.05, 1.0) * (1 if speed > 0 else -1)
    s.push(a["mover"], -way * v["share"] / 100 * m * s.env["gravity"], "ground")
    s.push(a["mover"], -0.5 * v["cda"] * s.env["air_kg"] * speed * abs(speed), "air")


def _nozzle(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    id, flow = s.spec[a["tank"]]["substance"], v["flow"] * s.has(a["tank"])
    if v["runs"] > 0 and s.t > v["runs"]:
        return
    cool = s.spec[a["tank"]]["values"]["t"]
    hot = cool
    if a.get("body"):
        hot = cool + v["takes_up"] / 100 * max(s.warm(a["body"]) - cool, 0.0)
        s.carry(a["body"], "matter", flow * matter.heat(id, cool, hot))
    k = matter.stiff(id, hot)
    leaves = sqrt(2 * matter.heat(id, 1.0, hot) * (1 - (1 / v["ratio"]) ** ((k - 1) / k))) * v["share"] / 100
    s.pour(a["tank"], "out", flow)
    if a.get("mover"):
        s.push(a["mover"], flow * leaves, "matter")


def _ion(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    watt = v["watt"] * s.has(a["bus"]) * s.has(a["tank"])
    s.pour(a["tank"], "out", 2 * v["share"] / 100 * watt / v["speed"] ** 2)
    s.carry(a["bus"], "matter", watt * v["share"] / 100)
    s.carry(a["bus"], a.get("waste") or "space", watt * (1 - v["share"] / 100))
    s.push(a["mover"], 2 * v["share"] / 100 * watt / v["speed"], "matter")


def _sail(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.push(a["mover"], (1 + v["mirrors"] / 100) * v["m2"] * s.env["sun"] * s.lit() / LIGHT, "sun")


def _turn(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    r: matter.Turning = v["turning"]
    rate = v["rate"] / 3600
    for id in r.takes:
        rate *= s.has(v["tanks"][id])
    for id in r.gives:
        if id in v["tanks"]:
            rate *= s.room(v["tanks"][id])
    good = v["share"] / 100
    if r.joule > 0:
        rate *= s.has(a["energy"]) if s.kind.get(a["energy"]) == "bus" else 1.0
        s.carry(a["energy"], "matter", rate * r.joule)
        s.carry(a["energy"], a.get("warms") or "space", rate * r.joule * (1 / good - 1))
    else:
        free = -rate * r.joule
        if a.get("energy"):
            s.carry("matter", a["energy"], free * good)
            s.carry("matter", a.get("warms") or "space", free * (1 - good))
        else:
            s.carry("matter", a.get("warms") or "space", free)
    for id, kg in r.takes.items():
        s.pour(v["tanks"][id], "turned", rate * kg)
    for id, kg in r.gives.items():
        s.pour("turned", v["tanks"].get(id, "out"), rate * kg)


def _press(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    id = s.spec[a["to"]]["substance"]
    low = s.env["air_pa"] if a["from"] == "air" else v["from_kpa"] * 1000
    if low <= 0:
        return
    flow = v["flow"] / 3600 * s.has(a["bus"]) * s.room(a["to"]) * (1.0 if a["from"] == "air" else s.has(a["from"]))
    kelvin = s.env["air_k"] if a["from"] == "air" else s.spec[a["from"]]["values"]["t"]
    from math import log

    work = flow * matter.GAS / matter.SUBSTANCES[id].grams * 1000 * kelvin * log(max(v["to_kpa"] * 1000 / low, 1.0)) / (v["share"] / 100)
    s.pour("out" if a["from"] == "air" else a["from"], a["to"], flow)
    s.carry(a["bus"], a.get("warms") or "space", work)


def _boil(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    flow = v["flow"] / 3600 * s.has(a["tank"]) * min(max((s.warm(a["body"]) - v["above"]) / 2 + 0.5, 0.0), 1.0)
    s.pour(a["tank"], "out", flow)
    s.carry(a["body"], "space", flow * v["latent"] * 1000)


def _beam(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    watt = v["watt"] * s.has(a["from"])
    # a beam with the shape of a bell, focused on the receiver: its radius there follows from the wave and the mirror that sends it
    spot = max(v["wave"] * 1e-9 * v["km"] * 1000 / (pi * v["sends"] / 2) * v["blur"], 1e-6)
    caught = 1 - exp(-2 * (v["gets"] / 2) ** 2 / spot**2)
    light = watt * v["laser"] / 100
    s.carry(a["from"], a["to"], light * caught * v["cells"] / 100)
    s.carry(a["from"], "space", watt - light * caught * v["cells"] / 100)


def _people(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    n = v["people"] / 86400
    s.carry("matter", a["body"], v["people"] * 144.0)
    if a.get("oxygen"):
        s.pour(a["oxygen"], "out", n * 0.895 * s.has(a["oxygen"]))
    if a.get("breath"):
        s.pour("out", a["breath"], n * 1.085 * s.room(a["breath"]))


def _rotor(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    if s.env["air_kg"] <= 0:
        return
    lift = s.mass(a["mover"]) * s.env["gravity"] * v["lift"]
    watt = lift**1.5 / sqrt(2 * s.env["air_kg"] * pi * v["across"] ** 2 / 4) / (v["share"] / 100)
    s.carry(a["bus"], "air", watt * s.has(a["bus"]))


def _load(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    on = 1.0 if v["day"] >= 100 or (s.t % 86400) < v["day"] / 100 * 86400 else 0.0
    s.carry(a["bus"], a.get("warms") or "space", v["watt"] * on * s.has(a["bus"]))


def _leak(s: View, a: dict[str, str], v: dict[str, Any]) -> None:
    s.pour(a["tank"], a.get("to") or "out", s.level[a["tank"]] * v["share"] / 100 / 86400)


B, H = ("body",), ("body", "ground", "air")
WASTE = Port("waste", "Its waste heat warms", B, True)
WARMS = Port("warms", "Its waste heat warms", B, True)
GOOD = lambda id, name, start, shown, why, most=100.0: Value(id, name, "%", start, 0.01, 1e6, shown=shown, most=most, why=why)  # noqa: E731

PROCESSES = {p.id: p for p in (
    Process("conduct", "Heat flows through", "Heat", "Warmth flows from the warmer to the colder side.", (Port("from", "From", B), Port("to", "To", H)), (Value("wk", "For each degree of difference", "W/K", 1, 0),), _conduct),
    Process("radiate", "Surface that radiates", "Heat", "Every surface glows its warmth into space and takes in sunlight.", (Port("body", "Surface of", B),),
            (Value("m2", "Area", "m²", 1, 0), Value("emits", "Emits", "share", 0.85, 0, 1e6, most=1.0, why="a black surface emits 1"), Value("takes", "Takes in of sunlight", "share", 0.2, 0, 1e6, most=1.0, why="a black surface takes in 1", about="Mirrors of quartz 0.07, white paint 0.2, covered with lunar dust 0.35 to 0.5."),
             Value("seen", "Of its area the Sun shines on", "%", 25, 0, 100)), _radiate),
    Process("convect", "Air carries heat off", "Heat", "Works only where there is air.", (Port("body", "Surface of", B),), (Value("m2", "Area", "m²", 1, 0), Value("h", "For each square metre and degree", "W/(m² K)", 1, 0, about="Still air on Mars about 0.5 to 1, wind there 1 to 3, wind on Earth 10 to 30.")), _convect),
    Process("pump", "Heat pump", "Heat", "Lifts warmth from the cold to the warm side with electricity.", (Port("cold", "From", B), Port("hot", "To", B), Port("bus", "Driven by", ("bus",))),
            (Value("watt", "Electricity", "W", 100, 0), GOOD("share", "Share of what nature allows", 35, 60, "Large machines on Earth reach about 60 %"), Value("until", "Stops when the cold side reaches", "K", 0, 0, 6000, about="0: never.")), _pump),
    Process("boil", "Cooling by evaporation", "Heat", "Water that boils off into the vacuum takes warmth with it, as in the suits of Apollo.", (Port("tank", "From", ("tank",)), Port("body", "Cools", B)),
            (Value("flow", "At most", "kg/h", 0.5, 0), Value("latent", "Warmth taken by each kilogram", "kJ/kg", 2500, 1, 1e6, most=2850, why="ice that turns to vapour takes 2,840 kJ"), Value("above", "Only while warmer than", "K", 293, 0, 6000)), _boil),
    Process("nuclear", "Nuclear heat", "Sources", "A radioisotope that decays, or a reactor that is steered.", (Port("body", "Warms", B),),
            (Value("watt", "Heat", "W", 2000, 0, about="A kilogram of plutonium oxide gives about 400 W."), Value("half", "Halves in", "years", 87.7, 0, 1e6, about="Plutonium-238: 87.7. 0 for a reactor."), Value("holds", "A reactor is steered to", "K", 0, 0, 6000, about="0: not steered.")), _nuclear),
    Process("cells", "Solar cells", "Sources", "Sunlight becomes electricity.", (Port("bus", "Feeds", ("bus",)),), (Value("m2", "Area", "m²", 10, 0), GOOD("share", "Efficiency", 30, 34, "The best cells in space give about 34 %", 86.8)), _cells),
    Process("mirror", "Mirror that gathers sunlight", "Sources", "Sunlight is thrown on a body.", (Port("body", "Warms", B),), (Value("m2", "Area", "m²", 10, 0), GOOD("share", "Share that arrives", 80, 90, "Good mirrors with their losses")), _mirror),
    Process("engine", "Heat engine", "Electricity", "Heat flows from hot to cold and turns a generator on its way: Stirling, Brayton, steam.", (Port("hot", "Hot side", B), Port("cold", "Cold side", B), Port("bus", "Feeds", ("bus",))),
            (Value("wk", "Heat it takes up for each degree", "W/K", 10, 0), GOOD("share", "Share of what nature allows", 50, 60, "Stirling engines for space reached 50 to 60 %")), _engine),
    Process("thermo", "Thermoelectric couples", "Electricity", "Two metals between hot and cold give a current. No moving parts.", (Port("hot", "Hot side", B), Port("cold", "Cold side", B), Port("bus", "Feeds", ("bus",))),
            (Value("wk", "Heat it takes up for each degree", "W/K", 3, 0), Value("zt", "Quality of the material, ZT", "", 0.5, 0.001, 100, shown=1.0, why="flown materials reach 0.5 to 1 on the average; in laboratories more than 2 was measured")), _thermo),
    Process("heater", "Electric heater", "Electricity", "Electricity becomes warmth.", (Port("bus", "From", ("bus",)), Port("body", "Warms", B)), (Value("watt", "Power", "W", 100, 0), Value("until", "Stops at", "K", 0, 0, 6000, about="0: never.")), _heater),
    Process("load", "User of electricity", "Electricity", "Everything that only takes: computers, lamps, a city.", (Port("bus", "From", ("bus",)), WARMS), (Value("watt", "Power", "W", 100, 0), Value("day", "Switched on through", "% of each day", 100, 0, 100)), _load),
    Process("beam", "Beam of light that carries power", "Electricity", "A laser sends power to solar cells far away.", (Port("from", "From", ("bus",)), Port("to", "To", ("bus",))),
            (Value("watt", "Electricity into the laser", "W", 1000, 0), GOOD("laser", "Efficiency of the laser", 40, 50, "Fibre and diode lasers reach about 50 %"), GOOD("cells", "Efficiency of the receiver", 50, 68, "Cells made for one colour reached 68 % in the laboratory"),
             Value("km", "Distance", "km", 10, 0.001, shown=8.6, why="DARPA carried 800 W over 8.6 km in 2025, for 30 seconds"), Value("wave", "Wavelength", "nm", 1070, 100, 1e8), Value("sends", "Mirror that sends", "m", 0.3, 0.001), Value("gets", "Receiver", "m", 1, 0.001),
             Value("blur", "Spot, against a perfect beam", "times", 1.5, 0.01, 100, shown=1.2, most=1.0, lower=True, why="a wave spreads: no beam can be smaller")), _beam),
    Process("motor", "Motor, rail or coil", "Motion", "Electricity pushes a mass: a wheel drive, a lift, a mass driver.", (Port("bus", "From", ("bus",)), Port("mover", "Pushes", ("mover",)), WASTE),
            (Value("newton", "Greatest force", "N", 100, 0), Value("watt", "Greatest power", "W", 1000, 0), GOOD("share", "Efficiency", 85, 97, "The best electric motors"), Value("track", "Pushes only over the first", "m", 0, 0, about="0: always. The length of the rail of a mass driver.")), _motor),
    Process("brake", "Brake that wins electricity back", "Motion", "Slows a mass and charges a battery.", (Port("mover", "Slows", ("mover",)), Port("bus", "Feeds", ("bus",)), WASTE), (Value("newton", "Force", "N", 100, 0), GOOD("share", "Efficiency", 80, 95, "The best generators")), _brake),
    Process("rub", "Friction and air", "Motion", "What every moving thing on a world must overcome.", (Port("mover", "Slows", ("mover",)),), (Value("share", "Rolling, of its weight", "%", 5, 0, 1000), Value("cda", "Drag: area times its factor", "m²", 0, 0)), _rub),
    Process("nozzle", "Nozzle", "Motion", "Gas streams out and pushes. It may flow through a hot body first: that is a nuclear or a solar rocket.", (Port("tank", "Gas from", ("tank",)), Port("body", "Flows through", B, True), Port("mover", "Pushes", ("mover",), True)),
            (Value("flow", "Flow", "kg/s", 0.01, 0), Value("takes_up", "Comes near the warmth of the body by", "%", 97, 0, 1e6, most=100, why="gas cannot leave hotter than what heats it"), Value("ratio", "Pressure falls by a factor of", "", 1000, 1.01, 1e9),
             GOOD("share", "Speed reached, of what nature allows", 96, 98.5, "Large nozzles lose 1.5 to 5 %"), Value("runs", "Runs for", "s", 0, 0, about="0: until the tank is empty.")), _nozzle),
    Process("ion", "Electric engine", "Motion", "Electricity throws out a little matter very fast.", (Port("bus", "From", ("bus",)), Port("tank", "Throws out", ("tank",)), Port("mover", "Pushes", ("mover",)), WASTE),
            (Value("watt", "Electricity", "W", 2300, 0), Value("speed", "Speed of the exhaust", "m/s", 30000, 100, 2.9e8, shown=80000, why="gridded engines on test stands"), GOOD("share", "Efficiency", 60, 75, "The best ion engines at full power")), _ion),
    Process("sail", "Sail for sunlight", "Motion", "Light pushes, very gently, for ever.", (Port("mover", "Pushes", ("mover",)),), (Value("m2", "Area", "m²", 200, 0, shown=1653, why="the largest sail that was unfolded, on the ground; IKAROS had 196 m² in space"), GOOD("mirrors", "Share of light it throws back", 85, 92, "Aluminium on film")), _sail),
    Process("rotor", "Rotor that hovers", "Motion", "Blades hold a weight in the air. Works only where there is air.", (Port("bus", "From", ("bus",)), Port("mover", "Carries", ("mover",))),
            (Value("across", "Diameter", "m", 1.2, 0.01), Value("lift", "Lift, against the weight", "times", 1, 0), GOOD("share", "Share of what nature allows", 60, 78, "Good helicopters on Earth")), _rotor),
    Process("turn", "Matter is turned into other matter", "Matter", "Any equation that keeps all atoms: electrolysis, a fuel cell, the Sabatier reaction, melting ore.", (Port("energy", "Its energy comes from, or goes to", ("bus", "body"), True), WARMS),
            (Value("rate", "Makes at most of the first product", "kg/h", 1, 0), GOOD("share", "Share of the energy that counts", 60, 90, "Electrolysis and fuel cells reach 50 to 90 %")), _turn, (("equation", "Equation", "2 H2O -> 2 H2 + O2"),)),
    Process("press", "Compressor", "Matter", "Presses a gas into a tank, from the air or from another tank.", (Port("from", "From", ("tank", "air")), Port("to", "Into", ("tank",)), Port("bus", "Driven by", ("bus",)), WARMS),
            (Value("flow", "Flow", "kg/h", 1, 0), Value("from_kpa", "From a pressure of", "kPa", 100, 1e-6, about="Counts only from a tank; the air has its own."), Value("to_kpa", "To", "kPa", 100, 1e-6), GOOD("share", "Efficiency", 40, 80, "Large compressors on Earth")), _press),
    Process("people", "People", "Matter", "They breathe, and they are warm.", (Port("body", "Live in", B), Port("oxygen", "Breathe from", ("tank",), True), Port("breath", "Breathe out into", ("tank",), True)), (Value("people", "People", "", 4, 0),), _people),
    Process("leak", "Leak or tap", "Matter", "Part of a tank is lost, or flows into another.", (Port("tank", "From", ("tank",)), Port("to", "Into", ("tank",), True)), (Value("share", "Each day", "% of what is in it", 0.1, 0, 1e6),), _leak),
)}

PLACES: dict[str, dict[str, Any]] = {
    "space": {"name": "Free space near the Earth", "sun": 1361.0, "sky": 3.0, "ground_day": 3.0, "ground_night": 3.0, "on": 0.0, "gravity": 0.0, "air_pa": 0.0, "air_kg": 0.0, "air_k": 3.0, "day_h": 0.0, "lit": 100.0},
    "moon-ridge": {"name": "Moon, ridge at the south pole", "sun": 1361.0, "sky": 3.0, "ground_day": 220.0, "ground_night": 90.0, "on": 1.0, "gravity": 1.625, "air_pa": 0.0, "air_kg": 0.0, "air_k": 3.0, "day_h": 708.7, "lit": 80.0},
    "moon-middle": {"name": "Moon, middle latitudes", "sun": 1361.0, "sky": 3.0, "ground_day": 350.0, "ground_night": 100.0, "on": 1.0, "gravity": 1.625, "air_pa": 0.0, "air_kg": 0.0, "air_k": 3.0, "day_h": 708.7, "lit": 50.0},
    "moon-dark": {"name": "Moon, crater without Sun", "sun": 0.0, "sky": 3.0, "ground_day": 60.0, "ground_night": 60.0, "on": 1.0, "gravity": 1.625, "air_pa": 0.0, "air_kg": 0.0, "air_k": 3.0, "day_h": 0.0, "lit": 0.0},
    "mars": {"name": "Mars, usual day", "sun": 420.0, "sky": 160.0, "ground_day": 250.0, "ground_night": 185.0, "on": 1.0, "gravity": 3.71, "air_pa": 730.0, "air_kg": 0.017, "air_k": 215.0, "day_h": 24.66, "lit": 50.0},
    "earth": {"name": "Laboratory on Earth", "sun": 0.0, "sky": 293.0, "ground_day": 293.0, "ground_night": 293.0, "on": 1.0, "gravity": G0, "air_pa": 101325.0, "air_kg": 1.204, "air_k": 293.0, "day_h": 0.0, "lit": 0.0},
}
AROUND = (Value("sun", "Sunlight", "W/m²", 1361, 0, 1e8), Value("sky", "Warmth of the sky", "K", 3, 1, 1000), Value("ground_day", "Ground in the light", "K", 293, 1, 2000), Value("ground_night", "Ground in the dark", "K", 293, 1, 2000), Value("gravity", "Gravity", "m/s²", 0, 0, 1000),
          Value("air_pa", "Pressure of the air", "Pa", 0, 0, 1e9), Value("air_kg", "Density of the air", "kg/m³", 0, 0, 1000), Value("air_k", "Warmth of the air", "K", 293, 1, 3000), Value("day_h", "Length of a day", "h", 0, 0, 1e6, about="0: the light does not change."), Value("lit", "Share of it with light", "%", 100, 0, 100))
NEVER = inf
