"""Is the register sound? Every figure with a source, every link to something that exists (D-80).

Usage: python tools/check_register.py [file.json ...]   without names: the whole folder, links included.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any

FOLDER = Path(__file__).resolve().parents[1] / "register"
KINDS = {"organisation", "rocket", "engine", "ship", "lander", "rover", "suit", "station", "power", "spacecraft", "place", "technology", "programme"}
STATUS = {"operating", "flown", "tested", "development", "planned", "paused", "cancelled", "ended"}
BASIS = {"published", "measured", "estimate", "not_published"}
PLACES = {"launch_site", "ground_station", "test_facility", "field_site", "works", "control", "landing", "impact", "candidate"}
BODIES = {"earth", "moon", "mars", "phobos", "deimos", "sun"}
WHERE = {"laboratory", "chamber", "earth_field", "orbit", "moon", "mars", "deep_space"}
TESTS = {"vacuum", "thermal", "solar", "vibration", "acoustic", "shock", "gravity", "pool", "mars_air", "dust", "radiation", "arcjet", "drop", "field"}
WORKS = {"tower", "mast", "strongback", "platform", "gantry", "catcher", "tulip", "table", "water"}
PROPELLANTS = {"lox/rp1", "lox/lh2", "lox/ch4", "nto/udmh", "nto/mmh", "solid", "monopropellant", "other"}

VOCABULARY: dict[str, tuple[str, ...]] = {
    "rocket": ("height_m", "diameter_m", "liftoff_mass_kg", "liftoff_thrust_n", "payload_leo_kg", "payload_leo_reused_kg", "payload_sso_kg", "payload_gto_kg",
               "payload_moon_kg", "payload_mars_kg", "fairing_diameter_m", "fairing_length_m", "fairing_mass_kg", "flights", "successes", "flights_2026"),
    "stage": ("propellant_kg", "dry_mass_kg", "thrust_sl_n", "thrust_peak_sl_n", "thrust_vac_n", "isp_sl_s", "isp_vac_s", "burn_s", "diameter_m", "length_m"),
    "engine": ("thrust_sl_n", "thrust_vac_n", "isp_sl_s", "isp_vac_s", "chamber_bar", "mass_kg", "throttle_min_pct", "expansion_ratio", "mixture_ratio", "exit_diameter_m", "swing_deg"),
    "ship": ("mass_kg", "dry_mass_kg", "propellant_kg", "delta_v_ms", "crew", "endurance_days", "docked_days", "habitable_m3", "pressurised_m3", "diameter_m",
             "length_m", "main_thrust_n", "isp_s", "cabin_pressure_pa", "cargo_up_kg", "cargo_down_kg", "power_w", "flights"),
    "lander": ("mass_kg", "dry_mass_kg", "propellant_kg", "payload_down_kg", "payload_up_kg", "crew", "main_thrust_n", "engines", "isp_s", "height_m", "width_m",
               "surface_days", "power_w", "pressurised_m3", "landing_accuracy_m", "throttle_min_pct"),
    "part": ("dry_mass_kg", "propellant_kg", "thrust_n", "isp_s", "diameter_m", "throttle_min_pct", "tower_kg"),
    "rover": ("mass_kg", "payload_kg", "crew", "wheels", "wheel_diameter_m", "wheel_width_m", "wheel_load_limit_n", "length_m", "width_m", "height_m", "clearance_m",
              "wheelbase_m", "track_m", "top_speed_ms", "range_km", "driven_km", "power_w", "battery_wh", "panel_m2", "max_slope_deg", "life_days", "rotor_diameter_m"),
    "suit": ("mass_kg", "pressure_pa", "eva_hours", "oxygen_kg", "co2_capacity_kg", "cooling_water_kg", "cooling_w", "power_w", "battery_wh", "metabolic_w", "life_years",
             "umbilical_m", "prebreathe_h", "leak_kg_h"),
    "station": ("mass_kg", "pressurised_m3", "habitable_m3", "crew", "power_w", "pressure_pa", "length_m", "diameter_m", "design_years", "water_recovery_pct"),
    "power": ("electric_w", "thermal_w", "mass_kg", "life_years", "battery_wh", "area_m2", "loss_pct_year"),
    "spacecraft": ("mass_kg", "dry_mass_kg", "power_w", "antenna_m", "relay_mbit_s", "relay_mbit_day", "propellant_left_kg", "delta_v_ms"),
    "place": ("elevation_m",),
    "limits": ("diameter_m", "height_m", "length_m", "width_m", "depth_m", "pressure_min_pa", "temperature_min_c", "temperature_max_c", "sun_w_m2", "wind_max_ms",
               "acoustic_db", "force_n", "mass_max_kg", "area_m2", "beam_mev"),
    "december": ("mean_c", "coldest_c", "warmest_c", "wind_mean_ms", "strongest_ms", "rain_mm_day", "cloud_pct"),
    "technology": ("output_kg_h", "output_total_kg", "purity_pct", "efficiency_pct", "mass_kg", "power_w", "temperature_c", "pressure_pa", "life_h", "conversion_pct",
                   "rate_mbit_s", "range_km", "electric_w", "energy_kwh_kg"),
    "organisation": ("people", "founded", "budget_usd"),
    "programme": (),
}
LOOKS, SHELLS = {"service", "trunk", "capsule", "cone", "lander", "ascent", "sail"}, {"", "capsule", "cone"}
STARTS, LEGS = {"earth", "moon-way", "moon", "mars", "station"}, {"leave", "stop", "land", "rise", "home", "visit", "down", "mars"}
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def figure(where: str, name: str, f: Any, sources: set[str], allowed: tuple[str, ...] | None, out: list[str]) -> None:
    if allowed is not None and name not in allowed:
        out.append(f"{where}: figure “{name}” is not in the vocabulary; use `more`")
    if not isinstance(f, dict) or f.get("basis") not in BASIS:
        out.append(f"{where}: {name} has no basis")
        return
    if f["basis"] == "not_published":
        if f.get("value") is not None:
            out.append(f"{where}: {name} is “not published” but has a value")
        return
    if f.get("value") is None:
        out.append(f"{where}: {name} has no value")
    if allowed is not None and not isinstance(f.get("value"), (int, float)):
        out.append(f"{where}: {name} is not a number")
    if f.get("source") not in sources:
        out.append(f"{where}: {name} has no known source ({f.get('source')})")
    if f["basis"] == "estimate" and not f.get("note"):
        out.append(f"{where}: {name} is an estimate without a note on how it was made")


def agree(e: dict[str, Any]) -> list[str]:
    """Do the figures of a rocket agree with each other? The calculation of a flight takes both the whole and the stages."""
    def v(figures: dict[str, Any], name: str) -> float:
        return (figures.get(name) or {}).get("value") or 0.0

    out, stages, all_ = [], e.get("stages") or [], e.get("figures", {})
    wide = [v(s["figures"], "diameter_m") for s in stages if s["role"] != "booster"]
    if wide and min(wide) and v(all_, "diameter_m") > 1.05 * max([*wide, v(all_, "fairing_diameter_m")]):
        out.append("diameter_m is wider than every stage and the fairing; the width across the boosters belongs in the note")
    masses = [(v(s["figures"], "propellant_kg"), v(s["figures"], "dry_mass_kg"), s["count"]) for s in stages]
    whole = all_.get("liftoff_mass_kg") or {}
    if masses and whole.get("value") and all(a and b for a, b, _ in masses):
        total = sum(n * (a + b) for a, b, n in masses) + v(all_, "payload_leo_kg") + v(all_, "fairing_mass_kg")
        if abs(total / whole["value"] - 1) > 0.05 and not whole.get("note"):
            out.append(f"the stages add up to {total:,.0f} kg, liftoff_mass_kg says {whole['value']:,.0f}; correct it or say so in its note")
    return out


def check(files: list[Path], links: bool) -> tuple[list[str], dict[str, int]]:
    out: list[str] = []
    data = {f: json.loads(f.read_text()) for f in files}
    sources: set[str] = set()
    for f, d in data.items():
        for k, s in d.get("sources", {}).items():
            if not SLUG.match(k):
                out.append(f"{f.name}: source id “{k}” is not plain")
            if not (str(s.get("url", "")).startswith("http") and s.get("title") and s.get("publisher") and re.match(r"^\d{4}-\d\d-\d\d$", str(s.get("read", "")))):
                out.append(f"{f.name}: source {k} lacks title, publisher, url or read (a date)")
            sources.add(k)
    ids: dict[str, str] = {}
    entries = [(f, e) for f, d in data.items() for e in d.get("entries", [])]
    counts: dict[str, int] = {}
    every = {f"{e['id']}/{s.get('id')}": s for _, e in entries for s in e.get("steps", [])}
    for f, e in entries:
        w = f"{f.name} {e.get('id')}"
        if not SLUG.match(str(e.get("id", ""))):
            out.append(f"{w}: the id is not plain")
        if e["id"] in ids:
            out.append(f"{w}: the id is also used in {ids[e['id']]}")
        ids[e["id"]] = f.name
        k = e.get("kind")
        if k not in KINDS:
            out.append(f"{w}: unknown kind {k}")
            continue
        counts[k] = counts.get(k, 0) + 1
        if e.get("tier") not in ("A", "B"):
            out.append(f"{w}: tier must be A or B")
        for need in ("name", "summary", "country"):
            if not e.get(need):
                out.append(f"{w}: no {need}")
        if k not in ("place", "organisation") or e.get("status"):
            if e.get("status") not in STATUS:
                out.append(f"{w}: status “{e.get('status')}”")
        if not e.get("sources") or any(s not in sources for s in e["sources"]):
            out.append(f"{w}: the text needs known sources ({[s for s in e.get('sources', []) if s not in sources]})")
        if k in ("technology", "suit", "engine", "rocket", "lander", "ship", "rover", "power") and not (isinstance(e.get("trl"), int) and 1 <= e["trl"] <= 9 and e.get("trl_note")):
            out.append(f"{w}: trl (1 to 9) and trl_note are needed")
        for n, v in e.get("figures", {}).items():
            figure(w, n, v, sources, VOCABULARY[k], out)
        for p in e.get("pads") or []:
            for i, x in enumerate(p.get("works") or []):
                at = f"{w}/{p['id']}: {x.get('name') or i}"
                if x.get("kind") not in WORKS or not x.get("name") or any(not isinstance(x.get(n), (int, float)) for n in ("e", "n", "h")):
                    out.append(f"{at}: kind, name, e, n and h are needed")
                    continue
                if x.get("basis") not in ("published", "measured", "estimate") or x.get("source") not in sources or x["source"] not in e["sources"]:
                    out.append(f"{at}: basis and a source that the place names are needed")
                if x["basis"] == "estimate" and not x.get("note"):
                    out.append(f"{at}: an estimate without a note on how it was made")
                if not 1 <= x["h"] <= 200 or math.hypot(x["e"], x["n"]) > 400 or any(not 0 < a["at"] < x["h"] for a in x.get("arms") or []):
                    out.append(f"{at}: its measures are not possible")
            if p.get("works") and not isinstance(p.get("stand_m"), (int, float)):
                out.append(f"{w}/{p['id']}: stand_m is missing")
        for b in e.get("landings") or []:
            if k != "place" or not b.get("name") or not (-90 <= b.get("lat", 99) <= 90 and -180 <= b.get("lon", 999) <= 180) or b.get("source", e["sources"][0]) not in sources:
                out.append(f"{w}: a landing place needs name, lat, lon and a known source")
        for m in e.get("more", []):
            figure(w, m.get("label", "more"), m, sources, None, out)
        if e.get("tier") == "A" and k in ("rocket", "engine", "ship", "lander", "rover", "suit", "station", "power"):
            for n in REQUIRED.get(k, ()):
                if n not in e.get("figures", {}):
                    out.append(f"{w}: {n} is missing (say not_published if it is)")
        if k == "rocket":
            stages = e.get("stages") or []
            for b in e.get("return") or []:
                i = b.get("stage")
                if not (isinstance(i, int) and 0 <= i < len(stages) - 1) or stages[i].get("propellants") == "solid":
                    out.append(f"{w}: return: only a stage below the last one, and none of solid propellant, can come back ({i})")
                    continue
                if not b.get("to") or set(b["to"]) - {"pad", "sea", "far"} or b.get("by") not in ("legs", "net", "tower"):
                    out.append(f"{w}: return of stage {i}: to (pad, sea, far) and by (legs, net, tower)")
                if any(not (isinstance(b.get(n, 0), int) and 0 <= b.get(n, 0) <= (stages[i].get("engines") or 0)) for n in ("back", "brake", "land", "first")) or not b.get("land"):
                    out.append(f"{w}: return of stage {i}: the numbers of engines do not fit the stage")
                if b.get("source") not in sources or b.get("basis") not in ("published", "measured", "estimate") or not b.get("note"):
                    out.append(f"{w}: return of stage {i}: source, basis and note are needed")
            if e.get("tier") == "A" and not e.get("stages"):
                out.append(f"{w}: no stages")
            for s in e.get("stages", []):
                sw = f"{w}/{s.get('name')}"
                if s.get("role") not in ("booster", "core", "stage", "kick") or s.get("propellants") not in PROPELLANTS or not isinstance(s.get("count"), int):
                    out.append(f"{sw}: role, propellants or count")
                for n, v in s.get("figures", {}).items():
                    figure(sw, n, v, sources, VOCABULARY["stage"], out)
                if e.get("tier") == "A":
                    for n in ("propellant_kg", "dry_mass_kg", "thrust_vac_n", "isp_vac_s"):
                        if n not in s.get("figures", {}):
                            out.append(f"{sw}: {n} is missing (say not_published if it is)")
            out.extend(f"{w}: {x}" for x in agree(e))
        for s in e.get("parts", []):
            sw = f"{w}/{s.get('name')}"
            if not s.get("name") or s.get("look") not in LOOKS or s.get("shell", "") not in SHELLS or "dry_mass_kg" not in s.get("figures", {}):
                out.append(f"{sw}: name, look, shell or dry_mass_kg")
            for n, v in s.get("figures", {}).items():
                figure(sw, n, v, sources, VOCABULARY["part"], out)
        if way := e.get("way"):
            n = len(e.get("parts") or [1])
            if way.get("start") not in STARTS or way.get("propellants") not in PROPELLANTS or way.get("source") not in sources or not way.get("said"):
                out.append(f"{w}: a way needs start, propellants, said and a known source")
            for g in way.get("legs", []):
                if g.get("do") not in LEGS or not g.get("by") or any(i >= n for i in (*g["by"], *g.get("drop", []), *g.get("before", []))):
                    out.append(f"{w}: the leg {g.get('do')} of the way needs a known kind and parts that push")
            if way.get("mass_kg") and not any(abs((m.get("value") if isinstance(m.get("value"), (int, float)) else 0) / way["mass_kg"] - 1) < 0.001 for m in (*e.get("more", []), *e.get("figures", {}).values())):
                out.append(f"{w}: mass_kg of the way stands nowhere among the figures")
        if day := e.get("day"):
            if day.get("world") not in ("orbit", "moon", "mars") or day.get("co2") not in ("lioh", "metox", "swing") or day.get("cooler") not in ("sublimator", "membrane", "pumped", "radiator") or not day.get("work_w") or day.get("source") not in sources or not day.get("said"):
                out.append(f"{w}: a day needs world, co2, cooler, work_w, said and a known source")
        if k == "place":
            if e.get("type") not in PLACES or e.get("body") not in BODIES:
                out.append(f"{w}: type or body")
            if not (isinstance(e.get("lat"), (int, float)) and -90 <= e["lat"] <= 90 and isinstance(e.get("lon"), (int, float)) and -180 <= e["lon"] <= 180):
                out.append(f"{w}: lat/lon")
            for n, v in e.get("limits", {}).items():
                figure(w, n, v, sources, VOCABULARY["limits"], out)
            for n, v in e.get("december", {}).items():
                figure(w, n, v, sources, VOCABULARY["december"], out)
            for c in e.get("corridors", []):
                a, i = c.get("azimuth_deg", []), c.get("inclination_deg", [])
                if c.get("kind") not in ("limit", "fixed", "offered", "flown") or c.get("source") not in sources or not c.get("said") or not (a or i):
                    out.append(f"{w}: a corridor needs kind, said, source and directions or inclinations")
                if any(not 0 <= x < 360 for x in a) or any(not 0 <= x <= 180 for x in i) or c.get("kind") != "fixed" and any(len(x) not in (0, 2) for x in (a, i)):
                    out.append(f"{w}: the directions of a corridor")
            if set(e.get("tests", [])) - TESTS:
                out.append(f"{w}: unknown tests {set(e['tests']) - TESTS}")
        if k in ("spacecraft", "station") and (o := e.get("orbit")) and "text" not in o:
            if o.get("body") not in BODIES or o.get("basis") not in BASIS or (o.get("source") not in sources):
                out.append(f"{w}: orbit needs body, basis and source, or text")
        if k == "technology":
            if not e.get("evidence") or not e.get("unproven") or not e.get("next") or not e.get("field"):
                out.append(f"{w}: field, evidence, unproven and next are needed")
            for v in e.get("evidence", []):
                if v.get("where") not in WHERE or v.get("source") not in sources or not v.get("result"):
                    out.append(f"{w}: evidence of {v.get('date')} needs where, result and source")
        if k == "programme":
            steps = {s.get("id") for s in e.get("steps", [])}
            if not steps:
                out.append(f"{w}: no steps")
            for s in e.get("steps", []):
                if s.get("state") not in ("done", "next", "planned") or s.get("source") not in sources or not s.get("name") or not s.get("date") or not s.get("proves"):
                    out.append(f"{w}/{s.get('id')}: state, source, name, date and proves are needed")
                if (set(s.get("needs", [])) | set(s.get("needs_any", []))) - steps:
                    out.append(f"{w}/{s.get('id')}: needs unknown steps {(set(s.get('needs', [])) | set(s.get('needs_any', []))) - steps}")
                for x in [*([s["same"]] if s.get("same") else []), *s.get("made_of", [])]:
                    if x not in every:
                        out.append(f"{w}/{s.get('id')}: points to “{x}”, which is no step")
                    elif x == s.get("same") and (every[x].get("same") or (every[x]["state"] == "done") != (s["state"] == "done")):
                        out.append(f"{w}/{s.get('id')}: “{x}” is itself the same as another step, or only one of the two is done")
    if links:
        for f, e in entries:
            w = f"{f.name} {e['id']}"
            wanted = list(e.get("links", [])) + ([e["owner"]] if e.get("owner") else []) + [s["engine"] for s in e.get("stages", []) if s.get("engine")]
            wanted += [x for x in ((e.get("way") or {}).get("rocket"), (e.get("way") or {}).get("site"), ((e.get("way") or {}).get("like") or {}).get("entry"), (e.get("day") or {}).get("place")) if x]
            wanted += [r for p in e.get("pads", []) for r in p.get("rockets", [])] + [u for s in e.get("steps", []) for u in s.get("uses", [])]
            out += [f"{w}: points to “{x}”, which is not in the register" for x in dict.fromkeys(wanted) if x not in ids]
        out += single(data, sources, ids) + spaces(data, sources, ids) + networks(data, sources)
    return out, counts


def single(data: dict[Path, dict[str, Any]], sources: set[str], ids: dict[str, str]) -> list[str]:
    """Single things with a serial number: boosters, ships, capsules, as they stood on the day of the freeze (D-107)."""
    out, seen = [], set[str]()
    for f, d in data.items():
        for x in d.get("grounded", []):
            if x.get("type") not in ids or x.get("source") not in sources or not x.get("said") or not x.get("basis") or not re.match(r"^\d{4}-\d\d-\d\d$", str(x.get("since"))):
                out.append(f"{f.name}: {x.get('type')} stands still: type, since, said, basis and a known source are needed")
        for x in d.get("repairs", []):
            if x.get("source") not in sources or not x.get("said") or not re.match(r"^\d{4}-\d\d-\d\d$", str(x.get("until"))) or str(x.get("pad")).split(".")[0] not in ids:
                out.append(f"{f.name}: the repair of {x.get('pad')} needs a pad, until, said and a known source")
    for f, d in data.items():
        for x in d.get("things", []):
            w = f"{f.name} {x.get('id')}"
            if not SLUG.match(str(x.get("id", ""))) or x["id"] in seen:
                out.append(f"{w}: the id is not plain, or is used twice")
            seen.add(x["id"])
            if x.get("kind") not in THINGS or x.get("state") not in STATES or not x.get("serial") or not x.get("name") or not x.get("note") or x.get("source") not in sources:
                out.append(f"{w}: kind, state, serial, name, note and a known source are needed")
            if x.get("type") not in ids or x.get("place") not in ids:
                out.append(f"{w}: type or place is not in the register")
            if x.get("last") and not re.match(r"^\d{4}-\d\d-\d\d$", x["last"]) or x.get("state") == "between" and x.get("kind") != "fairing" and not x.get("last"):
                out.append(f"{w}: last must be a date")
    return out


def spaces(data: dict[Path, dict[str, Any]], sources: set[str], ids: dict[str, str]) -> list[str]:
    """The usable space under a fairing: heights that only rise, widths inside the outer one (D-110)."""
    out = []
    for f, d in data.items():
        for x in d.get("fairings", []):
            w, p = f"{f.name} {x.get('id')}", x.get("profile_mm") or []
            if not x.get("name") or not x.get("note") or x.get("source") not in sources or x.get("basis") not in ("published", "estimate"):
                out.append(f"{w}: name, note, basis and a known source are needed")
            if p == [] and x["basis"] == "estimate" and len(x.get("outer_m") or []) == 2:
                pass  # only the outside is known
            elif len(p) < 3 or p[0][0] != 0 or any(b[0] < a[0] for a, b in zip(p, p[1:], strict=False)) or any(not 0 <= q[1] < (x.get("outer_m") or [99])[0] * 1000 for q in p):
                out.append(f"{w}: its profile is not possible")
            if any(r not in ids for r in x.get("rockets", [])):
                out.append(f"{w}: names a rocket that is not in the register")
            for a in x.get("adapters", []):
                if not a.get("name") or "kg" not in a or any(b[0] <= c[0] for c, b in zip(a["limit"], a["limit"][1:], strict=False)):
                    out.append(f"{w}: adapter {a.get('name')}")
    return out


def networks(data: dict[Path, dict[str, Any]], sources: set[str]) -> list[str]:
    """Ground stations for satellites of the Earth: a name, a place, a source (D-112)."""
    out, seen = [], set[str]()
    for f, d in data.items():
        for n in [*d.get("networks", []), *d.get("relays", [])]:
            if not n.get("name") or n.get("source") not in sources or not n.get("note"):
                out.append(f"{f.name}: network {n.get('id')} needs name, note and a known source")
            for s in n.get("stations", []):
                if s["id"] in seen or not (-90 <= s["lat"] <= 90 and -180 <= s["lon"] <= 180) or s.get("basis") not in ("published", "estimate"):
                    out.append(f"{f.name}: station {s['id']}")
                seen.add(s["id"])
    return out


THINGS = {"booster", "ship", "capsule", "fairing", "recovery_ship", "landing_zone"}
STATES = {"ready", "between", "new", "in_use", "other", "retired"}
REQUIRED = {
    "rocket": ("height_m", "diameter_m", "liftoff_mass_kg", "liftoff_thrust_n", "payload_leo_kg", "flights", "successes"),
    "engine": ("thrust_vac_n", "isp_vac_s", "chamber_bar", "mass_kg"),
    "ship": ("mass_kg", "crew", "delta_v_ms", "habitable_m3", "diameter_m"),
    "lander": ("mass_kg", "dry_mass_kg", "payload_down_kg", "main_thrust_n", "isp_s", "height_m"),
    "rover": ("mass_kg", "wheels", "wheel_diameter_m", "wheel_width_m", "length_m", "width_m", "height_m", "top_speed_ms", "power_w"),
    "suit": ("mass_kg", "pressure_pa", "eva_hours"),
    "station": ("mass_kg", "pressurised_m3", "crew", "power_w"),
    "power": ("electric_w", "mass_kg"),
}

if __name__ == "__main__":
    names = [Path(a) for a in sys.argv[1:]]
    found, n = check(names or sorted(FOLDER.glob("*.json")), links=not names)
    for line in found:
        print(line)
    print(f"{sum(n.values())} entries: " + ", ".join(f"{v} {k}" for k, v in sorted(n.items())))
    print("The register is sound." if not found else f"{len(found)} faults.")
    sys.exit(1 if found else 0)
