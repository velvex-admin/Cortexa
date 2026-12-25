"""A rocket as the flight sees it: what burns when, how heavy it is at every moment, and one ledger of propellant.

The mass and the thrust in empty space depend only on time, never on the path: the engines run at full thrust until the
crew or the cargo would feel more than the allowed acceleration, and are then throttled as far as they can be. So the whole
timetable is worked out once, before the first path is tried.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from cortexa.core.errors import NoData

G0 = 9.80665
SEA = 101325.0
SEPARATION = 3.0  # seconds without thrust between two stages
FINE = 0.05  # seconds: grain of the timetable


@dataclass(frozen=True, slots=True)
class Stage:
    name: str
    dry: float
    propellant: float
    thrust: float  # in vacuum, of all engines of the stage together (of one booster), newtons
    isp: float  # in vacuum, seconds
    thrust_sea: float = 0.0  # 0: an engine made for space, used in space
    count: int = 1
    role: str = "stage"  # booster, core, stage
    solid: bool = False
    throttle: float = 0.6  # the least share of full thrust a liquid engine can run at
    kept: float = 0.0  # propellant that never burns or is kept for landing, kg
    pause: float = SEPARATION  # seconds without thrust before the next stage
    engine: str = ""
    restarts: bool | None = None
    basis: str = "published"
    engines: int = 1
    peak: float = 1.0  # a solid booster: its push at lift-off against the mean of its burn; from there it falls evenly
    lost: tuple[float, float] | None = None  # a failure to test: after which share of the propellant, and which share of the thrust is left

    def failing(self, share: float) -> Stage:
        """This stage, one of whose engines stops after `share` of the propellant. With one engine the rest is dead weight."""
        if self.engines > 1:
            return replace(self, lost=(share, (self.engines - 1) / self.engines))
        return replace(self, kept=self.kept + (1 - share) * self.usable)

    @property
    def flow(self) -> float:
        return self.thrust / (self.isp * G0)

    def push(self, left: float) -> float:
        """How hard a solid booster pushes with `left` kg to burn, against its mean. The burn takes as long as with an even push."""
        if self.peak <= 1.0:
            return 1.0
        p, u = self.peak, min(max(1 - left / self.usable, 0.0), 1.0)
        return max(math.sqrt(p * p - 4 * (p - 1) * u), 2 - p)

    @property
    def usable(self) -> float:
        return max(self.propellant - self.kept, 0.0)

    @property
    def area(self) -> float:
        """What air pressure takes from the thrust, N/Pa."""
        return max(0.0, (self.thrust - self.thrust_sea) / SEA) if self.thrust_sea else 0.0


@dataclass(frozen=True, slots=True)
class Vehicle:
    name: str
    stages: tuple[Stage, ...]
    payload: float
    diameter: float
    fairing: float = 0.0
    most_g: float = 5.0
    drag: float = 1.0
    beside: float = 1.0  # how hard the middle burns while boosters stand beside it
    basis: str = "published"
    notes: tuple[str, ...] = ()
    entry: str = ""
    fitted: bool = False  # already adapted to a world with less weight

    @property
    def mass(self) -> float:
        return self.payload + self.fairing + sum((s.dry + s.propellant) * s.count for s in self.stages)

    def carrying(self, payload: float) -> Vehicle:
        return replace(self, payload=payload)

    @property
    def frontal(self) -> float:
        side = sum(s.count * 0.8 for s in self.stages if s.role == "booster")
        # Boosters stand beside the core. Their own front counts, a little less because they hide in its wake.
        d = self.diameter
        big = math.pi * d * d / 4
        small = [s for s in self.stages if s.role == "booster"]
        if small:
            # Without a diameter of their own in the timetable they are taken from their share of propellant.
            core = max((s.propellant for s in self.stages if s.role == "core"), default=small[0].propellant)
            share = min((small[0].propellant / max(core, 1.0)) ** (2 / 3), 1.0)
            big *= 1 + side * share
        return big * self.drag

    @property
    def last(self) -> Stage:
        return self.stages[-1]


@dataclass(slots=True)
class Piece:
    """A stretch of the flight in which nothing is lit, put out or dropped."""

    start: float
    end: float
    stage: int  # the stage that gives the thrust, or the one about to
    label: str


@dataclass(slots=True)
class Timetable:
    at: np.ndarray
    mass: np.ndarray
    thrust: np.ndarray  # in vacuum
    area: np.ndarray
    pieces: list[Piece]
    events: list[dict[str, Any]]
    last_light: float  # when the last stage is lit
    ideal: np.ndarray = field(default_factory=lambda: np.zeros(0))  # speed gained in empty space until then

    @property
    def end(self) -> float:
        return self.pieces[-1].end


def timetable(v: Vehicle, *, core_throttle: float = 1.0, fairing_at: float | None = None, bucket: tuple[float, float, float] | None = None) -> Timetable:
    """`core_throttle`: how hard the middle burns while boosters stand beside it. `bucket`: from, to, share: less thrust around the
    greatest dynamic pressure, as many rockets do."""
    at, mass, thrust, area = [0.0], [v.mass], [0.0], [0.0]
    pieces: list[Piece] = []
    events: list[dict[str, Any]] = []
    t, m = 0.0, v.mass
    boosters = [s for s in v.stages if s.role == "booster"]
    line = [s for s in v.stages if s.role != "booster"]
    index = {id(s): i for i, s in enumerate(v.stages)}
    fairing = v.fairing if fairing_at is not None else 0.0
    side = [[s, s.usable, True] for s in boosters]
    first = True

    def note(kind: str, stage: Stage | None, dropped: float = 0.0, **more: Any) -> None:
        events.append({"t": round(t, 2), "kind": kind, "stage": index[id(stage)] if stage else None, "name": stage.name if stage else "",
                       "dropped_kg": dropped, "mass_kg": m, **more})

    def push(end_t: float, label: str, st: int) -> None:
        if end_t > (pieces[-1].end if pieces else 0.0) + 1e-9:
            pieces.append(Piece(pieces[-1].end if pieces else 0.0, end_t, st, label))

    def log(f: float, a: float) -> None:
        at.append(t)
        mass.append(m)
        thrust.append(f)
        area.append(a)

    last_light = 0.0
    # A solid first stage pushes alone and the middle is lit in the air: then the boosters are the first of the line.
    alone = bool(boosters) and not any(s.role == "core" for s in line)
    order: list[Stage | None] = ([None] if alone else []) + list(line)
    for k, s in enumerate(order):
        left = s.usable if s else 0.0
        failed = False
        if s is not None:
            last_light = t
            note("lit", s)
        if first:
            for b, *_ in side:
                note("lit", b)
        while left > 1e-9 or (s is None and any(x[2] for x in side)) or (first and any(x[2] for x in side)):
            burning = [x for x in side if x[2]] if first else []
            hard = {id(x): x[0].push(x[1]) for x in burning}
            f_side = sum(x[0].thrust * x[0].count * hard[id(x)] for x in burning)
            flow_side = sum(x[0].flow * x[0].count * hard[id(x)] for x in burning)
            a_side = sum(x[0].area * x[0].count for x in burning)
            share = 0.0
            health = 1.0
            if s and s.lost and left <= (1 - s.lost[0]) * s.usable + 1e-6:
                health = s.lost[1]
                if not failed:
                    failed = True
                    note("engine out", s)
            if s and left > 1e-9:
                share = 1.0
                if not s.solid:
                    if burning:
                        share = max(min(core_throttle, v.beside), s.throttle)
                    if bucket and bucket[0] <= t < bucket[1] and k == 0:
                        share = min(share, max(bucket[2], s.throttle))
                    room = v.most_g * G0 * m - f_side
                    share = min(share, max(room / (s.thrust * s.count * health), s.throttle))
            share *= health
            f = f_side + (s.thrust * s.count * share if s else 0.0)
            a = a_side + (s.area * s.count * health if s and share else 0.0)
            flow_line = s.flow * s.count * share if s else 0.0
            step = FINE
            if flow_line and s:
                step = min(step, left * s.count / flow_line)
                if s.lost and not failed:
                    step = min(step, (left - (1 - s.lost[0]) * s.usable) * s.count / flow_line + 1e-9)
            for x in burning:
                step = min(step, x[1] / (x[0].flow * hard[id(x)]))
            if fairing and fairing_at is not None and t < fairing_at:
                step = min(step, max(fairing_at - t, 1e-9))
            log(f, a)
            t += step
            m -= (flow_line + flow_side) * step
            if s:
                left -= flow_line / s.count * step
            log(f, a)
            for x in burning:
                x[1] -= x[0].flow * hard[id(x)] * step
                if x[1] <= 1e-6:
                    x[2] = False
            if burning and not any(x[2] for x in side):
                push(t, "boosters", index[id(burning[0][0])])
                gone = sum((x[0].dry + x[0].kept) * x[0].count for x in side)
                m -= gone
                note("boosters off", side[0][0], gone)
            if fairing and fairing_at is not None and t >= fairing_at - 1e-9 and s is not None:
                push(t, s.name, index[id(s)])
                m -= fairing
                events.append({"t": round(t, 2), "kind": "fairing off", "stage": None, "name": "Fairing", "dropped_kg": fairing, "mass_kg": m})
                fairing = 0.0
            if left <= 1e-9 and not (first and any(x[2] for x in side)):
                break
        first = False
        if s is not None:
            push(t, s.name, index[id(s)])
            note("burnt out", s)
        if k < len(order) - 1:
            wait = s.pause if s else 1.0
            gone = (s.dry + s.kept) * s.count if s else 0.0
            m -= gone
            if s is not None:
                note("dropped", s, gone)
            log(0.0, 0.0)
            t += wait
            log(0.0, 0.0)
            push(t, "coast", index[id(order[k + 1])])  # type: ignore[arg-type]
    if fairing:  # never above the air while burning: it goes with the payload
        events.append({"t": round(t, 2), "kind": "fairing kept", "stage": None, "name": "Fairing", "dropped_kg": 0.0, "mass_kg": m})
    a_t, a_m, a_f = np.array(at), np.array(mass), np.array(thrust)
    dv = np.concatenate([[0.0], np.cumsum(np.diff(a_t) * 0.5 * (a_f[1:] / a_m[1:] + a_f[:-1] / a_m[:-1]))])
    return Timetable(a_t, a_m, a_f, np.array(area), pieces, events, last_light, dv)


WORDS = {"p": "published", "m": "measured", "e": "estimate"}
ORDER = {"measured": 0, "published": 1, "estimate": 2, "entered": 3}
NEEDED = ("propellant_kg", "dry_mass_kg", "thrust_vac_n", "isp_vac_s")  # without these a stage cannot fly
RESIDUE = 0.003  # of the propellant stays in tanks and pipes: about what the Saturn V left behind


def known(stage: dict[str, Any], engine: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The figures of a stage, with what follows from the engine that is named for it. Nothing is guessed here."""
    out = dict(stage["figures"])
    ours, n = engine.get("figures") or {}, int(stage.get("engines") or 1)

    def has(f: dict[str, Any], key: str) -> bool:
        return (f.get(key) or {}).get("value") is not None

    for key in ("isp_vac_s", "thrust_vac_n"):
        # where a stage says itself that the figure is not published, the engine flies in another form and its own figure does not hold
        if key not in out and has(ours, key):
            many = n if key == "thrust_vac_n" else 1
            out[key] = {**ours[key], "value": ours[key]["value"] * many, "note": f"{many} × {engine['name']}" if many > 1 else f"Figure of the engine {engine['name']}"}
    if not has(out, "thrust_vac_n") and has(out, "thrust_sl_n") and has(out, "isp_vac_s"):
        sea = out["thrust_sl_n"]
        low = (out.get("isp_sl_s") or ours.get("isp_sl_s") or {}).get("value")
        share = low / out["isp_vac_s"]["value"] if low else 0.7 if "lh2" in stage["propellants"] else 0.9
        out["thrust_vac_n"] = {**sea, "value": sea["value"] / min(share, 1.0), "basis": "estimate", "note": "Worked out from the thrust at sea level."}
    return out


def from_register(entry: dict[str, Any], engines: dict[str, dict[str, Any]], payload: float, *, fairing: bool = True,
                  kept: dict[int, float] | None = None) -> Vehicle:
    """The rocket of an entry of the register. What nobody has published is refused, not invented."""
    if entry.get("air_launched"):
        raise NoData(f"{entry['name']} starts from an aircraft high in the air. Cortexa calculates starts from the ground only.")
    stages: list[Stage] = []
    worst, notes = "measured", []
    for i, s in enumerate(entry.get("stages") or []):
        engine = engines.get(s.get("engine") or "", {})
        fig = known(s, engine)

        def get(key: str, fig: dict[str, Any] = fig) -> tuple[float | None, str]:
            x = fig.get(key) or {}
            return x.get("value"), x.get("basis") or "not_published"

        need = {}
        for key, word in (("dry_mass_kg", "empty mass"), ("propellant_kg", "propellant"), ("isp_vac_s", "specific impulse")):
            value, basis = get(key)
            if value is None:
                raise NoData(f"{entry['name']}: the {word} of “{s['name']}” is not published, so its flight cannot be calculated.")
            need[key] = float(value)
            worst = basis if ORDER.get(basis, 2) > ORDER[worst] else worst
            if basis == "estimate":
                notes.append(f"{s['name']}: the {word} is an outside estimate.")
            elif basis == "entered":
                notes.append(f"{s['name']}: the {word} was entered by you. The real one is not published.")
        solid = s["propellants"] == "solid"
        thrust, _ = get("thrust_vac_n")
        sea, _ = get("thrust_sl_n")
        burn, _ = get("burn_s")
        if solid and burn:  # published peaks differ; what counts is the whole push spread over the burn
            mean = need["propellant_kg"] * need["isp_vac_s"] * G0 / burn
            sea = mean * (min(sea / thrust, 0.95) if sea and thrust else 0.92)
            thrust = mean
            top, middle = get("thrust_peak_sl_n")[0], get("thrust_sl_n")[0]
            peak = min(max(top / middle, 1.0), 1.9) if top and middle and s["role"] == "booster" else 1.0
        else:
            peak = 1.0
        if thrust is None:
            raise NoData(f"{entry['name']}: the thrust of “{s['name']}” is not published, so its flight cannot be calculated.")
        if not sea:
            if s["role"] in ("booster", "core"):  # it starts at sea level: the loss is that of its specific impulse there, or a usual one
                low = (fig.get("isp_sl_s") or {}).get("value")
                sea = thrust * (low / need["isp_vac_s"] if low else 0.7 if "lh2" in s["propellants"] else 0.9)
            else:
                sea = 0.0
        low = ((engine.get("figures") or {}).get("throttle_min_pct") or {}).get("value")
        n = int(s.get("engines") or 1)
        fewer = max(1, round(n / 3)) / n  # in a cluster engines can also be shut down early, as in the Saturn V
        stages.append(Stage(s["name"], need["dry_mass_kg"], need["propellant_kg"], float(thrust), need["isp_vac_s"], float(sea),
                            int(s.get("count") or 1), s["role"], solid, 1.0 if solid else (low / 100 if low else 0.6) * fewer,
                            need["propellant_kg"] * (0.0 if solid else RESIDUE) + (kept or {}).get(i, 0.0), engine=s.get("engine") or "",
                            basis=worst, engines=n, peak=peak))
    if not stages:
        raise NoData(f"{entry['name']}: its stages are not published, so its flight cannot be calculated.")
    f = entry["figures"]
    d = (f.get("diameter_m") or {}).get("value")
    if d is None:
        raise NoData(f"{entry['name']}: its diameter is not published, so the drag of the air cannot be calculated.")
    if fairing:
        d = max(d, (f.get("fairing_diameter_m") or {}).get("value") or 0.0)
    shroud = (f.get("fairing_mass_kg") or {}).get("value") if fairing else 0.0
    if shroud is None:
        wide = (f.get("fairing_diameter_m") or {}).get("value") or d
        shroud = 72.0 * wide**2  # 1,900 kg at 5.2 m (Falcon 9), 44 kg at 1.2 m would be 104 kg: on the heavy side for small ones
        notes.append(f"The mass of the fairing is not published: {shroud:,.0f} kg is taken, in proportion to that of Falcon 9.")
    return Vehicle(entry["name"], tuple(stages), payload, float(d), float(shroud), basis=worst, notes=tuple(notes), entry=entry["id"])
