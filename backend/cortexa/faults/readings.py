"""What the instruments of a flight wrote, beside what was predicted (D-113). Values are rounded to the step of the instrument, and stop where the signal ends."""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.faults import afar
from cortexa.faults.catalogue import AFAR, CHANNELS

CAUSES = afar.ALL

EVERY = 2.0  # seconds between two readings
RIPPLE = 0.3  # of a step: every instrument trembles a little


def frame(f: dict[str, Any], stages: list[dict[str, Any]]) -> dict[str, Any]:
    """When each stage burned in this flight, and when the record ends."""
    climb = next((s for s in f["stretches"] if s["kind"] == "climb"), None)
    if climb is None:
        return {"end": 0.0, "burns": {}}
    t, at = np.array(climb["t"], float), np.array(climb["stage"], int)
    plan = f.get("planned") or {}
    lit = {int(i): float(x) for i, x in plan.get("lit") or []}
    ends: dict[int, float] = {}
    for i, x in plan.get("ends") or []:
        ends.setdefault(int(i), float(x))
    end = float(t[-1])
    burns = {}
    for i in range(len(stages)):
        mine = t[at == i]
        a = lit.get(i, float(mine[0]) if len(mine) else 0.0)
        if a > end:
            continue
        done = max(float(plan["t"][-1]), end) if plan.get("t") else end  # the last stage is stopped when the orbit is reached
        b = min(ends.get(i, done), done)
        burns[i] = (a, max(b, a + 1.0))
    return {"end": end, "burns": burns}


def when(wrong: dict[str, Any], fr: dict[str, Any]) -> float:
    """The moment at which a cause begins to act."""
    a, b = fr["burns"].get(int(wrong["stage"]), (0.0, fr["end"]))
    end, cause = float(fr["end"]), wrong["cause"]
    if cause in afar.CAUSES:
        return float(fr.get("act", a))
    if cause in ("burst", "electric", "software", "slosh", "case", "body", "landing") or cause == "pump" and int(wrong.get("engines") or 1) < 3:
        return end  # with it the record ends
    if cause == "sensor":
        return max(0.0, end - 12.0)
    if cause in ("igniter", "contact", "overload", "fairing", "crossed"):
        return float(a)
    share = 0.95 if cause == "mixture" else 0.35 if cause == "nozzle" else float(wrong["at"])
    return float(min(a + share * (b - a), end - 4.0))


def times(fr: dict[str, Any]) -> np.ndarray:
    end = fr["end"]
    return np.unique(np.append(np.arange(0.0, end, max(EVERY, end / 400)), end))


def names(fr: dict[str, Any], stages: list[dict[str, Any]], full: bool) -> list[tuple[str, str, int | None]]:
    """Every channel that exists in this rocket: id, kind, stage."""
    out: list[tuple[str, str, int | None]] = []
    for c, (*_, small) in CHANNELS.items():
        if not (small or full):
            continue
        if stages and stages[0].get("role") == "craft":
            does = stages[0]["does"]
            if c in afar.KINDS or c in AFAR and (not AFAR[c] or AFAR[c] in does):
                out.append((c + "0" if c.endswith(".") else c, c, 0 if c.endswith(".") else None))
            continue
        if c in AFAR:
            continue
        if not c.endswith("."):
            out.append((c, c, None))
            continue
        for i in fr["burns"]:
            solid = stages[i]["solid"]
            if c == "case." and not solid or c in ("tank.", "fuel.", "inlet.", "bay.") and solid:
                continue
            out.append((f"{c}{i}", c, i))
    return out


def sign(wrong: dict[str, Any] | None, t: np.ndarray, fr: dict[str, Any], channel: str, stage: int | None, at: float | None = None) -> np.ndarray:
    """How far a cause drives a channel from its plan."""
    out = np.zeros_like(t)
    if not wrong or wrong["cause"] not in CAUSES:
        return out
    c, i, size = CAUSES[wrong["cause"]], int(wrong["stage"]), float(wrong.get("size", 1.0))
    moment = when(wrong, fr) if at is None else at
    for name, amount, shape in c.signs:
        if name != channel or name.endswith(".") and stage != i:
            continue
        full = CHANNELS[name][2]  # what goes to nothing goes to nothing, whatever the size
        whole = amount if full and amount <= -full else amount * size
        out = out + whole * shape(t, moment, fr["end"])
    if channel == "push." and wrong["cause"] == "pump" and stage == i:  # one of several engines
        n = int(wrong.get("engines") or 1)
        out = out / n if n >= 3 else out
    return out


def value(wrong: dict[str, Any] | None, given: dict[str, Any], t: np.ndarray, fr: dict[str, Any], channel: str, stage: int | None, at: float | None = None) -> np.ndarray:
    """A channel as it is, before the instrument rounds it. Outside the burn of its stage: not a number."""
    planned = CHANNELS[channel][2]
    y = planned + sign(wrong, t, fr, channel, stage, at)
    if stage is not None:
        mine = given.get(str(stage)) or {}
        if channel == "push.":
            y = y * float(mine.get("thrust", 1.0))
        if channel == "left.":
            y = y + 100 * (float(mine.get("load", 1.0)) - 1)
        a, b = fr["burns"][stage]
        if fr.get("craft"):  # what belongs to the burn or to the parachute is measured only while it lasts
            return np.where((t >= a - 1e-6) & (t <= max(b, fr["end"] if channel == "lines." else b) + 1e-6), np.maximum(y, 0.0), np.nan) if channel in ("push.", "speed.", "lines.") else np.maximum(y, 0.0) if planned else y
        if channel != "case.":
            y = np.maximum(y, 0.0) if planned else y
        y = np.where((t >= a - 1e-6) & (t <= max(b, a) * 1.03 + 1e-6), y, np.nan)
    elif channel == "volt":
        y = np.maximum(y, 0.0)
    return y


def record(wrong: dict[str, Any] | None, given: dict[str, Any], f: dict[str, Any], stages: list[dict[str, Any]], full: bool) -> dict[str, Any]:
    """The readings of one flight."""
    fr = frame(f, stages)
    t = times(fr)
    rows = []
    for k, (id, kind, stage) in enumerate(names(fr, stages, full)):
        name, unit, planned, step, _ = CHANNELS[kind]
        y = value(wrong, given, t, fr, kind, stage) + RIPPLE * step * np.sin(t * (0.9 + 0.13 * k) + k)
        y = np.round(np.round(y / step) * step, 4)
        rows.append({"id": id, "kind": kind, "stage": stage, "name": name + (f", {stages[stage]['name']}" if stage is not None else ""), "unit": unit, "planned": planned, "step": step, "y": [None if np.isnan(v) else float(v) for v in y]})
    return {"t": np.round(t, 2).tolist(), "end": fr["end"], "burns": {str(i): list(b) for i, b in fr["burns"].items()}, "channels": rows, "full": full}


def record_afar(wrong: dict[str, Any], f: dict[str, Any], craft: dict[str, Any], full: bool) -> dict[str, Any]:
    """What the instruments of the craft wrote around the moment of its failure. Times count from `t0` seconds after lift-off."""
    m = f["marks"]["afar"]
    t0 = m["a"] - 300.0
    fr = {"end": m["end"] - t0, "burns": {0: (300.0, m["b"] - t0)}, "act": m["at"] - t0, "craft": True}
    t = times(fr)
    rows = []
    for k, (id, kind, stage) in enumerate(names(fr, [craft], full)):
        name, unit, planned, step, _ = CHANNELS[kind]
        y = value(wrong, {}, t, fr, kind, stage) + RIPPLE * step * np.sin(t * (0.9 + 0.13 * k) + k)
        y = np.round(np.round(y / step) * step, 4)
        rows.append({"id": id, "kind": kind, "stage": stage, "name": name, "unit": unit, "planned": planned, "step": step, "y": [None if np.isnan(v) else float(v) for v in y]})
    return {"t": np.round(t, 2).tolist(), "t0": round(t0, 2), "end": fr["end"], "burns": {"0": list(fr["burns"][0])}, "craft": True, "channels": rows, "full": full}


def leaves(r: dict[str, Any]) -> list[dict[str, Any]]:
    """The first moment at which each channel leaves its plan by more than its instrument trembles, the earliest first."""
    out = []
    for c in r["channels"]:
        y = np.array([np.nan if v is None else v for v in c["y"]], float)
        off = np.abs(y - c["planned"]) > 2.5 * c["step"]
        if off.any():
            k = int(np.argmax(off))
            out.append({"id": c["id"], "name": c["name"], "t": r["t"][k], "value": c["y"][k], "planned": c["planned"], "unit": c["unit"]})
    return sorted(out, key=lambda x: x["t"])
