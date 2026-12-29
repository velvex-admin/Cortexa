"""An operation, day by day: electricity, warmth, stores, walks, drives and contact, all on one clock (D-89).

The hardware is calculated by the same functions as in the proving ground. What is new here is that everything hangs
together, that the seasons go by, that stores run down and are filled, and that what came in must equal what went out.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import isfinite
from typing import Any

import numpy as np

from cortexa.operating import net, upkeep
from cortexa.operating.faults import Effects
from cortexa.operating.plan import STORES
from cortexa.operating.weather import Weather
from cortexa.proving import habitat, plant, power, rover, supply
from cortexa.proving.judges import judge
from cortexa.proving.surroundings import Course
from cortexa.proving.verdict import MINUTE

DUSTY = 0.35  # share of sunlight that a dusty radiator takes in
YEAR = 365.25 * 86400


@dataclass(slots=True)
class Channel:
    """One value that is measured each day."""

    id: str
    name: str
    unit: str
    y: np.ndarray
    exact: float  # how far a reading may lie from the truth
    part: str = ""
    free: bool = False  # is the axis of its picture free, or does it begin at nought?


@dataclass(slots=True)
class Result:
    first: int
    days: int
    nets: dict[str, tuple[net.Net, net.Course]] = field(default_factory=dict)
    channels: dict[str, Channel] = field(default_factory=dict)
    stores: dict[str, np.ndarray] = field(default_factory=dict)  # kg at the end of each day
    lacked: dict[str, np.ndarray] = field(default_factory=dict)  # kg that were not there, each day
    mass: dict[str, dict[str, float]] = field(default_factory=dict)  # the balance of each store
    made: dict[str, np.ndarray] = field(default_factory=dict)  # kg of oxygen of each plant and day
    km: dict[str, np.ndarray] = field(default_factory=dict)
    co2: np.ndarray | None = None  # Pa


def piece(c: Course, a: int, b: int) -> Course:
    """The conditions of some steps, counted from their beginning."""
    cut = {k: getattr(c, k)[a:b] for k in ("pressure", "air", "wind", "ground", "sky", "beam", "spread", "sun")}
    return replace(c, t=c.t[a:b] - c.t[a], cells=None if c.cells is None else c.cells[a:b], **cut)


def fine(c: Course, begin: float, hours: float) -> Course:
    """The conditions of some hours from a moment (s) on, minute by minute, as the proving ground takes them."""
    at = np.arange(0, hours * 3600 + MINUTE, MINUTE)
    y = {k: np.interp(begin + at, c.t, getattr(c, k)) for k in ("pressure", "air", "wind", "ground", "sky", "beam", "spread", "sun")}
    return replace(c, t=at, cells=None if c.cells is None else np.interp(begin + at, c.t, c.cells), **y)


class Model:
    """Everything about an operation that no fault changes."""

    def __init__(self, plan: dict[str, Any], w: Weather) -> None:
        self.plan, self.w, self.v, self.days, self.per = plan, w, plan["values"], plan["days"], w.per
        n = self.days * w.per
        c = self.c = piece(w.course, 0, n)
        self.dt = w.day / w.per
        self.people = float(self.v.get("people") or 0)
        self.reserve = self.v["reserve"] / 100
        self.years = c.t / YEAR
        self.outside = supply.outside(c)
        level = c.beam * np.sin(np.radians(np.clip(c.sun, 0, 90))) + c.spread
        self.falls = 0.85 * c.sky + DUSTY * level
        self.dark = c.sun <= 0 if self.v["body"] == "mars" else c.beam <= 0  # from a ridge at the pole the Sun is seen below the level horizon
        self.of = {k: [p for p in plan["parts"] if p["kind"] == k] for k in ("habitat", "power", "plant", "rover", "suit", "relay")}
        self.houses = sum(p["count"] * p["values"]["modules"] for p in self.of["habitat"])
        self.panel = {p["id"]: supply.on_panel(p["values"]["mount"], c) for k in ("power", "rover") for p in self.of[k] if p["values"].get("source") == "solar"}
        self.flows = {p["id"]: plant.flow(p["values"], c, True) for p in self.of["plant"]}
        self.up = upkeep.course(plan, self.w.day, {p["id"]: self._mean(p) for p in self.of["power"]}) if self.v.get("grows") == "yes" else None
        self.here = self.up.here.astype(float) if self.up else np.ones(self.days)
        self.falling = {p["id"]: 0.85 * c.sky + np.repeat(self.up.dirt[p["id"]], w.per) * level for p in plan["parts"]} if self.up else {}
        self.walks, self.walking = self._walks()
        self.trips = {p["id"]: self._trips(p) for p in self.of["rover"]}

    def _mean(self, p: dict[str, Any]) -> float:
        """Mean W of a power station while it works, for the losses in its cable."""
        v = p["values"]
        if v["source"] == "solar":
            y = v["area"] * v["cells"] / 100 * self.panel[p["id"]]
            return float(y[y > 0].mean()) * v["units"] * p["count"] if (y > 0).any() else 0.0
        return float(v["atomic_w"] if v["source"] == "atomic" else power.engine(v)) * v["units"] * p["count"]

    def _on(self, id: str, day: int) -> bool:
        """Does this part stand there on that day?"""
        return self.up is None or bool(self.up.stands[id][day])

    # -- walks and drives ------------------------------------------------------------------------------------------------
    def _begin(self, day: int, hour: float) -> int:
        """The step at which a local hour comes on a day. On the Moon people live by the clock of 24 hours that begins with the operation."""
        ahead = (hour - self.v["hour"]) % 24 if self.v["body"] == "mars" else 2.0
        return day * self.per + int(ahead / 24 * self.per)

    def _walks(self) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
        """What the walks of each day use, and how many could not be made."""
        used = {k: np.zeros(self.days) for k in ("oxygen", "water", "wh", "hours", "uses")}
        told = []
        for p in self.of["suit"]:
            j, how, v = judge("suit"), p["how"], dict(p["values"])
            leave = list(p.get("leave", ()))
            for f, (check, stand_in, _) in getattr(j, "OPEN", {}).items():
                if v.get(f) in (None, ""):
                    v[f] = stand_in
                    leave.append(check)
            planned = done = dark = 0
            why: dict[str, int] = {}
            kept: dict[Any, Any] = {}
            for d in range(self.days):
                if int((d + 1) * how["walks"] / 7) == int(d * how["walks"] / 7) or not self.here[d] or not self._on(p["id"], d):
                    continue
                planned += 1
                a = self._begin(d, v.get("begins", 8.0))
                if a >= len(self.c.t):
                    planned -= 1
                    continue
                if self.dark[a] and v.get("night") != "yes":
                    planned, dark = planned - 1, dark + 1
                    continue
                key = d // 10 if self.v["body"] == "mars" else (round(float(self.c.sun[a])), round(float(self.c.ground[a]) / 10))
                if key not in kept:
                    kept[key] = j.day(v, fine(self.c, a * self.dt, j.wide(v)), dusty=True, leave=tuple(leave))
                r = kept[key]
                if not r.holds:
                    for k in (k for k in r.checks if k.passes is False):
                        why[k.name.lower()] = why.get(k.name.lower(), 0) + 1
                    continue
                done += 1
                used["oxygen"][d] += r.figures["oxygen"] * how["pairs"]
                used["water"][d] += r.figures["water"] * how["pairs"]
                used["wh"][d] += r.figures["power"] * how["pairs"] / supply.BACK
                used["hours"][d] += v["hours"] * how["pairs"]
                used["uses"][d] += 1
            told.append({"part": p["id"], "name": p["name"], "planned": planned, "done": done, "dark": dark, "why": dict(sorted(why.items(), key=lambda x: -x[1]))})
        return used, told

    def _trips(self, p: dict[str, Any]) -> dict[str, Any]:
        """The days on which a rover should drive, and the power that takes."""
        v, how = p["values"], p["how"]
        soil, weight = rover.soil_of(v), (v["mass"] + v["cargo"]) * self.c.gravity
        up, down = (rover.drive(v, soil, weight, v["speed"], s).power for s in (v["rises"], -v["rises"]))
        watt, hours = (up + down) / 2, v["distance"] / v["speed"]
        works, drives = np.zeros(len(self.c.t), bool), np.zeros(len(self.c.t), bool)
        spells, dark = [], 0
        if isfinite(watt):
            for d in range(0, self.days, int(v["every"])):
                if not self._on(p["id"], d):
                    continue
                a = self._begin(d, v.get("begins", 8.0))
                b = min(a + max(round(v["hours"] * 3600 / self.dt), 1), len(self.c.t))
                if b <= a:
                    continue
                if v["source"] == "solar" and self.dark[a]:
                    dark += 1
                    continue
                spells.append((a, b))
                works[a:b] = True
                drives[a:min(a + max(round(min(hours, v["hours"]) * 3600 / self.dt), 1), b)] = True
        # a drive may be shorter than one step: its energy and its way are spread over the steps it touches
        share = min(hours, v["hours"]) * 3600 / self.dt / max(round(min(hours, v["hours"]) * 3600 / self.dt), 1)
        extra = np.where(works, v["work_w"] - v["rest_w"], 0.0) + np.where(drives, (watt if isfinite(watt) else 0.0) * share, 0.0)
        return {"spells": spells, "works": works, "drives": drives, "extra": extra, "km": v["speed"] * self.dt / 3600 * share, "planned": len(spells), "dark": dark, "stuck": not isfinite(watt), "watt": watt, "how": how}

    # -- the pieces of a net ---------------------------------------------------------------------------------------------------
    def _dust(self, e: Effects, id: str, rate: float, every: float, a: int, n: int, before: float) -> np.ndarray:
        """Share of the light that passes through the dust since the last cleaning. `before`: what lay there when the stretch began (rate times days)."""
        fall = e.steps(id, "dust", rate / 100 / self.per)
        lies = np.cumsum(fall) - fall + before
        if every:
            step = int(every * self.per)
            marks = np.arange(((a - 1) // step + 1) * step, a + n, step) - a
            marks = marks[marks >= 0]
            if len(marks):
                nth = np.searchsorted(marks, np.arange(n), side="right")
                lies = lies - np.where(nth > 0, lies[marks[np.maximum(nth - 1, 0)]], 0.0)
        return np.exp(-lies)

    def source(self, p: dict[str, Any], e: Effects, a: int, n: int, dust_before: dict[str, float]) -> np.ndarray:
        """W of a power station or of the source of a rover."""
        v, id, years = p["values"], p["id"], self.years[a:a + n]
        if v["source"] == "solar":
            rate, every = (v["dust"], v["cleaned"]) if p["kind"] == "power" else (p["how"]["settles"], p["how"]["wiped"])
            if self.v["body"] == "moon" and p["kind"] == "rover":
                rate = 0.0
            fades = v.get("fades", 1.5)
            w = v["area"] * v["cells"] / 100 * self.panel[id][a:a + n] * self._dust(e, id, rate, every, a, n, dust_before.get(id, 0.0)) * (1 - fades / 100) ** years
        elif v["source"] == "atomic":
            w = v["atomic_w"] * (1 - v.get("atomic_loss", 4.8) / 100) ** years
        elif v["source"] == "reactor":
            w = power.engine(v) * (1 - v["engine_loss"] / 100) ** years
        else:
            w = np.zeros(n)
        return e.steps(id, "gain", w * (v["units"] if p["kind"] == "power" else 1.0) * (p["count"] if p["kind"] == "power" else 1.0))

    def case(self, p: dict[str, Any], e: Effects, a: int, n: int, warms: np.ndarray | float, times: float) -> net.Warm:
        """The warm case of a machine."""
        b, id = supply.box(p["values"], True), p["id"]
        on = 1.0 if self.up is None else np.repeat(self.up.stands[id], self.per)[a:a + n]
        return net.Warm(id, b.mass, e.steps(id, "leak", b.leak), b.low, b.high, e.steps(id, "heater", b.heater), (np.broadcast_to(np.asarray(warms, float), n) + b.own) * on,
                        self.outside[a:a + n], np.full(n, b.plate), self.falling.get(id, self.falls)[a:a + n], times=times)

    # -- the calculation ----------------------------------------------------------------------------------------------------------
    def group(self, part: str) -> str:
        """The net on which a part hangs: a rover with a source of its own is alone, everything else shares the net of the base."""
        return next((p["id"] for p in self.of["rover"] if p["id"] == part and p["values"]["source"] != "none"), "base")

    def run(self, faults: list[dict[str, Any]], first: int = 0, last: int | None = None, start: Result | None = None, touches: str | None = None) -> Result:
        """The days from `first` to before `last`. `start`: a run from whose state at the evening before `first` this one goes on.
        `touches`: the only net that differs from `start`; the values of all others are taken from there."""
        last = self.days if last is None else min(last, self.days)
        a, days, per = first * self.per, last - first, self.per
        n = days * per
        e = Effects(self.plan, faults, first, days, per, self.up.laid if self.up else None)
        r = Result(first, days)
        before = self._before(first, faults) if start else {}

        def state(id: str) -> net.State | None:
            if start is None or first == 0:
                return None
            _, was = start.nets[id]
            k = a - start.first * per - 1
            return net.State(float(was.charge[k]), {w: float(y[k]) for w, y in was.inside.items()})

        if touches in (None, "base"):
            if self.of["habitat"] or self.of["power"]:
                self._base(r, e, a, n, before, state)
        for p in self.of["rover"]:
            if touches in (None, self.group(p["id"])):
                self._rover(r, e, p, a, n, before, state)
        if self.people and touches in (None, "base"):
            self._stores(r, e, first, days, start)
        if touches is not None and start is not None:
            cut = slice(first - start.first, last - start.first)
            r.channels = {id: r.channels.get(id) or replace(c, y=c.y[cut]) for id, c in start.channels.items()}
        return r

    def _before(self, first: int, faults: list[dict[str, Any]]) -> dict[str, float]:
        """Dust that lay on the panels at the evening before the stretch."""
        if first == 0:
            return {}
        out, e = {}, Effects(self.plan, faults, 0, first, 1)
        for p in [*self.of["power"], *self.of["rover"]]:
            if p["values"].get("source") != "solar":
                continue
            rate, every = (p["values"]["dust"], p["values"]["cleaned"]) if p["kind"] == "power" else (p["how"]["settles"], p["how"]["wiped"])
            if self.v["body"] == "moon" and p["kind"] == "rover":
                rate = 0.0
            since = int((first - 1) // every * every) if every else 0
            out[p["id"]] = float(e.daily(p["id"], "dust", rate / 100)[since:first].sum())
        return out

    def _base(self, r: Result, e: Effects, a: int, n: int, before: dict[str, float], state: Any) -> None:
        dt, gain, use, capacity = self.dt, np.zeros(n), np.zeros(n), np.zeros(n)
        warm, tasks = [], []
        years = self.years[a:a + n]
        for p in self.of["power"]:
            v = p["values"]
            g = self.source(p, e, a, n, before)
            gain = gain + g
            capacity = capacity + e.steps(p["id"], "capacity", v["battery"] * v["depth"] / 100 * (1 - v["battery_fades"] / 100) ** years * p["count"])
            warm.append(self.case(p, e, a, n, 0.0, p["count"]))
        for p in self.of["habitat"]:
            v, k = p["values"], p["count"]
            if not self.of["power"]:
                gain = gain + np.where(self.dark[a:a + n], v["night_w"], v["day_w"]) * k
            capacity = capacity + v["battery"] * k * (1.0 if self.up is None else np.repeat(self.up.stands[p["id"]], self.per)[a:a + n])
            here = np.repeat(self.here[a // self.per:(a + n) // self.per], self.per)
            machines = e.steps(p["id"], "use", v["equipment_w"]) * (here + (1 - here) * self.v.get("asleep", 100.0) / 100)
            use = use + machines * k
            skin = (np.pi * v["across"] * v["long"] + np.pi / 2 * v["across"] ** 2) * v["modules"]
            heap = v["cover_cm"] / 100 / habitat.THROUGH_SOIL["co2" if self.c.gas == "co2" else ""]
            body = self.people * v["modules"] / self.houses * habitat.WARMTH
            warm.append(net.Warm(p["id"], v["warm_kg"], e.steps(p["id"], "leak", skin / (1 / v["through"] + heap)), v["low_c"] + 273.15, v["high_c"] + 273.15, e.steps(p["id"], "heater", v["heater"]),
                                 machines + body * here * (1.0 if self.up is None else np.repeat(self.up.stands[p["id"]], self.per)[a:a + n]), self.outside[a:a + n], e.steps(p["id"], "plate", v["plate"]), self.falling.get(p["id"], self.falls)[a:a + n], times=k))
        charging = self.walks["wh"][a // self.per:(a + n) // self.per].repeat(self.per) / (self.w.day / 3600)
        use = use + charging
        for p in self.of["plant"]:
            v = p["values"]
            watt = e.steps(p["id"], "output", self.flows[p["id"]].watt[a:a + n]) * p["count"]
            tasks.append(net.Task(p["id"], watt, self._shifts(v["runs"], n), min(self.reserve + 0.03, 1.0), self.reserve))
        for p in self.of["rover"]:
            if p["values"]["source"] == "none":
                tasks.append(net.Task(p["id"], np.full(n, self._charger(p) * p["count"]), self._shifts(24.0, n), min(self.reserve + 0.03, 1.0), self.reserve))
        grid = net.Net("base", gain, use, np.maximum(capacity, 1e-6), warm, tasks)
        c = net.run(grid, dt, state("base"))
        r.nets["base"] = grid, c
        self._watch(r, "base", "", grid, c)
        for p in self.of["habitat"]:
            inside = c.inside[p["id"]].reshape(-1, self.per) - 273.15
            r.channels[f"{p['id']}.cold"] = Channel(f"{p['id']}.cold", "Coldest air inside", "°C", inside.min(axis=1), 0.5, p["id"], True)
            r.channels[f"{p['id']}.hot"] = Channel(f"{p['id']}.hot", "Warmest air inside", "°C", inside.max(axis=1), 0.5, p["id"], True)
            r.channels[f"{p['id']}.heat"] = Channel(f"{p['id']}.heat", "Heating", "kWh", self._daily(c.heater[p["id"]]), 0.3, p["id"])
        for p in self.of["power"]:
            r.channels[f"{p['id']}.cold"] = Channel(f"{p['id']}.cold", "Coldest battery", "°C", c.inside[p["id"]].reshape(-1, self.per).min(axis=1) - 273.15, 0.5, p["id"], True)
            r.channels[f"{p['id']}.heat"] = Channel(f"{p['id']}.heat", "Heating", "kWh", self._daily(c.heater[p["id"]]), 0.05, p["id"])
        for p in self.of["plant"]:
            v = p["values"]
            rate = e.steps(p["id"], "output", self.flows[p["id"]].rate[a:a + n]) * c.works[p["id"]] * (1 - v["stops"] / 100) * p["count"]
            made = rate.reshape(-1, self.per).sum(axis=1) * dt / 3600
            r.made[p["id"]] = made
            r.channels[f"{p['id']}.made"] = Channel(f"{p['id']}.made", "Oxygen made", "kg", made, max(0.01 * float(made.max()), 1e-4), p["id"])

    def _shifts(self, hours: float, n: int) -> list[tuple[int, int]]:
        """Working hours of a machine. One that runs all day may begin again every two hours after it was switched off."""
        if hours >= 23.5:
            k = max(int(2 / 24 * self.per), 1)
            return [(i, min(i + k, n)) for i in range(0, n, k)]
        k = max(round(hours / 24 * self.per), 1)
        return [(i, min(i + k, n)) for i in range(0, n, self.per)]

    def _charger(self, p: dict[str, Any]) -> float:
        """W that a rover without a source of its own takes from the base: its average use, and a fifth more."""
        v, trip = p["values"], self.trips[p["id"]]
        box = supply.box(v, True)
        warms = v["rest_w"] + box.own
        heats = np.clip(box.leak * (box.low - self.outside) - warms, 0, box.heater)
        return float(v["rest_w"] + trip["extra"].mean() + heats.max()) / supply.BACK * 1.2

    def _daily(self, watt: np.ndarray) -> np.ndarray:
        """kWh of each day."""
        return watt.reshape(-1, self.per).sum(axis=1) * self.dt / 3.6e6

    def _watch(self, r: Result, id: str, part: str, grid: net.Net, c: net.Course) -> None:
        """The three values by which every battery is watched."""
        used = grid.use + sum(c.heater.values()) + sum(t.watt * c.works[t.id] for t in grid.tasks)
        came = self._daily(grid.gain)
        r.channels[f"{id}.given"] = Channel(f"{id}.given", "Electricity given", "kWh", came, max(0.02 * float(came.mean()), 1e-5), part)
        went = self._daily(used)
        r.channels[f"{id}.used"] = Channel(f"{id}.used", "Electricity used", "kWh", went, max(0.02 * float(went.mean()), 1e-5), part)
        r.channels[f"{id}.low"] = Channel(f"{id}.low", "Lowest charge of the battery", "%", (c.charge / grid.capacity).reshape(-1, self.per).min(axis=1) * 100, 1.0, part)

    def _rover(self, r: Result, e: Effects, p: dict[str, Any], a: int, n: int, before: dict[str, float], state: Any) -> None:
        v, id, trip = p["values"], p["id"], self.trips[p["id"]]
        if v["source"] == "none":
            grid = r.nets.get("base")
            gain = np.full(n, self._charger(p)) * (grid[1].works[id] if grid else 0.0) * supply.BACK
        else:
            gain = self.source(p, e, a, n, before)
        works = trip["works"][a:a + n]
        steady = e.steps(id, "use", v["rest_w"])
        case = self.case(p, e, a, n, steady + np.where(works, v["work_w"] - v["rest_w"], 0.0), 1.0)
        spells = [(max(b - a, 0), f - a) for b, f in trip["spells"] if f > a and b < a + n]
        task = net.Task(id, trip["extra"][a:a + n], [(b, min(f, n)) for b, f in spells], p["how"]["ready"] / 100, 0.15)
        fades = (1 - 3.0 / 100) ** self.years[a:a + n]
        grid = net.Net(id, gain, steady, np.maximum(e.steps(id, "capacity", v["battery"] * fades), 1e-6), [case], [task])
        c = net.run(grid, self.dt, state(id))
        r.nets[id] = grid, c
        self._watch(r, id, id, grid, c)
        km = (c.works[id] & trip["drives"][a:a + n]).reshape(-1, self.per).sum(axis=1) * trip["km"]
        r.km[id] = km
        r.channels[f"{id}.km"] = Channel(f"{id}.km", "Way driven", "km", km, max(0.02 * v["distance"], 1e-6), id)
        r.channels[f"{id}.cold"] = Channel(f"{id}.cold", "Coldest inside", "°C", c.inside[id].reshape(-1, self.per).min(axis=1) - 273.15, 0.5, id, True)

    def _stores(self, r: Result, e: Effects, first: int, days: int, start: Result | None) -> None:
        body, long = self.people * self.here[first:first + days], self.w.day / 86400
        weight = {p["id"]: p["count"] * p["values"]["modules"] / self.houses for p in self.of["habitat"]}  # share of the people who live there
        uses = {k: np.zeros(days) for k, _ in STORES}
        gets = {k: np.zeros(days) for k, _ in STORES}
        walks = {k: y[first:first + days] for k, y in self.walks.items()}
        takes = np.zeros(days)
        for p in self.of["habitat"]:
            v, share = p["values"], weight[p["id"]]
            back = {k: np.clip(e.daily(p["id"], k, v[k]), 0, 100) / 100 for k in ("water_back", "oxygen_back")}
            uses["oxygen"] += body * share * habitat.OXYGEN * long * (1 - back["oxygen_back"])
            uses["water"] += body * share * v["water_day"] * long * (1 - back["water_back"])
            uses["food"] += body * share * v["food_day"] * long * (1 - v["food_grown"] / 100)
            locks = walks["uses"] * share if self.of["suit"] else self.here[first:first + days] * v["locks"] / 7 * p["count"]
            uses["air"] += e.daily(p["id"], "air", v["leaks"] * v["modules"] * p["count"] * long) + locks * v["lost"]
            takes += e.daily(p["id"], "co2", v["co2_kg"]) * p["count"]
        uses["oxygen"] += walks["oxygen"]
        uses["water"] += walks["water"]
        for p in self.of["plant"]:
            if p["how"]["to"] == "people":
                gets["oxygen"] += r.made[p["id"]]
        for s in self.plan["supplies"]:
            if first <= s["day"] < first + days:
                for k, _ in STORES:
                    gets[k][s["day"] - first] += s[k]
        for k, name in STORES:
            have = float(start.stores[k][first - start.first - 1]) if start and first else float(self.v[f"{k}_kg"])
            begin, level, lacked = have, np.zeros(days), np.zeros(days)
            for d, (g, u) in enumerate(zip(gets[k].tolist(), uses[k].tolist(), strict=True)):
                have += g - u
                if have < 0:
                    lacked[d], have = -have, 0.0
                level[d] = have
            r.stores[k], r.lacked[k] = level, lacked
            came, went = float(gets[k].sum()), float(uses[k].sum() - lacked.sum())
            r.mass[k] = {"first": begin, "came": came, "used": went, "left": have, "error": abs(begin + came - went - have) / max(begin + came, 1e-9)}
            r.channels[f"store.{k}"] = Channel(f"store.{k}", name, "kg", level, 0.3 if k in ("oxygen", "air") else 1.0)
        # what people breathe out, against what the machines take out: the pressure at which the two are equal
        r.co2 = 400.0 * body * habitat.CARBON / np.maximum(takes, 1e-6)
        r.channels["air.co2"] = Channel("air.co2", "Carbon dioxide in the air", "Pa", np.minimum(r.co2, 20000.0), 10.0)


def dose(m: Model) -> tuple[float, float]:
    """mSv that one person receives in a stay, and the part of it from walks."""
    stay = min(m.v["stay"], m.days) * m.w.day / 86400
    body = "mars" if m.v["body"] == "mars" else "moon"
    shields = [(v["thick_mm"] * 0.27 if v["wall"] == "metal" else v["areal"] / 10) + v["extra"] + v["cover_cm"] * v.get("soil_density", habitat.SOIL_DENSITY) / 1e4 for v in (p["values"] for p in m.of["habitat"])]
    inside = m.c.dose * habitat.behind(habitat.COSMIC[body], min(shields)) if shields else m.c.dose
    out = float(m.walks["hours"].sum()) / max(m.people, 1) / (m.days * m.w.day / 3600)  # share of the time that each one is outside
    return stay * (inside * (1 - out) + m.c.dose * out), stay * m.c.dose * out

