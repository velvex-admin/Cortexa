"""One battery and everything that hangs on it, step by step: sources, steady loads, warm rooms, and tasks that wait for enough charge.

Every watt-hour is booked, so that at the end what came in can be compared with what went out.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from cortexa.proving import physics as ph
from cortexa.proving.supply import BACK, SPECIFIC


@dataclass(slots=True)
class Warm:
    """A room or a case whose temperature must be held. One value for each step; `times`: how many there are alike."""

    id: str
    mass: float  # kg that store warmth
    leak: np.ndarray  # W/K
    low: float  # K
    high: float  # K
    heater: np.ndarray  # W at most
    warms: np.ndarray  # W set free inside by machines and people
    outside: np.ndarray  # K
    plate: np.ndarray  # m² of radiator
    falls: np.ndarray  # W/m² of warmth and light that falls on the radiator and is taken in
    emits: float = 0.85
    times: float = 1.0


@dataclass(slots=True)
class Task:
    """Work that begins only when the battery holds `start`, and stops below `floor` (shares). `spells`: first step and the step after the last."""

    id: str
    watt: np.ndarray
    spells: list[tuple[int, int]]
    start: float
    floor: float


@dataclass(slots=True)
class Net:
    id: str
    gain: np.ndarray  # W
    use: np.ndarray  # W, steady loads
    capacity: np.ndarray  # Wh that may be used
    warm: list[Warm] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)


@dataclass(slots=True)
class State:
    charge: float | None = None  # Wh; None: full
    inside: dict[str, float] = field(default_factory=dict)  # K


@dataclass(slots=True)
class Course:
    """What happened, at every step. Energies in Wh for each step."""

    charge: np.ndarray  # Wh at the end of the step
    inside: dict[str, np.ndarray]
    heater: dict[str, np.ndarray]  # W of all rooms of this kind
    works: dict[str, np.ndarray]  # for each task: does it run?
    refused: dict[str, int]  # spells that did not begin because the battery was too low
    broken: dict[str, int]  # spells that were cut short
    short: np.ndarray  # Wh that were lacking
    spilled: np.ndarray  # Wh that nothing could take
    lost: np.ndarray  # Wh lost in the battery
    began: float  # Wh in the battery at the beginning

    def balance(self, net: Net, dt: float) -> dict[str, float]:
        """Wh that came in and where they went; `error` is what remains unexplained, as a share."""
        h = dt / 3600
        came = float(net.gain.sum()) * h
        used = float(net.use.sum()) * h + sum(float(x.sum()) for x in self.heater.values()) * h + sum(float((t.watt * self.works[t.id]).sum()) for t in net.tasks) * h - float(self.short.sum())
        spilled, lost, kept = float(self.spilled.sum()), float(self.lost.sum()), float(self.charge[-1]) - self.began
        return {"came": came, "used": used, "spilled": spilled, "lost": lost, "kept": kept, "error": abs(came - used - spilled - lost - kept) / max(came, used, 1e-9)}


def run(net: Net, dt: float, state: State | None = None) -> Course:
    n, h = len(net.gain), dt / 3600
    gain, use, capacity = net.gain.tolist(), net.use.tolist(), net.capacity.tolist()
    state = state or State()
    have = capacity[0] if state.charge is None else min(state.charge, capacity[0])
    began = have
    charge, short, spilled, lost = [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n

    rooms = []
    for w in net.warm:
        store = max(w.mass, 0.1) * SPECIFIC / dt
        now = state.inside.get(w.id, min(max(293.0, w.low), w.high))
        rooms.append([now, store, w.leak.tolist(), w.low, w.high, w.heater.tolist(), w.warms.tolist(), w.outside.tolist(), w.plate.tolist(), w.falls.tolist(), w.emits * ph.SIGMA, w.times, [0.0] * n, [0.0] * n])

    begins: list[dict[int, int]] = [dict(t.spells) for t in net.tasks]
    jobs = [[-1, t.watt.tolist(), t.start, t.floor, [False] * n] for t in net.tasks]
    refused, broken = {t.id: 0 for t in net.tasks}, {t.id: 0 for t in net.tasks}

    for i in range(n):
        cap, g, u = capacity[i], gain[i], use[i]
        if have > cap:  # a cell has failed or aged, and its charge is gone
            lost[i] += have - cap
            have = cap
        dark = have <= 0.0 and g < u  # no electricity: no heating
        for r in rooms:
            now, store, leak = r[0], r[1], r[2][i]
            holds = store + leak  # the end of the step decides, so small masses stay steady
            now = (now * store + r[6][i] + leak * r[7][i]) / holds
            q = 0.0
            if now < r[3]:
                if not dark:
                    q = min(r[5][i], (r[3] - now) * holds)
                    now += q / holds
            elif now > r[4] and r[8][i]:
                can = r[8][i] * (r[10] * now**4 - r[9][i])
                if can > 0:
                    now -= min(can, (now - r[4]) * holds) / holds
            r[0] = now
            r[12][i] = now
            q *= r[11]
            r[13][i] = q
            u += q
        share = have / cap if cap > 0 else 0.0
        for k, j in enumerate(jobs):
            until = begins[k].get(i)
            if until is not None:
                if share >= j[2]:
                    j[0] = until
                else:
                    refused[net.tasks[k].id] += 1
            if j[0] > i:
                if share < j[3]:
                    j[0] = -1
                    broken[net.tasks[k].id] += 1
                else:
                    u += j[1][i]
                    j[4][i] = True
        over = (g - u) * h
        if over >= 0:
            put, room = over * BACK, cap - have
            if put > room:
                spilled[i] = (put - room) / BACK
                put = room
            lost[i] += put / BACK * (1 - BACK)
            have += put
        else:
            have += over
            if have < 0:
                short[i] = -have
                have = 0.0
        charge[i] = have
    return Course(np.array(charge), {w.id: np.array(r[12]) for w, r in zip(net.warm, rooms, strict=True)}, {w.id: np.array(r[13]) for w, r in zip(net.warm, rooms, strict=True)},
                  {t.id: np.array(j[4]) for t, j in zip(net.tasks, jobs, strict=True)}, refused, broken, np.array(short), np.array(spilled), np.array(lost), began)
