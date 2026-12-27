"""What must hold at the pad before a launch from the Earth: the direction and the weather (D-87).

The directions are those that agencies and range operators have published. Many have published none; then the gate says so and does not
judge. The weather is the average December of 2001 to 2025, because the date stands still: it is no forecast. Each point is met, open
(the launch would be refused), action (a remark), or note (nothing to judge by).
"""

from __future__ import annotations

import math
from typing import Any

from cortexa.flight import wind
from cortexa.industry.register import corridor, register

UNFINISHED = {"development", "planned"}
WIDE = 1.0  # degrees: directions are published as whole numbers
DOWNRANGE = 150e3  # metres from the pad at which the direction is read


def heading(climb: dict[str, Any]) -> float | None:
    """The direction over the ground in which the rocket leaves, clockwise from north."""
    if climb.get("world") != "earth":
        return None
    x0, y0, z0 = climb["path"][0]
    r0 = math.sqrt(x0 * x0 + y0 * y0 + z0 * z0)
    flat = math.hypot(x0, y0)
    east = (-y0 / flat, x0 / flat, 0.0)
    up = (x0 / r0, y0 / r0, z0 / r0)
    north = (up[1] * east[2] - up[2] * east[1], up[2] * east[0] - up[0] * east[2], up[0] * east[1] - up[1] * east[0])
    for p in climb["path"][1:]:
        d = [a - b for a, b in zip(p, (x0, y0, z0), strict=True)]
        e, n = sum(a * b for a, b in zip(d, east, strict=True)), sum(a * b for a, b in zip(d, north, strict=True))
        if math.hypot(e, n) >= DOWNRANGE:
            return math.degrees(math.atan2(e, n)) % 360
    return None


def within(x: float, span: list[float]) -> bool:
    a, b = span[0] - WIDE, span[1] + WIDE
    return a <= x <= b if span[0] <= span[1] else x >= a or x <= b


def allows(c: dict[str, Any], azimuth: float, inclination: float) -> bool:
    a, i = c.get("azimuth_deg"), c.get("inclination_deg")
    if c["kind"] == "fixed":
        return any(abs(inclination - x) <= 1.5 for x in i) if i else any(abs(azimuth - x) <= 1.5 for x in a or [])
    return within(azimuth, a) if a else within(inclination, i or [0, 0])


def direction(place: str, azimuth: float, inclination: float) -> dict[str, Any]:
    e = register().get(place)
    said = e.get("corridors", [])
    way = f"It leaves toward {azimuth:.0f}° (north is 0°, east 90°), into an orbit inclined {inclination:.1f}°."
    rules = [c for c in said if c["kind"] != "flown"]
    if not rules:
        flown = " ".join(corridor(c) for c in said)
        return {"state": "note", "text": f"No limit for the direction of launches from {e['name']} is published, so this is not judged.", "seen": f"{way} {flown}".strip()}
    good = next((c for c in rules if allows(c, azimuth, inclination)), None)
    # what an operator offers is no limit: nothing outside it is forbidden
    state = "met" if good else "open" if any(c["kind"] in ("limit", "fixed") for c in rules) else "note"
    return {"state": state, "text": f"The direction lies within what is published for {e['name']}: " + " ".join(corridor(c) for c in ([good] if good else rules)), "seen": way,
            "source": register().sources[(good or rules[0])["source"]]["title"]}


def weather(place: str, rocket: str | None, crew: int) -> list[dict[str, Any]]:
    e = register().get(place)
    d = e.get("december")
    rules = {r["id"]: r["values"] for r in register().rules if r["id"].startswith("weather-")}
    if not d:
        return []
    seen = f"Average December of 2001 to 2025, no forecast: {d['mean_c']['value']:.0f} °C, wind {d['wind_mean_ms']['value']:.0f} m/s at 50 m; in the worst hours {d['coldest_c']['value']:.0f} °C and {d['strongest_ms']['value']:.0f} m/s."
    limits: list[tuple[str, float, float, bool]] = []  # what, December average, limit, whether more is worse
    if rocket == "sls-block-1":
        limits = [("the average temperature while the tanks are filled", d["mean_c"]["value"], rules["weather-sls-fuelling"]["mean_temperature_c_min"], False),
                  ("the wind while the tanks are filled", d["wind_mean_ms"]["value"], rules["weather-sls-fuelling"]["wind_m_s_max"], True)]
        worst = d["coldest_c"]["value"] < rules["weather-sls"]["temperature_c_min_range"][1] or d["strongest_ms"]["value"] > rules["weather-sls"]["gust_m_s_max"]["at_40_m"]
        name = "the published rules for SLS"
    elif rocket == "falcon-9" and crew:
        limits = [("the wind at the pad", d["wind_mean_ms"]["value"], rules["weather-falcon9-crew"]["wind_m_s_max"], True)]
        worst = d["strongest_ms"]["value"] > rules["weather-falcon9-crew"]["wind_m_s_max"]
        name = "the published rules for Falcon 9 with a crew"
    else:
        return [{"state": "note", "text": "No launch weather rules of this rocket are in the register, so the weather is not judged.", "seen": seen}]
    broken = [what for what, value, limit, more in limits if (value > limit if more else value < limit)]
    out = [{"state": "open" if broken else "met", "text": f"Average December weather at {e['name']} keeps {name}" + (f". Broken: {', '.join(broken)}." if broken else "."), "seen": seen}]
    if worst and not broken:
        out.append({"state": "action", "text": "On the worst days of December the same rules forbid the launch. Keep another day ready.", "seen": ""})
    return out


def aloft(w: dict[str, Any]) -> dict[str, Any]:
    """The load of the wind against what makers of real rockets have stated. The limit of this rocket itself is hardly ever published."""
    load, least = w["load_lag"] / 1000, w["least_break"] / 1000
    seen = f"Pressure times angle reaches {load:,.0f} kPa·°, with {wind.LAG}° added for the lag of a real steering."
    if not w["beyond"]:
        return {"state": "met", "text": f"The load of the wind lies within what every one of eight rockets withstands whose makers state it; the weakest of them breaks at {least:,.0f} kPa·°. The limit of this rocket is not published.", "seen": seen, "source": wind.BREAKS_FROM}
    of = f"{w['beyond']} of eight rockets whose makers state a breaking load might break under it. The limit of this rocket is not published."
    if w["beyond"] <= 2:
        return {"state": "note", "text": f"The load of the wind is below what most rockets withstand: {of}", "seen": seen, "source": wind.BREAKS_FROM}
    if w["beyond"] <= 4:
        return {"state": "action", "text": f"The load of the wind is high: {of} A launch team would weigh whether to wait for another day.", "seen": seen, "source": wind.BREAKS_FROM}
    return {"state": "open", "text": f"The load of the wind lies within what most rockets withstand: {of} A launch team would wait for another day.", "seen": seen, "source": wind.BREAKS_FROM}


def points(e: dict[str, Any], f: dict[str, Any]) -> list[dict[str, Any]]:
    """The gates for one flight. A flight that begins in space, on the Moon or on Mars has none."""
    site, climb = e["lock"].get("site"), next((s for s in f["stretches"] if s["kind"] == "climb"), None)
    if not site or not climb or site["body"] != "earth":
        return []
    if not site.get("place"):
        return [{"state": "note", "text": "The flight starts at co-ordinates that are no launch site of the register. Direction and weather are not judged.", "seen": ""}]
    out = []
    pad = next((p for p in register().get(site["place"]).get("pads", []) if p["id"] == site.get("pad")), None)
    if pad and pad.get("status") in UNFINISHED:
        out.append({"state": "note", "text": f"{pad['name']} was not finished on 31 December 2026. This flight takes it as finished; that is an assumption.", "seen": pad.get("note") or ""})
    azimuth = heading(climb)
    if azimuth is not None:
        out.append(direction(site["place"], azimuth, float((f.get("climb") or {}).get("inclination_deg") or 0.0)))
    if w := f["marks"].get("wind"):
        out.append(aloft(w))
    return out + weather(site["place"], (e["lock"].get("vehicle") or {}).get("register"), int(e["setup"]["plan"].get("crew") or 0))
