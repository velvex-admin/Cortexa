"""Where and how an invention is tried: the cases that each step of the ladder asks for (D-81).

A step holds only when every case in it holds. The conditions come from the real place, or from a test facility of the register
with its real limits.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from cortexa.astro import frozen
from cortexa.core.errors import CortexaError
from cortexa.environment.horizon import LEVEL, Horizon
from cortexa.environment.provider import Environment
from cortexa.proving import suit
from cortexa.proving.surroundings import Course, on_mars, on_moon, steady

SEASONS = ("spring", "summer", "autumn", "winter")
WARMER = 10.0  # degrees beyond the expected extremes (GSFC-STD-7000B, protoflight)
HARDER = 1.1  # a tenth more work than planned


@dataclass(frozen=True, slots=True)
class Case:
    name: str
    course: Course
    values: dict[str, Any]
    dusty: bool = False
    harder: float = 1.0
    note: str = ""
    leave: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Step:
    level: int
    id: str
    name: str
    about: str
    real: str  # what the real rule asks for at this level
    run: bool = True


STEPS: tuple[Step, ...] = (
    Step(1, "described", "Described", "The invention has a name and a purpose in words.", "trl-1", False),
    Step(2, "complete", "Concept complete", "Every property that the calculations need has a value.", "trl-2", False),
    Step(3, "numbers", "Key numbers calculated", "The planned day under the average conditions of the place.", "trl-3"),
    Step(4, "laboratory", "Parts in the laboratory", "Every part for the whole planned time in a vacuum vessel at room temperature. The cooling is tried for its greatest power, not for a day's water.", "trl-4"),
    Step(5, "conditions", "Parts under the conditions of the place", "Every part for the whole planned time at the coldest and at the warmest hour of the planned day, held steady.", "trl-5"),
    Step(6, "facility", "Whole day in a test facility", "The whole invention for the planned day in a facility on Earth that can produce the conditions.", "trl-6"),
    Step(7, "place", "At the place itself", "The planned day in every season, in dust, and in the worst case.", "trl-7"),
    Step(8, "sequence", "Full test sequence", "All worst cases again with margins: 10 °C beyond the extremes, a tenth more work, dusty cover, pressure raised by a fifth.", "trl-8"),
    Step(9, "mission", "Used in a mission", "The invention is used in a mission that succeeds.", "trl-9", False),
)
BY_ID = {s.id: s for s in STEPS}


def season(ls: float) -> str:
    return SEASONS[int(ls // 90) % 4]


class Trials:
    def __init__(self, env: Environment, facilities: dict[str, dict[str, Any]]) -> None:
        self.env, self.facilities = env, facilities

    # -- the place ------------------------------------------------------------------------------------------------------
    def _horizon(self, body: str, lat: float, lon: float) -> Horizon:
        return self.env.horizons.at(body, lat, lon) if self.env.horizons.known(body) else LEVEL

    def _gravity(self, body: str, lat: float) -> float:
        c = self.env.astro.constants(body)
        return float(c.get("gravity") or c["gm"] / c["equatorial_radius"] ** 2)

    def mars(self, v: dict[str, Any], ls: float, *, storm: bool = False, start: float | None = None, wind: str = "usual") -> Course:
        lat, lon = v["lat"], v["lon"]
        g = self.env.ground("mars", lat, lon)
        return on_mars(self.env, lat, lon, ls=ls, storm=storm, start=v.get("begins", 8.0) if start is None else start, gravity=self._gravity("mars", lat),
                       height=g["height"] if g else 0.0, horizon=self._horizon("mars", lat, lon), wind=wind)

    def moon(self, v: dict[str, Any], sun: float | None = None) -> Course:
        """`sun`: the moment of this lunar day when the Sun stands nearest to that height in the morning; None: the moment at which the world is held."""
        lat, lon = v["lat"], v["lon"]
        et = frozen.ground_time(self.env.astro, "moon")
        h = self._horizon("moon", lat, lon)
        if sun is not None:
            length = self.env.solar_day("moon")
            t = et + np.arange(0, 360) / 360 * length
            height, _ = self.env.astro.track("moon", lat, lon, t)
            rising = np.r_[np.diff(height), height[0] - height[-1]] > 0
            et = float(t[int(np.argmin(np.where(rising, np.abs(height - sun), 999)))])
        return on_moon(self.env, lat, lon, et, horizon=h, gravity=self._gravity("moon", lat))

    def now(self) -> float:
        return float(self.env.astro.season("mars", frozen.ground_time(self.env.astro, "mars")))

    def extremes(self, v: dict[str, Any]) -> tuple[Course, Course]:
        """The coldest and the warmest hour of the planned day in the season in which the world is held, each held steady."""
        if v["body"] == "mars":
            c = self.mars(v, self.now())
            inside = np.nonzero(c.t <= (88775.0 if v["night"] == "yes" else v["hours"] * 3600))[0]
        else:
            c = self.moon(v)
            inside = np.arange(len(c.t)) if v["night"] == "yes" else np.nonzero((c.sun > 0) & (c.beam > 0))[0]
            inside = inside if len(inside) else np.arange(len(c.t))
        return self._hold(c, int(inside[np.argmin(c.ground[inside])]), "Coldest hour"), self._hold(c, int(inside[np.argmax(c.ground[inside])]), "Warmest hour")

    @staticmethod
    def _hold(c: Course, i: int, name: str) -> Course:
        t = np.array([0.0, 86400.0 * 3])
        def f(y: np.ndarray) -> np.ndarray:
            return np.full(2, float(y[i]))
        return Course(name, t, c.gas, f(c.pressure), f(c.air), f(c.wind), f(c.ground), f(c.sky), f(c.beam), f(c.spread), f(c.sun), c.albedo, c.gravity, c.dose, c.notes,
                      {"ground": float(c.ground[i])})

    @staticmethod
    def shifted(c: Course, by: float) -> Course:
        """The same day, warmer or colder by some degrees everywhere."""
        up = (np.maximum(c.ground, 60) + by) / np.maximum(c.ground, 60)
        return replace(c, air=c.air + by, ground=c.ground + by, sky=c.sky * up**4, name=c.name)

    # -- a facility -------------------------------------------------------------------------------------------------------
    def fits(self, id: str, target: Course, hours: float) -> tuple[Course, list[str], list[str]]:
        """What a facility makes of the conditions of a place: the conditions it reaches, what keeps it from being valid, and what is missing."""
        e = self.facilities.get(id)
        if e is None:
            raise CortexaError("This is not a test facility of the register.")
        limit = {k: f.get("value") for k, f in e.get("limits", {}).items()}
        bars, lacks = [], []
        wide = min([w for w in (limit.get("diameter_m"), limit.get("width_m")) if w] or [0])
        if wide < 2:
            bars.append(f"it is {wide:g} m wide, too narrow for a person in a suit" if wide else "its size is not published")
        if "vacuum" not in e.get("tests", []) or limit.get("pressure_min_pa") is None:
            bars.append("it cannot make the low pressure of the place")
        elif limit["pressure_min_pa"] > max(float(target.pressure.min()), 0.1):
            bars.append(f"its lowest pressure is {limit['pressure_min_pa']:g} Pa")
        used = target.t <= hours * 3600
        cold = float(min(target.ground[used].min(), target.air[used].min())) - 273.15
        hot = float(max(target.ground[used].max(), target.air[used].max())) - 273.15
        if limit.get("temperature_min_c") is None:
            bars.append("its temperatures are not published")
        elif limit["temperature_min_c"] > cold + 1:
            bars.append(f"it cools to {limit['temperature_min_c']:g} °C, and the place reaches {cold:.0f} °C")
        if limit.get("temperature_max_c") is not None and limit["temperature_max_c"] < hot - 1:
            bars.append(f"it warms to {limit['temperature_max_c']:g} °C, and the place reaches {hot:.0f} °C")
        elif limit.get("temperature_max_c") is None and hot > 30:
            lacks.append(f"warmth: no upper temperature is published, and the place reaches {hot:.0f} °C")
        wind, beam, spread = target.wind, target.beam, target.spread
        if target.gas and target.wind[used].max() > 1:
            top = limit.get("wind_max_ms") or 0.0
            if top < target.wind[used].max():
                lacks.append("wind" if not top else f"wind above {top:g} m/s")
            wind = np.minimum(target.wind, top)
        if target.beam[used].max() > 20:
            sun = limit.get("sun_w_m2") or 0.0
            if sun < target.beam[used].max():
                lacks.append("sunlight")
            if not sun:
                beam, spread = np.zeros_like(beam), np.zeros_like(spread)
        if "gravity" not in e.get("tests", []):
            lacks.append("the weaker gravity")
        # walls stand for the ground and the sky together
        got = replace(target, name=e["name"], wind=wind, beam=beam, spread=spread, notes=(f"Walls as cold as the place demands. Not reproduced: {', '.join(lacks) or 'nothing of importance'}.",))
        return got, bars, lacks

    def candidates(self, v: dict[str, Any]) -> list[dict[str, Any]]:
        target = self.mars(v, self.now()) if v["body"] == "mars" else self.moon(v)
        out = []
        for id, e in self.facilities.items():
            _, bars, lacks = self.fits(id, target, v["hours"])
            out.append({"id": id, "name": e["name"], "country": e["country"], "lat": e.get("lat"), "lon": e.get("lon"), "able": not bars, "bars": bars, "lacks": lacks})
        return sorted(out, key=lambda x: (not x["able"], len(x["lacks"]), x["name"]))

    # -- the cases of a step ----------------------------------------------------------------------------------------------
    def cases(self, step: str, v: dict[str, Any], facility: str | None = None) -> list[Case]:
        mars = v["body"] == "mars"
        if step == "numbers":
            c = self.mars(v, self.now()) if mars else self.moon(v)
            hours = c.t <= v["hours"] * 3600
            def mean(y: np.ndarray) -> float:
                return float(y[hours].mean())
            flat = steady("Average conditions", hours=72, gas=c.gas, pressure=mean(c.pressure), air=mean(c.air), wind=mean(c.wind), ground=mean(c.ground),
                          beam=mean(c.beam), spread=mean(c.spread), sun=mean(np.clip(c.sun, 0, 90)), albedo=c.albedo, gravity=c.gravity)
            return [Case("Average conditions of the planned day", replace(flat, sky=np.full(2, mean(c.sky)), dose=c.dose), v)]
        if step == "laboratory":
            gravity = self._gravity(v["body"], v["lat"])
            return [Case("Vacuum vessel at 20 °C", steady("Vacuum vessel", hours=72, ground=293.15, gravity=gravity), v, leave=("water",))]
        if step == "conditions":
            cold, warm = self.extremes(v)
            return [Case(f"Coldest hour held, ground {cold.ground[0] - 273.15:.0f} °C", cold, v), Case(f"Warmest hour held, ground {warm.ground[0] - 273.15:.0f} °C", warm, v)]
        if step == "facility":
            if not facility:
                raise CortexaError("Choose the facility first.")
            got, bars, _ = self.fits(facility, self.mars(v, self.now()) if mars else self.moon(v), v["hours"])
            if bars:
                raise CortexaError(f"{got.name} cannot be used for this test: {'; '.join(bars)}.")
            return [Case(got.name, got, v, note=" ".join(got.notes))]
        worst = self.worst(v)
        if step == "place":
            if mars:
                year = [Case(f"Planned day in northern {season(ls)} (solar longitude {ls}°)", self.mars(v, ls), v) for ls in (45, 135, 225, 315)]
                return year + worst
            return [Case("The day at which the world is held", self.moon(v), v), *worst]
        if step == "sequence":
            hard = v | {"pressure": v["pressure"] * suit.PROOF}
            return [Case(c.name + ", with margins", self.shifted(c.course, -WARMER if c.course.facts.get("cold") else WARMER), hard | {"strength": hard["strength"] * suit.PROOF, **(
                {"strength_trunk": hard["strength_trunk"] * suit.PROOF} if hard.get("strength_trunk") else {})}, True, HARDER, c.note) for c in worst]
        raise CortexaError("This step is not a test.")

    def worst(self, v: dict[str, Any]) -> list[Case]:
        def mark(c: Course, cold: bool) -> Course:
            return replace(c, facts={**c.facts, "cold": cold})
        if v["body"] == "mars":
            years = {ls: self.mars(v, ls, start=0.0) for ls in range(15, 360, 30)}
            coldest, warmest = min(years, key=lambda k: float(years[k].air.mean())), max(years, key=lambda k: float(years[k].ground.max()))
            night = v["night"] == "yes"
            return [Case(f"Coldest season (solar longitude {coldest}°){', beginning at midnight' if night else ''}, in strong wind",
                         mark(self.mars(v, coldest, start=0.0 if night else None, wind="gusts"), True), v),
                    Case(f"Warmest season (solar longitude {warmest}°), beginning at 10 o'clock, dusty cover", mark(self.mars(v, warmest, start=10.0), False), v, True),
                    Case("Global dust storm as in 2018, dusty cover", mark(self.mars(v, 195, storm=True), True), v, True)]
        top = float(self.env.daylight("moon", v["lat"], v["lon"], frozen.ground_time(self.env.astro, "moon"))["highest"])
        cases = [Case("Early morning, Sun just up", mark(self.moon(v, min(3.0, top)), True), v)]
        if top > 5:
            cases.append(Case(f"Noon, Sun at {top:.0f}°, dusty cover", mark(self.moon(v, top), False), v, True))
        if v["night"] == "yes":
            dark = self.moon(v, -20.0 if top > 5 else -2.0)
            cases.append(Case("Night", mark(replace(dark, beam=np.zeros_like(dark.beam)), True), v))
        return cases


def run(cases: list[Case]) -> dict[str, Any]:
    """Every case, the weakest first in the summary."""
    days = [(c, suit.day(c.values, c.course, dusty=c.dusty, harder=c.harder, leave=c.leave)) for c in cases]
    bad = [(c, d) for c, d in days if not d.holds]
    if not bad:
        shortest = min(days, key=lambda x: x[1].hours)
        outcome, summary = "within_limits", (f"Holds in all {len(days)} cases. " if len(days) > 1 else "") + shortest[1].summary
    else:
        outcome = "insufficient_data" if any(d.outcome == "insufficient_data" for _, d in bad) else "exceeds_limit"
        summary = f"{len(bad)} of {len(days)} cases {"does" if len(bad) == 1 else "do"} not hold. {bad[0][0].name}: {bad[0][1].summary}" if len(days) > 1 else bad[0][1].summary
    return {"outcome": outcome, "summary": summary,
            "cases": [{"name": c.name, "dusty": c.dusty, "note": c.note, "conditions": conditions(c.course, c.values["hours"] if c.values.get("hours") else 8), **d.as_dict()} for c, d in days]}


def conditions(c: Course, hours: float) -> dict[str, Any]:
    inside = c.t <= hours * 3600 if len(c.t) > 2 else np.ones(len(c.t), bool)
    def span(y: np.ndarray, off: float = 0.0) -> list[float]:
        return [round(float(y[inside].min()) - off, 1), round(float(y[inside].max()) - off, 1)]
    out: dict[str, Any] = {"ground": span(c.ground, 273.15), "sun": span(c.sun), "gravity": round(c.gravity, 2)}
    if c.gas:
        out |= {"pressure": span(c.pressure), "air": span(c.air, 273.15), "wind": span(c.wind)}
    return out
