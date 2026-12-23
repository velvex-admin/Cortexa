"""One interface for the conditions of any place (D-20), and the site report built from it (D-49)."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData, Unavailable
from cortexa.core.provenance import Quantity, Snapshot
from cortexa.data import catalogue
from cortexa.data.cover import WORDS, Cover
from cortexa.data.heights import Heights
from cortexa.environment import atmosphere, gravity
from cortexa.environment.climate import MONTHS, Climate

AU = 1.495978707e11
SUNLIGHT = 1361.0  # W/m² at 1 au
PANEL = 0.20  # share of sunlight an ordinary panel turns into power
DAY = 86400.0


def duration(seconds: float) -> str:
    s = abs(seconds)
    if s < 90:
        return f"{s:.0f} seconds" if s >= 2 else f"{s:.1f} seconds"
    if s < 5400:
        return f"{s / 60:.0f} minutes"
    if s < 36 * 3600:
        h = round(s / 360) / 10
        return f"{h:g} hours"
    return f"{s / DAY:,.0f} days" if s < 2 * 365.25 * DAY else f"{s / DAY / 365.25:.1f} years"


class Environment:
    def __init__(self, astro: Astronomy, heights: Heights, cover: Cover, climate: Climate) -> None:
        self.astro, self.heights, self.cover, self.climate = astro, heights, cover, climate

    # -- pieces -----------------------------------------------------------------
    def ground(self, body: str, lat: float, lon: float, span: float = 90.0) -> dict[str, Any] | None:
        """Height and slope of the ground, or None where no terrain map exists."""
        if not self.heights.sources(body):
            return None
        c = self.astro.constants(body)
        p = self.heights.patch(body, lat, lon, max(span, 60.0), c["equatorial_radius"])
        h = np.asarray(p["height"])
        n = h.shape[0]
        side = max(span, 60.0)
        axis = np.linspace(-side / 2, side / 2, n)
        east, north = np.meshgrid(axis, -axis)
        a = np.c_[east.ravel(), north.ravel(), np.ones(n * n)]
        (ge, gn, _), *_ = np.linalg.lstsq(a, h.ravel(), rcond=None)
        rough = float(np.std(h.ravel() - a @ np.array([ge, gn, h.mean()]), ddof=3)) if n > 2 else 0.0
        entry = catalogue.entry(p["source"])
        return {
            "height": float(h[n // 2, n // 2]), "slope": math.degrees(math.atan(math.hypot(ge, gn))),
            "aspect": (math.degrees(math.atan2(-ge, -gn)) + 360) % 360, "rough": rough, "source": entry,
            "spacing": p["spacing_m"],
        }

    def solar_day(self, body: str) -> float:
        """From one noon to the next, in seconds."""
        b = self.astro.body(body)
        spin = self.astro.constants(body)["spin_rate"]
        around = b if b.parent == "sun" else self.astro.body(b.parent or "sun")
        return abs(2 * math.pi / (spin - 2 * math.pi / around.period))

    def daylight(self, body: str, lat: float, lon: float, et: float) -> dict[str, Any]:
        """Hours of sun in the day that contains this moment, and when the Sun next changes."""
        length = self.solar_day(body)
        # the Sun counts as up while any part of it shows; Earth's air lifts it a little more
        distance = self.astro.distance_to_sun(body, et)
        edge = -math.degrees(695700e3 / distance) - (0.567 if body == "earth" else 0)
        t = et + (np.arange(289) / 288 - 0.5) * length
        e = self.astro.sun_elevation(body, lat, lon, t)
        up = float(np.mean(e[:-1] > edge))
        light = float(np.mean(np.clip(np.sin(np.radians(e[:-1])), 0, None)))
        out = {"day_length": length, "sun_up": up * length, "share": up, "highest": float(e.max()),
               "lowest": float(e.min()), "now": float(e[144]), "mean_light": light, "distance": distance}
        if up in (0.0, 1.0):  # polar night or midnight sun: how long until it ends?
            coarse = np.arange(1, 430) * max(DAY, length) * (1 if length < 5 * DAY else 0.05)
            hour = np.linspace(0, length, 13)[:-1]
            for ahead in coarse:
                s = self.astro.sun_elevation(body, lat, lon, et + ahead + hour)
                if ((s > edge).any() if up == 0 else (s <= edge).any()):
                    out["changes_in"] = float(ahead)
                    break
        return out

    def earth_view(self, body: str, lat: float, lon: float, et: float) -> dict[str, Any]:
        """How often Earth stands above a level horizon over a month, and how far away it is."""
        times = et + np.linspace(0, 27.4 * DAY, 60)
        seen = 0
        la, lo = math.radians(lat), math.radians(lon)
        up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
        r = self.astro.constants(body)["equatorial_radius"]
        for t in times:
            v = self.astro.rotation(body, float(t)).T @ self.astro.state("earth", float(t), body)[:3]
            seen += (v - up * r) @ up > 0
        return {"share": seen / len(times), "distance": float(np.linalg.norm(self.astro.state("earth", et, body)[:3]))}

    # -- the report -----------------------------------------------------------------
    def report(self, body: str, lat: float, lon: float, et: float, *, full: bool = True) -> Snapshot:
        b = self.astro.body(body)
        if not b.solid:
            raise NoData(f"{b.name} has no ground to stand on.")
        c = self.astro.constants(body)
        snap = Snapshot(body, {"latitude": lat, "longitude": lon}, self.astro.utc(et))
        add = snap.quantities.append
        height = 0.0

        def attempt(f: Callable[[], None]) -> None:
            try:
                f()
            except (Unavailable, NoData):
                pass  # what cannot be known just now is left out, never guessed

        def ground() -> None:
            nonlocal height
            g = self.ground(body, lat, lon)
            if g is None:
                return
            height = g["height"]
            snap.location["elevation"] = height
            src = g["source"]["title"]
            add(Quantity("elevation", "Height", height, "m", "interpolated", src, f"{height:,.0f} m",
                         conditions=g["source"]["vertical"], uncertainty=f"map detail here is about {g['spacing']:.0f} m"))
            s = g["slope"]
            word = "Level ground" if s < 1.5 else "Gentle slope" if s < 5 else "Sloping" if s < 12 else "Steep" if s < 25 else "Very steep"
            add(Quantity("slope", "Ground", s, "°", "interpolated", src, word if s < 1.5 else f"{word}, {s:.0f}°",
                         uncertainty=f"smoothed over about {g['spacing']:.0f} m; boulders and small pits are not on the map"))

        attempt(ground)

        if body == "earth" and (k := self.cover.at(lat, lon)):
            add(Quantity("cover", "Surface", k, "", "measured", "Natural Earth outlines (1:50 million)",
                         WORDS[k][0].upper() + WORDS[k][1:]))

        g = gravity.surface(body, c, lat, height)
        ratio = g / 9.80665
        add(Quantity("gravity", "Weight", g, "m/s²", "calculated",
                     "WGS 84 normal gravity" if body == "earth" else "Mass and size from NASA kernels",
                     "Normal weight" if body == "earth" else f"Everything weighs {ratio * 100:.0f}% of what it does on Earth"))

        spin = gravity.spin_speed(c, lat, height)
        add(Quantity("spin_boost", "Launch head start", spin, "m/s", "calculated", "Rotation rate from NASA kernels",
                     f"Launching {'east' if c['spin_rate'] > 0 else 'west'} from here adds {spin:,.0f} m/s" if spin >= 1
                     else "The ground's turning gives no push here"))
        tilt = abs(lat)
        add(Quantity("min_inclination", "Orbits", tilt, "°", "calculated", "Geometry of the latitude",
                     "Any orbit can be reached directly" if tilt < 2 else
                     "Only orbits over the poles can be reached directly" if tilt > 88 else
                     f"Direct orbits from here are tilted at least {tilt:.0f}°"))

        def light() -> None:
            d = self.daylight(body, lat, lon, et)
            day = d["day_length"]
            ends = f" for another {duration(d['changes_in'])}" if "changes_in" in d else ""
            if d["share"] == 0:
                text = f"The Sun does not rise{ends}"
            elif d["share"] == 1:
                text = f"The Sun does not set{ends}"
            elif body == "earth":
                text = f"{d['sun_up'] / 3600:.1f} hours of sun today"
            else:
                text = f"Days last {duration(d['sun_up'])}, nights {duration(day - d['sun_up'])}"
            add(Quantity("daylight", "Daylight", d["sun_up"], "s", "calculated", "NASA ephemerides, level horizon", text,
                         conditions="hills around the site are not considered", valid_for="the day of this report"))
            add(Quantity("sun_height", "Sun", d["highest"], "°", "calculated", "NASA ephemerides",
                         f"Highest today: {d['highest']:.0f}° up" if d["highest"] > 0 else "Below the horizon all day"))
            strength = SUNLIGHT * (AU / d["distance"]) ** 2
            if not b.atmosphere:
                yearly = strength * d["mean_light"] * PANEL * 24 / 1000
                add(Quantity("solar_power", "Solar power", yearly, "kWh/m²/day", "calculated",
                             "Sunlight 1361 W/m² at Earth's distance, scaled by distance; flat panel, 20% efficient",
                             f"A square metre of flat panel gives {yearly:.2f} kWh every 24 hours, averaged over this day and night"))

        attempt(light)

        a = atmosphere.air(body, height)
        if a.pressure > 0:
            cls, src = atmosphere.ABOUT[body]
            share = a.pressure / 101325
            text = (f"{share * 100:.0f}% of sea-level pressure" if body == "earth" else
                    f"{share:.0f} times Earth's pressure" if share >= 1.95 else
                    f"{share * 100:.2g}% of Earth's pressure" if share < 0.95 else "About Earth's pressure")
            add(Quantity("pressure", "Air", a.pressure, "Pa", cls, src, text))
        elif b.atmosphere:
            add(Quantity("pressure", "Air", 0.0, "Pa", "approximated", "Too thin to matter to anything built here", "Almost none"))
        else:
            add(Quantity("pressure", "Air", 0.0, "Pa", "measured", "No atmosphere to speak of", "No air: no wind, no parachutes"))

        if full and body == "earth":
            attempt(lambda: self._weather(snap, lat, lon, a.pressure))
        elif body == "mars":
            add(Quantity("temperature", "Temperature", a.temperature - 273.15, "°C", *atmosphere.ABOUT["mars"],
                         f"Around {a.temperature - 273.15:.0f} °C on average"))
        elif body in ("venus", "titan"):
            add(Quantity("temperature", "Temperature", a.temperature - 273.15, "°C", *atmosphere.ABOUT[body],
                         f"{a.temperature - 273.15:.0f} °C, day and night"))
        elif not b.atmosphere:
            attempt(lambda: self._bare_temperature(snap, body, lat, lon, et))

        if full and body != "earth":
            def view() -> None:
                v = self.earth_view(body, lat, lon, et)
                add(Quantity("signal_delay", "Signals", v["distance"] / 299792458, "s", "calculated", "NASA ephemerides",
                             f"A message to Earth takes {duration(v['distance'] / 299792458)}"))
                if v["share"] < 0.98:
                    add(Quantity("earth_seen", "Earth", v["share"], "", "calculated", "NASA ephemerides, level horizon",
                                 "Earth never rises here" if v["share"] < 0.02 else f"Earth is in the sky {v['share'] * 100:.0f}% of the time"))
                else:
                    add(Quantity("earth_seen", "Earth", 1.0, "", "calculated", "NASA ephemerides, level horizon", "Earth is always in the sky"))
            attempt(view)
        return snap

    def _weather(self, snap: Snapshot, lat: float, lon: float, standard: float) -> None:
        w = self.climate.at(lat, lon)
        month = MONTHS[int(snap.time[5:7]) - 1]
        src = "NASA POWER, 2001–2020 averages"
        cell = "average over an area about 50 km wide"
        t, hi, lo = w.get("T2M", {}), w.get("T2M_MAX", {}), w.get("T2M_MIN", {})
        if month in t:
            year = [t[m] for m in MONTHS if m in t]
            snap.quantities.append(Quantity(
                "temperature", "Temperature", t[month], "°C", "calculated", src,
                f"{t[month]:.0f} °C this month; {min(year):.0f} to {max(year):.0f} °C over the year", conditions=cell))
        if "ANN" in hi and "ANN" in lo:
            snap.quantities.append(Quantity("temperature_extremes", "Extremes", [lo["ANN"], hi["ANN"]], "°C", "calculated", src,
                                            f"{lo['ANN']:.0f} to {hi['ANN']:.0f} °C are the usual extremes", conditions=cell))
        if month in (ws := w.get("WS10M", {})):
            snap.quantities.append(Quantity("wind", "Wind", ws[month], "m/s", "calculated", src,
                                            f"{ws[month] * 3.6:.0f} km/h on a usual day this month", conditions=cell))
        if month in (sun := w.get("ALLSKY_SFC_SW_DWN", {})):
            p = sun[month] * PANEL
            snap.quantities.append(Quantity(
                "solar_power", "Solar power", p, "kWh/m²/day", "calculated", src + "; flat panel, 20% efficient",
                f"A square metre of flat panel gives {p:.2f} kWh a day this month" if p >= 0.005 else "Solar panels give nothing this month", conditions=cell))
        if "ANN" in (rain := w.get("PRECTOTCORR", {})):
            y = rain["ANN"] * 365.25
            snap.quantities.append(Quantity("rain", "Rain and snow", y, "mm/year", "calculated", src,
                                            f"{y:,.0f} mm a year" + (", as dry as a desert" if y < 250 else ""), conditions=cell))

    def _bare_temperature(self, snap: Snapshot, body: str, lat: float, lon: float, et: float) -> None:
        """Airless ground in balance with sunlight. An estimate, and marked as one."""
        d = self.daylight(body, lat, lon, et)
        noon = SUNLIGHT * (AU / d["distance"]) ** 2 * 0.89 * max(0.0, math.sin(math.radians(d["highest"])))
        t = (noon / (0.95 * 5.670374e-8)) ** 0.25 if noon > 0 else 0.0
        if t > 40:
            snap.quantities.append(Quantity(
                "temperature", "Temperature", t - 273.15, "°C", "approximated",
                "Balance of sunlight and heat loss for dark bare ground", f"Sunlit ground reaches about {t - 273.15:.0f} °C",
                uncertainty="tens of degrees", conditions="around noon, away from shadows"))

    # -- what it means for a structure --------------------------------------------------
    def fitness(self, facts: dict[str, Any], slope: float | None, snap: Snapshot | None = None) -> list[dict[str, Any]]:
        """How one structure fares at one place, in a few plain lines."""
        out: list[dict[str, Any]] = []

        def say(level: str, text: str, label: str = "Calculated") -> None:
            out.append({"level": level, "text": text, "label": label})

        limit = facts.get("max_slope_deg")
        if limit and slope is not None:
            if slope > limit:
                say("bad", f"Too steep: the ground slopes {slope:.0f}° and this needs {limit:g}° or less")
            elif slope > limit * 0.6:
                say("warn", f"Sloping {slope:.1f}°, close to its limit of {limit:g}°")
            else:
                say("good", f"The ground is level enough ({slope:.1f}°)")
        if snap is None:
            return out
        g = snap.get("gravity")
        if g and facts.get("mass_kg"):
            say("info", f"Presses down like {facts['mass_kg'] * g.value / 9.80665 / 1000:,.1f} tonnes on Earth")
        power = snap.get("solar_power")
        if power and facts.get("panel_area_m2"):
            kwh = power.value * facts["panel_area_m2"]
            homes = kwh / 10
            say("good" if kwh > 1 else "warn", f"Gives about {kwh:,.0f} kWh a day" + (f", enough for {homes:,.0f} homes" if homes >= 2 else ""),
                power.label)
        if facts.get("needs_air") and (p := snap.get("pressure")) and p.value < 1000:
            say("bad", "There is not enough air here for this")
        if (cover := snap.get("cover")) and cover.value in ("sea", "lake"):
            say("bad", "This is open water", "Real")
        if cover and cover.value == "shelf":
            say("warn", "This is floating ice; it moves and can break away", "Real")
        return out


def body_check(astro: Astronomy, body: str) -> None:
    if not astro.body(body).solid:
        raise CortexaError(f"{astro.body(body).name} has no ground to stand on.")
