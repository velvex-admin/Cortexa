"""A machine from basic blocks: is it whole, is it possible, and what does it do through time? (D-126)"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from math import erf, exp, isfinite, pi, radians, sin, sqrt
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp

from cortexa.core.errors import CortexaError
from cortexa.core.fixed import scatter
from cortexa.laboratory import matter, weight
from cortexa.laboratory.blocks import AROUND, NAMES, OUTSIDE, PLACES, PROCESSES, STORES, Value, View

POINTS, LONGEST = 240, 15.0  # moments that are drawn; seconds that a calculation may take
SOFT = 1.0  # K, over which a substance melts
CLOSED = 1e-3  # share by which the books may be off through the steps of the solver
GOALS = {"at_least": "at least", "at_most": "at most"}
MEASURES = {"body": ("warmth", "K"), "bus": ("charge", "Wh"), "tank": ("content", "kg"), "mover": ("speed", "m/s")}
WIDE, WIDER = 0.05, 0.25  # half widths of what is not known: of a value that has been shown, and of a forecast. Assumptions


# -- a plan within what it can be --------------------------------------------------------------------------------------------------------
def _values(known: tuple[Value, ...], given: dict[str, Any], of: str) -> dict[str, float]:
    out = {}
    for v in known:
        x = given.get(v.id, v.start)
        try:
            x = float(x)
        except (TypeError, ValueError):
            raise CortexaError(f"{of}: {v.name.lower()} needs a number.") from None
        if not isfinite(x) or not v.low <= x <= v.high:
            raise CortexaError(f"{of}: {v.name.lower()} must lie between {v.low:g} and {v.high:g} {v.unit}.")
        out[v.id] = x
    return out


def _id(x: Any, seen: set[str], letter: str) -> str:
    id = str(x or "")
    if not id or id in seen or not id.isalnum() or len(id) > 12:
        id = next(f"{letter}{k}" for k in range(1, 200) if f"{letter}{k}" not in seen)
    seen.add(id)
    return id


def clean(m: dict[str, Any]) -> dict[str, Any]:
    """Only what is known, each value within its bounds. Whether the machine is whole or possible is asked afterwards."""
    seen: set[str] = set()
    stores, processes = [], []
    for s in (m.get("stores") or [])[:24]:
        kind = STORES.get(str(s.get("kind")))
        if kind is None:
            raise CortexaError("There is no such store.")
        name = " ".join(str(s.get("name") or kind.name).split())[:40]
        row = {"id": _id(s.get("id"), seen, "s"), "kind": kind.id, "name": name, "values": _values(kind.values, s.get("values") or {}, name)}
        if s.get("found") and kind.id in ("body", "tank"):
            row["found"] = True  # lies there already: soil, air, ice. It is not brought
        if s.get("dark") and kind.id in ("body", "bus"):
            row["dark"] = True  # stands where the Sun never shines
        if kind.id == "tank":
            row["substance"] = s.get("substance") if s.get("substance") in matter.SUBSTANCES else "H2O"
            row["values"]["room"] = max(row["values"]["room"], row["values"]["kg"])
        stores.append(row)
    kinds = {s["id"]: s["kind"] for s in stores}
    for row, s in zip(stores, m.get("stores") or [], strict=False):
        if row["kind"] == "mover":
            row["carries"] = [t for t in s.get("carries") or [] if kinds.get(t) == "tank"]
    for p in (m.get("processes") or [])[:40]:
        kind = PROCESSES.get(str(p.get("kind")))
        if kind is None:
            raise CortexaError("There is no such process.")
        name = " ".join(str(p.get("name") or kind.name).split())[:60]
        ports = {}
        for port in kind.ports:
            x = (p.get("ports") or {}).get(port.id)
            if x in kinds and kinds[x] in port.kinds or x in OUTSIDE and x in port.kinds:
                ports[port.id] = x
        processes.append({"id": _id(p.get("id"), seen, "p"), "kind": kind.id, "name": name, "ports": ports, "new": bool(p.get("new")), "values": _values(kind.values, p.get("values") or {}, name),
                          "texts": {t: " ".join(str((p.get("texts") or {}).get(t) or start).split())[:200] for t, _, start in kind.texts}})
    goals = []
    for g in (m.get("goals") or [])[:12]:
        if g.get("store") in kinds:
            try:
                goals.append({"store": g["store"], "is": g.get("is") if g.get("is") in GOALS else "at_least", "value": float(g.get("value") or 0), "always": bool(g.get("always"))})
            except (TypeError, ValueError):
                raise CortexaError("A goal needs a number.") from None
    place = m.get("place") if m.get("place") in PLACES else "space"
    around = _values(AROUND, {**{k: v for k, v in PLACES[place].items() if k != "name"}, **(m.get("around") or {})}, "Surroundings") | {"on": PLACES[place]["on"]}
    try:
        hours = min(max(float(m.get("hours") or 24.0), 1e-3), 876600.0)
    except (TypeError, ValueError):
        raise CortexaError("The length of the trial needs a number of hours.") from None
    try:
        most = min(max(float(m.get("most_kg") or 0.0), 0.0), 1e9)
    except (TypeError, ValueError):
        raise CortexaError("The greatest weight needs a number.") from None
    return {"place": place, "around": around, "hours": hours, "stores": stores, "processes": processes, "goals": goals, **({"most_kg": most} if most else {})}


def lacks(m: dict[str, Any]) -> list[dict[str, str]]:
    """What keeps it from being calculated: something is missing."""
    out, names = [], {s["id"]: s["name"] for s in m["stores"]}
    if not m["stores"]:
        out.append({"at": "", "text": "Add a first store: a body, a battery, a tank or a moving mass."})
    if m["stores"] and not m["processes"]:
        out.append({"at": "", "text": "Nothing happens yet. Add a process that carries something."})
    for p in m["processes"]:
        kind = PROCESSES[p["kind"]]
        for port in kind.ports:
            if not port.optional and port.id not in p["ports"]:
                out.append({"at": p["id"], "text": f"{p['name']}: say “{port.name.lower()}”."})
        if len({x for x in p["ports"].values()}) < len(p["ports"]) and p["kind"] in ("conduct", "engine", "thermo", "pump", "beam"):
            out.append({"at": p["id"], "text": f"{p['name']} needs two different sides."})
        if p["kind"] == "turn":
            try:
                t = matter.turning(p["texts"]["equation"])
            except CortexaError as e:
                out.append({"at": p["id"], "text": f"{p['name']}: {e.message}"})
                continue
            held = {s["substance"] for s in m["stores"] if s["kind"] == "tank"}
            for id in t.takes:
                if id not in held:
                    out.append({"at": p["id"], "text": f"{p['name']} takes {matter.SUBSTANCES[id].name.lower()}, and no tank holds it."})
            if t.joule > 0 and "energy" not in p["ports"]:
                out.append({"at": p["id"], "text": f"{p['name']} needs {t.joule / 3.6e6:.2f} kWh for each kilogram; say where they come from."})
        if p["kind"] in ("nozzle",) and "tank" in p["ports"]:
            gas = next(s["substance"] for s in m["stores"] if s["id"] == p["ports"]["tank"])
            if not matter.SUBSTANCES[gas].warms[0]:
                out.append({"at": p["id"], "text": f"{p['name']}: {matter.SUBSTANCES[gas].name.lower()} is not used as a gas here. Choose {', '.join(s.name.lower() for s in matter.SUBSTANCES.values() if s.warms[0])}."})
        if p["kind"] in ("convect", "rotor") and m["around"]["air_pa"] <= 0:
            out.append({"at": p["id"], "text": f"{p['name']}: there is no air at this place."})
        if p["kind"] == "press" and p["ports"].get("from") == "air" and m["around"]["air_pa"] <= 0:
            out.append({"at": p["id"], "text": f"{p['name']}: there is no air at this place."})
    for g in m["goals"]:
        if g["store"] not in names:
            out.append({"at": "", "text": "A goal has lost its store."})
    return out


def judged(m: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """What nature forbids, and what nobody has shown yet."""
    never, ahead = [], [{"at": p["id"], "value": "", "text": f"{p['name']}: you have marked it as a principle that nobody has shown."} for p in m["processes"] if p["new"]]
    rows = [(s, STORES[s["kind"]].values) for s in m["stores"]] + [(p, PROCESSES[p["kind"]].values) for p in m["processes"]]
    for x, known in rows:
        for v in known:
            y = x["values"][v.id]
            if v.most is not None and (y < v.most if v.lower else y > v.most):
                never.append({"at": x["id"], "text": f"{x['name']}: {v.name.lower()} {y:g} {v.unit} is impossible. Nature allows {'no less' if v.lower else 'no more'} than {v.most:g}: {v.why}."})
            elif v.shown is not None and (y < v.shown if v.lower else y > v.shown):
                ahead.append({"at": x["id"], "value": v.id, "text": f"{x['name']}: {v.name.lower()} {y:g} {v.unit}. Shown so far: {v.shown:g}. {v.why}."})
    return never, ahead


# -- through time ---------------------------------------------------------------------------------------------------------------------------
@dataclass(slots=True)
class Course:
    t: np.ndarray
    level: dict[str, np.ndarray]  # K, J, kg or m/s
    x: dict[str, np.ndarray]
    watt: dict[tuple[str, str, str], np.ndarray]  # process, from, to
    kilo: dict[tuple[str, str, str], np.ndarray]  # kg/s
    force: dict[str, dict[str, np.ndarray]]
    error: float
    why: str = ""
    marks: list[dict[str, Any]] = field(default_factory=list)


def _prepared(m: dict[str, Any]) -> list[tuple[Any, dict[str, str], dict[str, Any], str]]:
    out = []
    for p in m["processes"]:
        v: dict[str, Any] = dict(p["values"])
        if p["kind"] == "turn":
            v["turning"] = matter.turning(p["texts"]["equation"])
            v["tanks"] = {}
            for id in {*v["turning"].takes, *v["turning"].gives}:
                tank = next((s["id"] for s in m["stores"] if s["kind"] == "tank" and s["substance"] == id), None)
                if tank:
                    v["tanks"][id] = tank
        out.append((PROCESSES[p["kind"]].works, p["ports"], v, p["id"]))
    return out


def warmth(v: dict[str, float], kelvin: float) -> float:
    """J held by a body, melting counted."""
    return v["kg"] * (v["cp"] * kelvin + (v["latent"] * 500 * (1 + erf((kelvin - v["melts"]) / SOFT)) if v["melts"] else 0.0))


def takes(v: dict[str, float], kelvin: float) -> float:
    """J that warm a body by one degree at this temperature."""
    return v["kg"] * (v["cp"] + (v["latent"] * 1000 / (SOFT * sqrt(pi)) * exp(-min(((kelvin - v["melts"]) / SOFT) ** 2, 700.0)) if v["melts"] else 0.0))


def run(m: dict[str, Any], patience: int = 0, points: int = POINTS) -> Course:
    """`patience`: after so many looks at the machine the calculation is given up. A count and not a time, so that every computer gives the same answer."""
    env, works = m["around"], _prepared(m)
    s = View(env, m)
    ids = [x["id"] for x in m["stores"]]
    movers = [x["id"] for x in m["stores"] if x["kind"] == "mover"]
    n, k = len(ids), len(movers)
    at, out_at = {id: i for i, id in enumerate(ids)}, {id: n + k + i for i, id in enumerate(OUTSIDE)}
    heat = {x["id"]: x["values"] for x in m["stores"] if x["kind"] == "body"}
    soft = [v["melts"] for v in heat.values() if v["melts"] and v["latent"]]
    full = {x["id"]: x["values"]["wh"] * 3600 for x in m["stores"] if x["kind"] == "bus"}
    y0 = np.zeros(n + k + len(OUTSIDE))
    for x in m["stores"]:
        v = x["values"]
        y0[at[x["id"]]] = v["t0"] if x["kind"] == "body" else full[x["id"]] * v["start"] / 100 if x["kind"] == "bus" else v["kg"] if x["kind"] == "tank" else v["v0"]
    slope = {x["id"]: sin(radians(x["values"]["rises"])) * env["gravity"] for x in m["stores"] if x["kind"] == "mover"}
    end, looks = time.monotonic() + LONGEST, [0]

    def see(t: float, y: np.ndarray) -> None:
        s.t = t
        for id, i in at.items():
            s.level[id] = max(float(y[i]), 1.0) if id in heat else float(y[i])
        for i, id in enumerate(movers):
            s.x[id] = float(y[n + i])

    def rate(t: float, y: np.ndarray) -> np.ndarray:
        looks[0] += 1
        if time.monotonic() > end or patience and looks[0] > patience:
            raise TimeoutError
        see(t, y)
        s.clear()
        for f, ports, v, _ in works:
            f(s, ports, v)
        dy = np.zeros(len(y))
        for (a, b), w in s.joule.items():
            for id, sign in ((a, -1.0), (b, 1.0)):
                if id in out_at:
                    dy[out_at[id]] += sign * w
                elif id not in movers:
                    dy[at[id]] += sign * w
        for (a, b), q in s.kilo.items():
            for id, sign in ((a, -1.0), (b, 1.0)):
                if id in at:
                    dy[at[id]] += sign * q
        for id in movers:
            i, mass, v = at[id], s.mass(id), s.level[id]
            leaves = -sum(min(dy[at[c]], 0.0) for c in s.spec[id].get("carries", []))
            dy[i] = s.force.get(id, 0.0) / mass - slope[id]
            dy[n + movers.index(id)] = v
            dy[out_at["ground"]] += mass * slope[id] * v
            dy[out_at["matter"]] += 0.5 * leaves * v * v  # what streams out takes its share of the motion with it
        for id, body in heat.items():
            dy[at[id]] /= takes(body, s.level[id])
        for id, most in full.items():
            i = at[id]
            if y[i] >= most * 0.9999 and dy[i] > 0:
                over = dy[i] * min((y[i] / most - 0.9999) / 1e-4, 1.0)
                dy[i] -= over
                dy[out_at["unused"]] += over
            elif y[i] <= 0 and dy[i] < 0:
                dy[i] = 0.0
        return dy

    span = m["hours"] * 3600
    # the light changes at once at every rise and set of the Sun: the solver begins anew there, so that it cannot step over it
    day, cuts = env["day_h"] * 3600, [0.0]
    if day > 0 and 0 < env["lit"] < 100:
        for i in range(int(min(span / day, 400)) + 1):
            cuts += [i * day + env["lit"] / 100 * day, (i + 1) * day]
    cuts = [c for c in sorted(set(cuts)) if c < span] + [span]
    grid = np.linspace(0, span, points + 1)
    size = np.r_[[1e-3 if id in heat else max(full.get(id, 0) * 1e-6, 1e-3) if id in full else max(y0[at[id]] * 1e-7, s.spec[id]["values"]["room"] * 1e-7, 1e-9) if s.kind[id] == "tank" else 1e-5 for id in ids], np.full(k, 1e-3), np.full(len(OUTSIDE), max([1.0, *(b["kg"] * b["cp"] * 1e-3 for b in heat.values()), *(f * 1e-6 for f in full.values())]))]
    ts, ys, y, why = [np.array([0.0])], [y0[:, None]], y0, ""
    try:
        for a, b in zip(cuts, cuts[1:], strict=False):
            want = grid[(grid > a) & (grid <= b)]
            r = solve_ivp(rate, (a, b), y, method="LSODA", t_eval=np.unique(np.r_[want, b]), rtol=1e-6, atol=size, max_step=max((b - a) / (200 if soft else 20), 1e-6))
            if not r.success or not np.isfinite(r.y).all():
                why = "The calculation did not settle. Something changes too fast: look for a very small store with a very large flow."
                break
            inside = np.isin(r.t, want)
            ts.append(r.t[inside])
            ys.append(r.y[:, inside])
            y = r.y[:, -1]
    except TimeoutError:
        why = f"The calculation took longer than {LONGEST:.0f} seconds and was stopped. Shorten the trial, or make the smallest stores larger."
    except (OverflowError, ZeroDivisionError, ValueError, FloatingPointError):
        why = "The numbers ran away. Something in this machine grows without bound."
    t, z = np.concatenate(ts), np.concatenate(ys, axis=1)

    watt: dict[tuple[str, str, str], np.ndarray] = {}
    kilo: dict[tuple[str, str, str], np.ndarray] = {}
    force: dict[str, dict[str, np.ndarray]] = {id: {} for id in movers}
    for i in range(len(t)):
        see(float(t[i]), z[:, i])
        for f, ports, v, id in works:
            s.clear()
            f(s, ports, v)
            for (a, b), w in s.joule.items():
                watt.setdefault((id, a, b), np.zeros(len(t)))[i] = w
            for (a, b), q in s.kilo.items():
                kilo.setdefault((id, a, b), np.zeros(len(t)))[i] = q
            for mover, x in s.force.items():
                force[mover].setdefault(id, np.zeros(len(t)))[i] = x

    # the books: what is in the machine and what has passed its edge must add up to what was there at the beginning
    def held(j: int) -> float:
        see(float(t[j]), z[:, j])
        return sum(warmth(heat[id], float(z[at[id], j])) for id in heat) + sum(float(z[at[id], j]) for id in full) + sum(0.5 * s.mass(id) * float(z[at[id], j]) ** 2 for id in movers) + float(z[n + k:, j].sum())
    moved = sum(float(np.trapezoid(np.abs(w), t)) for w in watt.values())
    error = abs(held(-1) - held(0)) / max(moved, 1e-9) if len(t) > 1 else 0.0
    return Course(t, {id: z[at[id]] for id in ids}, {id: z[n + i] for i, id in enumerate(movers)}, watt, kilo, force, error, why)


# -- what it means --------------------------------------------------------------------------------------------------------------------------
def shown(kind: str, y: float) -> float:
    return y / 3600 if kind == "bus" else y


def goals(m: dict[str, Any], c: Course) -> list[dict[str, Any]]:
    names, kinds = {s["id"]: s["name"] for s in m["stores"]}, {s["id"]: s["kind"] for s in m["stores"]}
    out = []
    for g in m["goals"]:
        kind, y = kinds[g["store"]], c.level[g["store"]]
        what, unit = MEASURES[kind]
        few = shown(kind, float(y.min() if g["is"] == "at_least" else y.max()) if g["always"] else float(y[-1]))
        met = few >= g["value"] * (1 - 1e-4) if g["is"] == "at_least" else few <= g["value"] * (1 + 1e-4)
        room = (few / g["value"] - 1 if g["is"] == "at_least" else 1 - few / g["value"]) if g["value"] else None
        out.append({**g, "name": names[g["store"]], "text": f"{names[g['store']]}: {what} {GOALS[g['is']]} {g['value']:g} {unit} {'all the time' if g['always'] else 'at the end'}", "found": few, "unit": unit, "met": bool(met), "margin": room})
    return out


def answer(m: dict[str, Any], patience: int = 0, points: int = POINTS) -> dict[str, Any]:
    """Everything that is to be said about a machine."""
    missing = lacks(m)
    never, ahead = judged(m)
    out: dict[str, Any] = {"lacks": missing, "never": never, "ahead": ahead, "goals": [], "stores": [], "flows": [], "notes": [], "class": "Forecast" if ahead else "Calculated"}
    if missing or never:
        return out | {"outcome": "invalid_input" if missing else "exceeds_limit", "summary": missing[0]["text"] if missing else never[0]["text"]}
    c = run(m, patience, points)
    names = {s["id"]: s["name"] for s in m["stores"]} | NAMES
    hours = c.t / 3600
    for s in m["stores"]:
        y = np.array([shown(s["kind"], float(x)) for x in c.level[s["id"]]])
        row = {"id": s["id"], "name": s["name"], "kind": s["kind"], "unit": MEASURES[s["kind"]][1], "what": MEASURES[s["kind"]][0], "y": [float(f"{x:.5g}") for x in y], "first": float(y[0]), "last": float(y[-1]), "least": float(y.min()), "most": float(y.max())}
        if s["kind"] == "mover":
            row["way"] = float(c.x[s["id"]][-1])
            row["push"] = {p: float(np.abs(f).max()) for p, f in c.force[s["id"]].items()}
        out["stores"].append(row)
        if s["kind"] == "body" and y.max() > s["values"]["bears"]:
            i = int(np.argmax(y > s["values"]["bears"]))
            out["notes"].append({"at": s["id"], "bad": True, "text": f"{s['name']} grows hotter than it can bear, {s['values']['bears']:g} K, after {hours[i]:.3g} hours."})
        if s["kind"] in ("bus", "tank") and y.min() <= 1e-3 * max(s["values"].get("wh", s["values"].get("room", 1.0)), 1e-9) and y[0] > 0:
            i = int(np.argmax(y <= 1e-3 * s["values"].get("wh", s["values"].get("room", 1.0))))
            out["notes"].append({"at": s["id"], "bad": False, "text": f"{s['name']} is empty after {hours[i]:.3g} hours."})
    span = max(float(c.t[-1]), 1e-9)
    of = {p["id"]: p["name"] for p in m["processes"]}
    for (p, a, b), w in c.watt.items():
        j = float(np.trapezoid(w, c.t)) if len(c.t) > 1 else 0.0
        if abs(j) > 0:
            a, b, j = (a, b, j) if j > 0 else (b, a, -j)
            out["flows"].append({"by": p, "name": of[p], "from": a, "to": b, "from_name": names.get(a, a), "to_name": names.get(b, b), "watt": j / span, "kwh": j / 3.6e6, "most": float(np.abs(w).max())})
    for (p, a, b), q in c.kilo.items():
        kg = float(np.trapezoid(q, c.t)) if len(c.t) > 1 else 0.0
        if kg > 0:
            out["flows"].append({"by": p, "name": of[p], "from": a, "to": b, "from_name": names.get(a, "Outside" if a == "out" else "The reaction"), "to_name": names.get(b, "Outside" if b == "out" else "The reaction"), "kg": kg})
    out["flows"].sort(key=lambda f: -(f.get("kwh") or 0))
    out |= {"hours": [float(f"{h:.5g}") for h in hours], "goals": goals(m, c), "error": c.error, "weight": weight.weigh(m, out["flows"])}
    heavy = m.get("most_kg") and out["weight"]["brought"] > m["most_kg"]
    bad = [g for g in out["goals"] if not g["met"]]
    hot = [x for x in out["notes"] if x["bad"]]
    if c.why:
        return out | {"outcome": "not_converged", "summary": c.why}
    if c.error > CLOSED:
        return out | {"outcome": "numerical_instability", "summary": f"The books do not close: {c.error * 100:.2g} % of the energy is unexplained. The result is not used."}
    if bad or hot:
        return out | {"outcome": "exceeds_limit", "summary": hot[0]["text"] if hot else f"Not reached: {bad[0]['text']}. Found: {bad[0]['found']:.4g} {bad[0]['unit']}."}
    if heavy:
        return out | {"outcome": "exceeds_limit", "summary": f"It does what it is for, but it would weigh about {out['weight']['brought']:.3g} kg; you allow {m['most_kg']:g}."}
    if not out["goals"]:
        return out | {"outcome": "within_limits", "summary": "It runs, and the books close. Say what it is for: without a goal nobody can tell whether it is any good."}
    thin = min((g for g in out["goals"] if g["margin"] is not None), key=lambda g: g["margin"], default=None)
    return out | {"outcome": "within_limits", "summary": f"Does what it is for: all {len(out['goals'])} goals are reached." if len(out["goals"]) > 1 else f"Does what it is for: {out['goals'][0]['text']}." + (f" Found: {thin['found']:.4g} {thin['unit']}." if thin else "")}


# -- as it is built, not as it is thought ----------------------------------------------------------------------------------------------------
SURE = {"melts", "kg", "room", "wh", "start", "t0", "t", "v0", "rises", "m2", "track", "runs", "until", "holds", "half", "km", "wave", "people", "day", "sends", "gets", "above", "latent", "watt", "bears"}  # chosen, not found out


def open_values(m: dict[str, Any], tests: int = 0) -> list[dict[str, Any]]:
    """The values that nobody can know before it is built, and by how much they may be off. Each test of the same machine narrows what is new about it."""
    out, (_, ahead) = [], judged(m)
    new = {a["at"] for a in ahead}  # whoever leaves what was shown in one value knows less about all the others of that block
    for x, known in [(s, STORES[s["kind"]].values) for s in m["stores"]] + [(p, PROCESSES[p["kind"]].values) for p in m["processes"]]:
        for v in known:
            if v.id in SURE or not x["values"][v.id]:
                continue
            ahead_ = x["id"] in new
            half = max(WIDER / (1 + tests) ** 0.5, WIDE) if ahead_ else WIDE
            out.append({"at": x["id"], "of": x["name"], "value": v.id, "name": v.name, "unit": v.unit, "thought": x["values"][v.id], "half": half, "forecast": ahead_, "most": v.most, "lower": v.lower})
    return out


def changed(m: dict[str, Any], changes: list[tuple[str, str, float]]) -> dict[str, Any]:
    by = {(a, b): x for a, b, x in changes}
    def new(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{**r, "values": {k: by.get((r["id"], k), x) for k, x in r["values"].items()}} for r in rows]
    return {**m, "stores": new(m["stores"]), "processes": new(m["processes"])}


def _true(r: dict[str, Any], key: str, id: str) -> float:
    x = r["thought"] * (1 + r["half"] * scatter(key, "machine", id, r["at"], r["value"]) / 1.645)
    return x if r["most"] is None else max(x, r["most"]) if r["lower"] else min(x, r["most"])


def varied(m: dict[str, Any], key: str, id: str, tests: int = 0) -> dict[str, Any]:
    """The machine with every open value a little beside the drawing."""
    return changed(m, [(r["at"], r["value"], _true(r, key, id)) for r in open_values(m, tests)])


def built(m: dict[str, Any], key: str, id: str, tests: int = 0) -> dict[str, Any]:
    """The machine as it comes out of the workshop: every open value lies a little beside what was thought, by a fixed rule (D-108). What surprised, and why."""
    thought, rows = answer(m), open_values(m, tests)
    if thought["outcome"] not in ("within_limits", "exceeds_limit") or thought["never"]:
        raise CortexaError(thought["summary"])
    for r in rows:
        r["true"] = _true(r, key, id)
    real = answer(changed(m, [(r["at"], r["value"], r["true"]) for r in rows]))
    surprises = []
    for a, b in zip(thought["goals"], real["goals"], strict=False):
        scale = max(abs(a["value"]), abs(a["found"]), 1e-9)
        if a["met"] != b["met"] or abs(a["found"] - b["found"]) > 0.05 * scale:
            gap, why = b["found"] - a["found"], []
            for r in rows:
                one = answer(changed(m, [(r["at"], r["value"], r["true"])]))["goals"]
                d = next(x["found"] for x in one if x["store"] == a["store"] and x["is"] == a["is"] and x["value"] == a["value"]) - a["found"] if one else 0.0
                if d * gap > 0 and abs(d) > 0.15 * abs(gap):
                    why.append((abs(d), r))
            surprises.append({"goal": a["text"], "unit": a["unit"], "thought": a["found"], "found": b["found"], "was": a["met"], "is": b["met"], "better": (gap > 0) == (a["is"] == "at_least"),
                              "why": [{k: r[k] for k in ("of", "name", "unit", "thought", "true", "forecast")} for _, r in sorted(why, key=lambda w: -w[0])[:3]]})
    return {"thought": thought, "real": real, "surprises": surprises}
