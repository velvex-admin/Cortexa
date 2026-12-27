"""May this flight be made? Everything that would keep it on the ground, each with its rule and its number (D-115)."""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.flight import gates
from cortexa.flight.ascent import SPIN
from cortexa.safety import areas, blast, fall, people, sea, windows

ROUGH = 3.0  # how far the expected casualties can be wrong: the area that pieces hit is known to a half, the failure rate of a rocket to a factor of two
CREW = "NASA-STD-8719.29: an abort from the pad until the orbit is reached"
ESCAPES = ("capsule", "cone")


def often(x: float) -> str:
    """An expected number in words that need no powers of ten."""
    if x <= 0:
        return "none at all"
    if x >= 0.95:
        return f"{x:,.1f} in every such flight"
    n = 1 / x
    if n > 1e9:
        return "fewer than one in a thousand million such flights"
    step = 10 ** max(len(str(int(n))) - 2, 0)
    return f"one in {round(n / step) * step:,.0f} such flights"


def crew(plan: dict[str, Any]) -> dict[str, Any] | None:
    n = int((plan.get("people") or {}).get("crew") or 0)
    if not n:
        return None
    way = any(p.get("shell") in ESCAPES for p in plan.get("craft") or [])
    return {"id": "crew", "state": "kept" if way else "refused", "text": "The crew rides in a capsule that can leave the rocket." if way else f"{n} {'person' if n == 1 else 'people'} aboard and no way out: nothing on this rocket can leave it during the climb.", "rule": CREW}


def look(f: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any] | None:
    """`f`: a calculated flight with its falling points. None: it does not begin on the ground of the Earth."""
    pad, down = plan.get("pad") or {}, f.get("fall")
    if pad.get("world") != "earth" or not down:
        return None
    s = plan.get("safety") or {}
    stages = s.get("stages") or []
    place = s.get("place")
    rows: list[dict[str, Any]] = []
    odds = people.chance(stages, tuple(s["record"]) if s.get("record") else None, int(s.get("flown") or 0))
    drops = [d for d in down.get("drops") or [] if not d.get("home")]
    e = people.expected(down["track"], stages, odds, drops, (float(pad["latitude"]), float(pad["longitude"])))
    limit = people.rule(place or s.get("site"))
    words = f"Casualties to be expected: {often(e['casualties'])}. That is the sum over the climb of how likely it fails, where its pieces would fall, and who lives there."
    if limit is None:
        rows.append({"id": "people", "state": "open", "text": words + " For this launch site no limit is published, so none is applied.", "rule": ""})
    else:
        state = "refused" if e["casualties"] > ROUGH * limit[0] else "open" if e["casualties"] > limit[0] else "kept"
        more = " That is more, but by less than this sum can be wrong. An agency would look at it closely; Cortexa does not refuse it." if state == "open" else ""
        rows.append({"id": "people", "state": state, "text": words + f" Allowed is one in {1 / limit[0]:,.0f}.{more}", "rule": limit[1]})
    climb = next((x for x in f["stretches"] if x["kind"] == "climb"), None)
    azimuth = gates.heading(climb) if climb else None
    if place and azimuth is not None:
        d = gates.direction(place, azimuth, float((f.get("climb") or {}).get("inclination_deg") or 0.0))
        rows.append({"id": "direction", "state": {"met": "kept", "open": "refused"}.get(d["state"], "open"), "text": f"{d['seen']} {d['text']}" if d["state"] != "open" else f"{d['seen']} That lies outside what is allowed: {d['text'].partition(': ')[2]}", "rule": d.get("source", "")})
    if c := crew(plan):
        rows.append(c)
        if c["state"] == "kept":
            rows.append(sea.judge(down["track"]))
    if x := windows.judge(down.get("litter")):
        rows.append(x)
    n = down.get("near") or {}
    bad = [r for r in n.get("rows") or [] if r["closest_m"] < r["need_m"]]
    if n.get("rows"):
        if not bad:
            rows.append({"id": "near", "state": "kept", "text": "It keeps its distance: " + ", ".join(f"{r['name']} {r['closest_m'] / 1000:,.0f} km" for r in n["rows"][:4]) + ".", "rule": n["rule"]})
        else:
            who = ", ".join(f"{r['name']} at {r['closest_m'] / 1000:,.0f} km" for r in bad)
            rows.append({"id": "near", "state": "moved" if n["delay"] is not None else "refused", "text": f"The planned second of lift-off is closed: it would pass {who}. " + (f"The next open one comes {n['delay']:,.0f} s later, and it is taken." if n["delay"] is not None else "No open second comes in the next hour and a half."), "rule": n["rule"]})
    tanks = [(float(x["propellant_kg"]) * int(x.get("count") or 1), blast.kind(x.get("propellants"), x["solid"])) for x in stages]
    return {"rows": rows, "refused": [r["text"] for r in rows if r["state"] == "refused"], "people": e, "odds": [round(o, 4) for o in odds], "areas": areas.closed(down["track"], stages, odds, drops), "blast": blast.pad(tanks, s.get("around")), "sources": {"people": people.WHERE, "rates": people.RATES}}


def debris(f: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any] | None:
    """What comes down after a rocket was lost: where each class of pieces falls, after how long, and who lives there."""
    climb = next((x for x in f["stretches"] if x["kind"] == "climb"), None)
    stages = (plan.get("safety") or {}).get("stages") or []
    if climb is None or len(climb["t"]) < 2:
        return None
    spin = np.array([0, 0, SPIN["earth"]])
    t = float(climb["t"][-1])
    r, v = np.asarray(climb["path"][-1], float), np.asarray(climb["v"][-1], float)
    dry = sum(float(s["dry_kg"]) * int(s.get("count") or 1) for s in stages[int(climb["stage"][-1]):]) or 1000.0
    w = ((f.get("marks") or {}).get("wind") or {}).get("profile")
    blow = (lambda z: (float(np.interp(z, w["height"], w["east"])), float(np.interp(z, w["height"], w["north"])))) if w else None
    out = fall.rain(r, v + np.cross(spin, r), 0.0, dry, blow)
    for x in out["rows"]:
        x["people_km2"] = round(float(people.dense(x["lat"], x["lon"])[0]), 1)
        x["from_pad_km"] = round(float(np.linalg.norm(_ground(x["lat"], x["lon"]) - _ground(plan["pad"]["latitude"], plan["pad"]["longitude"]))) * 6371, 0)
    onto = max(out["rows"], key=lambda x: x["people_km2"])
    height = float(climb["height"][-1])
    left = sum(float(s["propellant_kg"]) * int(s.get("count") or 1) for s in stages[int(climb["stage"][-1]):])
    burnt = max(float(climb["mass"][0]) - float(climb["mass"][-1]), 0.0)
    out |= {"t": round(t, 1), "height_m": round(height), "worst_people_km2": onto["people_km2"], "casualties": round(float(np.mean([x["people_km2"] for x in out["rows"]])) * out["area_m2"] / 1e6, 5)}
    if height < 1500 and out["rows"][-1]["from_pad_km"] < 3:  # it falls back on its pad
        kinds = [(max(float(s["propellant_kg"]) * int(s.get("count") or 1) - (burnt if i == int(climb["stage"][-1]) else 0.0), 0.0), blast.kind(s.get("propellants"), s["solid"])) for i, s in enumerate(stages)]
        out["pad"] = blast.pad(kinds, (plan.get("safety") or {}).get("around")) | {"left_kg": round(max(left - burnt, 0.0))}
    return out


def _ground(lat: float, lon: float) -> np.ndarray:
    a, b = np.radians(lat), np.radians(lon)
    return np.array([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)])
