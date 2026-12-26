"""Reads the register, joins what belongs together and puts every figure into words."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from cortexa.core.errors import NotFound
from cortexa.core.settings import PROGRAM_ROOT

FOLDER = PROGRAM_ROOT / "register"
KINDS = {
    "organisation": ("Organisations", "Organisation"), "programme": ("Programmes", "Programme"), "rocket": ("Rockets", "Rocket"), "engine": ("Engines", "Rocket engine"),
    "ship": ("Crew and cargo ships", "Crew or cargo ship"), "lander": ("Landers", "Lander"), "rover": ("Rovers and flyers", "Rover or flyer"), "suit": ("Suits", "Space suit"),
    "station": ("Stations and habitats", "Station or habitat"), "power": ("Power sources", "Power source"), "spacecraft": ("Craft at the Moon and Mars", "Spacecraft"),
    "technology": ("Technologies being proven", "Technology"), "place": ("Places", "Place"),
}
STATUS = {
    "operating": ("Operating", "In regular use"), "flown": ("Flown", "Has flown, and is not in regular use"), "tested": ("Tested", "Tested on Earth or in part; not yet in real use"),
    "development": ("In development", "Being built or designed"), "planned": ("Planned", "Announced; not yet being built"), "paused": ("Paused", "Work has stopped for now"),
    "cancelled": ("Cancelled", "Given up before use"), "ended": ("Ended", "Out of use"),
}
TYPES = {
    "launch_site": "Launch site", "ground_station": "Ground station", "test_facility": "Test facility", "field_site": "Field site", "works": "Factory", "control": "Mission control",
    "landing": "Landing site", "impact": "Impact site", "candidate": "Candidate landing region",
}
BASIS = {
    "published": ("Published", "Stated by its maker, an agency or a reference work"), "measured": ("Measured", "Measured in use"),
    "estimate": ("Estimate", "Estimated from outside, or worked out from other figures"), "not_published": ("Not published", "Nobody has made it public"),
}

# what a figure is called, and how it is written
FIGURES: dict[str, tuple[str, str]] = {
    "height_m": ("Height", "m"), "length_m": ("Length", "m"), "width_m": ("Width", "m"), "depth_m": ("Depth", "m"), "diameter_m": ("Diameter", "m"),
    "liftoff_mass_kg": ("Lift-off mass", "kg"), "mass_kg": ("Mass", "kg"), "dry_mass_kg": ("Dry mass", "kg"), "propellant_kg": ("Propellant", "kg"),
    "liftoff_thrust_n": ("Thrust at lift-off", "N"), "thrust_sl_n": ("Thrust at sea level", "N"), "thrust_peak_sl_n": ("Greatest thrust at sea level", "N"), "thrust_vac_n": ("Thrust in vacuum", "N"), "main_thrust_n": ("Main engine thrust", "N"), "thrust_n": ("Thrust in vacuum", "N"), "tower_kg": ("Escape tower, let go during the climb", "kg"),
    "isp_sl_s": ("Specific impulse at sea level", "s"), "isp_vac_s": ("Specific impulse in vacuum", "s"), "isp_s": ("Specific impulse", "s"), "burn_s": ("Burn time", "s"),
    "payload_leo_kg": ("Payload to low Earth orbit", "kg"), "payload_leo_reused_kg": ("Payload to low Earth orbit, recovering the booster", "kg"),
    "payload_sso_kg": ("Payload to Sun-synchronous orbit", "kg"), "payload_gto_kg": ("Payload to geostationary transfer orbit", "kg"), "payload_moon_kg": ("Payload towards the Moon", "kg"),
    "payload_mars_kg": ("Payload towards Mars", "kg"), "payload_kg": ("Payload", "kg"), "payload_down_kg": ("Payload to the surface", "kg"), "payload_up_kg": ("Payload from the surface", "kg"),
    "cargo_up_kg": ("Cargo up", "kg"), "cargo_down_kg": ("Cargo down", "kg"),
    "fairing_diameter_m": ("Fairing diameter", "m"), "fairing_length_m": ("Fairing length", "m"), "fairing_mass_kg": ("Fairing mass", "kg"),
    "flights": ("Flights", ""), "successes": ("Successful flights", ""), "flights_2026": ("Flights in 2026", ""),
    "chamber_bar": ("Chamber pressure", "bar"), "throttle_min_pct": ("Lowest throttle", "%"), "expansion_ratio": ("Nozzle expansion ratio", ""), "mixture_ratio": ("Mixture ratio, oxidiser to fuel", ""),
    "exit_diameter_m": ("Nozzle exit diameter", "m"),
    "swing_deg": ("Greatest swing of the engine", "°"),
    "delta_v_ms": ("Delta-v", "m/s"), "crew": ("Crew", ""), "endurance_days": ("Free flight", "days"), "docked_days": ("Docked", "days"), "habitable_m3": ("Habitable volume", "m³"),
    "pressurised_m3": ("Pressurised volume", "m³"), "cabin_pressure_pa": ("Cabin pressure", "Pa"), "power_w": ("Electric power", "W"),
    "engines": ("Engines", ""), "surface_days": ("Time on the surface", "days"), "landing_accuracy_m": ("Landing accuracy", "m"),
    "wheels": ("Wheels", ""), "wheel_diameter_m": ("Wheel diameter", "m"), "wheel_width_m": ("Wheel width", "m"), "wheel_load_limit_n": ("Highest load on a wheel", "N"), "clearance_m": ("Ground clearance", "m"),
    "wheelbase_m": ("Wheelbase", "m"), "track_m": ("Track width", "m"), "top_speed_ms": ("Top speed", "m/s"), "range_km": ("Range", "km"), "driven_km": ("Distance covered", "km"),
    "battery_wh": ("Battery", "Wh"), "panel_m2": ("Solar panels", "m²"), "max_slope_deg": ("Steepest slope", "°"), "life_days": ("Design life", "days"), "rotor_diameter_m": ("Rotor diameter", "m"),
    "pressure_pa": ("Pressure", "Pa"), "eva_hours": ("Length of a spacewalk", "h"), "oxygen_kg": ("Oxygen", "kg"), "co2_capacity_kg": ("Carbon dioxide it can take up", "kg"),
    "cooling_water_kg": ("Cooling water", "kg"), "cooling_w": ("Cooling power", "W"), "metabolic_w": ("Heat of the wearer, average", "W"), "life_years": ("Design life", "years"),
    "umbilical_m": ("Umbilical", "m"), "prebreathe_h": ("Oxygen breathing before", "h"), "leak_kg_h": ("Leak rate", "kg/h"),
    "design_years": ("Design life", "years"), "water_recovery_pct": ("Water recovered", "%"), "electric_w": ("Electric power", "W"), "thermal_w": ("Heat", "W"), "area_m2": ("Area", "m²"),
    "loss_pct_year": ("Loss of power each year", "%"), "antenna_m": ("Main antenna", "m"), "relay_mbit_s": ("Relay data rate", "Mbit/s"), "relay_mbit_day": ("Relay data a day", "Mbit"),
    "propellant_left_kg": ("Propellant left", "kg"), "elevation_m": ("Elevation", "m"),
    "pressure_min_pa": ("Lowest pressure", "Pa"), "temperature_min_c": ("Lowest temperature", "°C"), "temperature_max_c": ("Highest temperature", "°C"), "sun_w_m2": ("Artificial sunlight", "W/m²"),
    "wind_max_ms": ("Highest wind", "m/s"), "acoustic_db": ("Sound pressure level", "dB"), "force_n": ("Highest force", "N"), "mass_max_kg": ("Heaviest object", "kg"), "beam_mev": ("Beam energy", "MeV"),
    "output_kg_h": ("Output", "kg/h"), "output_total_kg": ("Total output so far", "kg"), "purity_pct": ("Purity", "%"), "efficiency_pct": ("Efficiency", "%"), "temperature_c": ("Working temperature", "°C"),
    "life_h": ("Life", "h"), "conversion_pct": ("Share converted", "%"), "rate_mbit_s": ("Data rate", "Mbit/s"), "energy_kwh_kg": ("Energy for each kilogram", "kWh/kg"),
    "mean_c": ("Temperature, average", "°C"), "coldest_c": ("Coldest hour", "°C"), "warmest_c": ("Warmest hour", "°C"), "wind_mean_ms": ("Wind at 50 m, average", "m/s"), "strongest_ms": ("Strongest wind at 50 m", "m/s"),
    "rain_mm_day": ("Rain and snow", "mm a day"), "cloud_pct": ("Clouds", "%"),
    "people": ("People", ""), "founded": ("Founded", "year"), "budget_usd": ("Budget a year", "US$"),
}

NAMES = {
    "united states": "US", "china": "CN", "japan": "JP", "russia": "RU", "india": "IN", "germany": "DE", "france": "FR", "italy": "IT", "spain": "ES", "sweden": "SE", "canada": "CA",
    "south korea": "KR", "united arab emirates": "AE", "pakistan": "PK", "taiwan": "TW", "new zealand": "NZ", "europe": "EU", "esa": "EU", "united kingdom": "GB",
}
EUROPE = {"EU", "DE", "FR", "IT", "ES", "GB", "SE", "NO", "NL", "DK", "FI", "LU", "BE", "CH", "AT", "PL", "PT", "CZ"}
REGIONS = {"US": "United States", "CN": "China", "EU": "Europe", "RU": "Russia", "JP": "Japan", "IN": "India", "other": "Others"}


def regions(country: str) -> list[str]:
    """Which of the main actors an entry belongs to. A shared one belongs to each."""
    text = country.lower()
    codes = {c for n, c in NAMES.items() if n in text} | {c for c in re.findall(r"\b[A-Z]{2}\b", country)}
    out = [r for r in ("US", "CN", "EU", "RU", "JP", "IN") if r in codes or (r == "EU" and codes & EUROPE)]
    return out or ["other"]


def corridor(c: dict[str, Any]) -> str:
    """A statement about launch directions in words."""
    def some(x: list[float]) -> str:
        return ", ".join(f"{v:g}°" for v in x)

    out = []
    if a := c.get("azimuth_deg"):
        out.append(f"Directions {some(a)}" if c["kind"] == "fixed" else f"Direction {a[0]:g}°" if a[0] == a[1] else f"Directions from {a[0]:g}° to {a[1]:g}°")
    if i := c.get("inclination_deg"):
        out.append(f"orbits inclined {some(i)}" if c["kind"] == "fixed" else f"orbits inclined {i[0]:g}° to {i[1]:g}°")
    text = ", ".join(out)
    return text[0].upper() + text[1:] + {"limit": ". This is a limit.", "fixed": ". Only these.", "offered": ". Offered by the operator.", "flown": ". Flown so far; a limit is not published."}[c["kind"]]


def words(value: Any, unit: str, beside: float | None = None) -> str:
    """A figure as an engineer would write it: 7,605 kN, 549 t, 34.5 kPa. No more digits than the source gave.

    `beside`: the largest of the figures it stands next to, so that all of them get the same unit.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return f"{value} {unit}".strip()

    def n(v: float) -> str:
        t = f"{v:,.6g}" if abs(v) < 1e6 else f"{v:,.0f}"
        return t.replace("-", "−")

    v = float(value)
    big = max(abs(v), abs(beside or 0))
    if unit == "year":
        return f"{v:.0f}"
    if unit == "US$":
        return f"{n(v / 1e9)} billion US$" if big >= 1e9 else f"{n(v / 1e6)} million US$"
    if unit == "kg":
        return f"{n(v / 1000)} t" if big >= 10_000 else f"{n(v)} kg" if big >= 1 or v == 0 else f"{n(v * 1000)} g"
    if unit == "kg/h":
        return f"{n(v)} kg/h" if big >= 1 else f"{n(v * 1000)} g/h"
    if unit in ("N", "W"):
        return f"{n(v / 1e6)} M{unit}" if big >= 1e7 or (unit == "W" and big >= 1e6) else f"{n(v / 1000)} k{unit}" if big >= 10_000 else f"{n(v)} {unit}"
    if unit == "Pa":
        return f"{n(v / 1000)} kPa" if big >= 1000 else f"{n(v)} Pa" if v >= 0.01 or v == 0 else f"{v:.1e} Pa"
    if unit == "Wh":
        return f"{n(v / 1000)} kWh" if big >= 10_000 else f"{n(v)} Wh"
    if unit == "m" and 0 < big < 1:
        return f"{n(v * 100)} cm"
    return f"{n(v)}{'' if unit in ('°', '') else ' '}{unit}".strip()


class Register:
    def __init__(self, folder: Path = FOLDER) -> None:
        self.sources: dict[str, dict[str, Any]] = {}
        self.entries: dict[str, dict[str, Any]] = {}
        self.rules: list[dict[str, Any]] = []
        self.things: dict[str, dict[str, Any]] = {}  # single things with a serial number, as they stood on the day of the freeze (D-107)
        self.repairs: dict[str, dict[str, Any]] = {}  # pads that are being rebuilt, with the day named by their owner
        self.networks: list[dict[str, Any]] = []  # ground stations that can be rented for satellites of the Earth (D-112)
        self.relays: list[dict[str, Any]] = []
        self.grounded: dict[str, dict[str, Any]] = {}  # rockets that stand still in reality after a failure
        self.fairings: list[dict[str, Any]] = []  # the usable space under them (D-110)
        for file in sorted(folder.glob("*.json")):
            d = json.loads(file.read_text())
            self.sources |= d.get("sources", {})
            self.rules += d.get("rules", [])
            self.fairings += d.get("fairings", [])
            self.things |= {x["id"]: x for x in d.get("things", [])}
            self.networks += d.get("networks", [])
            self.relays += d.get("relays", [])
            self.grounded |= {x["type"]: x for x in d.get("grounded", [])}
            self.repairs |= {x["pad"]: x for x in d.get("repairs", [])}
            self.entries |= {e["id"]: e for e in d.get("entries", [])}
        self.towards: dict[str, list[str]] = {}
        for e in self.entries.values():
            for x in self._points(e):
                if x in self.entries and x != e["id"]:
                    self.towards.setdefault(x, []).append(e["id"])

    @staticmethod
    def _points(e: dict[str, Any]) -> list[str]:
        """Everything an entry names: its owner, links, engines, the rockets of its pads, the hardware of its steps."""
        out = [e["owner"]] if e.get("owner") else []
        out += e.get("links", []) + [s["engine"] for s in e.get("stages", []) if s.get("engine")]
        out += [r for p in e.get("pads", []) for r in p.get("rockets", [])] + [u for s in e.get("steps", []) for u in s.get("uses", [])]
        return list(dict.fromkeys(out))

    def get(self, id: str) -> dict[str, Any]:
        try:
            return self.entries[id]
        except KeyError:
            raise NotFound(f"“{id}” is not in the register.") from None

    # -- lists --------------------------------------------------------------------------------------------------------------
    def brief(self, e: dict[str, Any]) -> dict[str, Any]:
        owner = self.entries.get(e.get("owner", ""))
        out = {"id": e["id"], "kind": e["kind"], "name": e["name"], "who": owner["name"] if owner else None, "regions": regions(e["country"]), "status": e.get("status"),
               "trl": e.get("trl"), "tier": e["tier"], "type": e.get("type")}
        if "lat" in e:
            out |= {"body": e["body"], "lat": e["lat"], "lon": e["lon"], "pads": [{"id": p["id"], "name": p["name"], "lat": p["lat"], "lon": p["lon"], "stand": p.get("stand_m", 0.0), "works": [{k: v for k, v in w.items() if k not in ("basis", "source", "note")} for w in p.get("works", [])]} for p in e.get("pads", []) if "lat" in p]}
        return out

    def all(self) -> list[dict[str, Any]]:
        return [self.brief(e) for e in self.entries.values()]

    def search(self, text: str, limit: int = 60) -> list[dict[str, Any]]:
        """Names first, then everything else that is written about an entry."""
        parts = [w for w in re.split(r"\s+", text.lower().strip()) if w]
        if not parts:
            return []
        found: list[tuple[int, str, dict[str, Any]]] = []
        for e in self.entries.values():
            name = f"{e['name']} {e['id'].replace('-', ' ')}".lower()
            owner = self.entries.get(e.get("owner", ""), {}).get("name", "").lower()
            if all(w in name for w in parts):
                rank = 0 if name.startswith(parts[0]) else 1
            elif all(w in f"{name} {owner} {KINDS[e['kind']][1].lower()}" for w in parts):
                rank = 2
            elif all(w in self._text(e["id"]) for w in parts):
                rank = 3
            else:
                continue
            found.append((rank * 10 + (0 if e["tier"] == "A" else 1), e["name"], e))
        return [self.brief(e) for _, _, e in sorted(found, key=lambda f: f[:2])[:limit]]

    @lru_cache(maxsize=2000)  # noqa: B019 - there is one register for the life of the program
    def _text(self, id: str) -> str:
        e = self.entries[id]
        return json.dumps([e["name"], e["summary"], e["now"], e.get("facts"), e.get("role"), e.get("field"), e.get("evidence"), e.get("mission")], ensure_ascii=False).lower()

    # -- one entry ----------------------------------------------------------------------------------------------------------
    def figure(self, f: dict[str, Any], label: str, unit: str, beside: float | None = None) -> dict[str, Any]:
        s = self.sources.get(f.get("source", ""))
        low, high = f.get("low"), f.get("high")
        said = "Not published" if f["basis"] == "not_published" else words(f["value"], unit, beside)
        span = f"{words(low if low is not None else f['value'], unit)} to {words(high if high is not None else f['value'], unit)}" if low is not None or high is not None else None
        return {"label": label, "text": said, "range": span, "value": f.get("value"), "basis": f["basis"], "note": f.get("note"), "as_of": f.get("as_of"),
                "source": {"title": s["title"], "url": s["url"]} if s else None}

    def figures(self, group: dict[str, Any]) -> list[dict[str, Any]]:
        order = list(FIGURES)
        return [{"key": k, **self.figure(f, *FIGURES.get(k, (k, "")))} for k, f in sorted(group.items(), key=lambda i: order.index(i[0]) if i[0] in FIGURES else 999)]

    def _towers(self, pad: dict[str, Any]) -> list[dict[str, Any]]:
        """What stands on a pad, with its height; things that are alike in one line."""
        alike: dict[tuple[str, float, str], list[dict[str, Any]]] = {}
        for w in pad.get("works", []):
            alike.setdefault((w["name"], w["h"], w["basis"]), []).append(w)
        return [self.figure({"value": h, "basis": basis, "source": of[0]["source"], "note": of[0].get("note")}, name + (f", {len(of)} of them" if len(of) > 1 else ""), "m") for (name, h, basis), of in alike.items()]

    def link(self, id: str) -> dict[str, Any]:
        e = self.entries[id]
        return {"id": id, "name": e["name"], "kind": e["kind"], "status": e.get("status"), "trl": e.get("trl")}

    def full(self, id: str) -> dict[str, Any]:
        e = self.get(id)
        own = [x for x in self._points(e) if x in self.entries and x != e.get("owner")]
        back = [x for x in self.towards.get(id, []) if x not in own]
        out = {k: v for k, v in e.items() if k not in ("figures", "more", "stages", "parts", "limits", "links", "sources", "pads", "december", "corridors")}
        used = list(dict.fromkeys([*e["sources"], *self._cited(e)]))
        return out | {
            "regions": regions(e["country"]), "kind_name": KINDS[e["kind"]][1], "type_name": TYPES.get(e.get("type", "")), "who": self.link(e["owner"]) if e.get("owner") in self.entries else None,
            "figures": self.figures(e.get("figures", {})) + [self.figure(m, m["label"], m.get("unit", "")) for m in e.get("more", [])],
            "limits": self.figures(e.get("limits", {})), "december": self.figures(e.get("december", {})),
            "corridors": [c | {"text": corridor(c), "source": {"title": (s := self.sources[c["source"]])["title"], "url": s["url"]}} for c in e.get("corridors", [])],
            "stages": [{k: v for k, v in s.items() if k != "figures"} | {"figures": self.figures(s.get("figures", {})), "engine_name": self.entries[s["engine"]]["name"] if s.get("engine") in self.entries else None}
                       for s in e.get("stages", [])],
            "parts": [{"name": s["name"], "passive": bool(s.get("passive")), "stays": bool(s.get("stays")), "figures": self.figures(s["figures"])} for s in e.get("parts", [])],
            "pads": [{k: v for k, v in p.items() if k != "works"} | {"rockets": [self.link(r) for r in p.get("rockets", []) if r in self.entries], "towers": self._towers(p)} for p in e.get("pads", [])],
            "links": [self.link(x) for x in own], "named_by": [self.link(x) for x in back],
            "sources": [{"id": s, **self.sources[s]} for s in used if s in self.sources],
        }

    @staticmethod
    def _cited(e: dict[str, Any]) -> list[str]:
        groups = [e.get("figures", {}), e.get("limits", {}), e.get("december", {}), *[s.get("figures", {}) for s in [*e.get("stages", []), *e.get("parts", [])]]]
        out = [f.get("source") for g in groups for f in g.values()] + [m.get("source") for m in e.get("more", [])]
        out += [s.get("source") for s in [*e.get("steps", []), *e.get("evidence", []), *e.get("corridors", [])]]
        return [s for s in out if s]

    def compare(self, ids: list[str]) -> dict[str, Any]:
        """The same figures side by side; one that is missing everywhere is left out."""
        es = [self.get(i) for i in ids]
        keys = [k for k in FIGURES if any(e.get("figures", {}).get(k, {}).get("value") is not None for e in es)]
        rows = []
        for k in keys:
            cells = [e.get("figures", {}).get(k) for e in es]
            most = max((abs(c["value"]) for c in cells if c and isinstance(c.get("value"), (int, float))), default=0.0)
            rows.append({"key": k, "label": FIGURES[k][0], "cells": [self.figure(c, *FIGURES[k], beside=most) if c else None for c in cells]})
        return {"entries": [self.brief(e) for e in es], "rows": rows}


@lru_cache
def register() -> Register:
    return Register()
