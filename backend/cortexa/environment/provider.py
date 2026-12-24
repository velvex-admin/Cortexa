"""One interface for the conditions of any place (D-20), and the site report built from it (D-49)."""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData, Unavailable
from cortexa.core.provenance import Quantity, Snapshot
from cortexa.data import catalogue
from cortexa.data.cover import WORDS, Cover
from cortexa.data.heights import Heights
from cortexa.environment import atmosphere, gravity, lunar, walls
from cortexa.environment.climate import MONTHS, Climate
from cortexa.environment.horizon import LEVEL, Horizon, Horizons
from cortexa.environment.martian import GROUND, RADIATION, SOIL, MarsClimate, Sol
from cortexa.environment.martian import SOURCE as MARS_AIR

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


SEASONS = ("spring", "summer", "autumn", "winter")


def compass(degrees: float) -> str:
    return ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")[round(degrees / 45) % 8]


def length(metres: float) -> str:
    return f"{metres:,.0f} m" if metres < 1000 else f"{metres / 1000:,.1f} km" if metres < 20000 else f"{metres / 1000:,.0f} km"


class Environment:
    def __init__(self, astro: Astronomy, heights: Heights, cover: Cover, climate: Climate, kept: Path) -> None:
        """`kept`: a folder where horizons that took a while to work out are remembered."""
        self.astro, self.heights, self.cover, self.climate = astro, heights, cover, climate
        self.horizons, self.mars, self.shadow = Horizons(kept, astro, heights), MarsClimate(), lunar.Shadow()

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

    def daylight(self, body: str, lat: float, lon: float, et: float, horizon: Horizon = LEVEL) -> dict[str, Any]:
        """The Sun through the day that contains this moment, over the true horizon where it is known, and when that next changes."""
        length = self.solar_day(body)
        distance = self.astro.distance_to_sun(body, et)
        disc = math.degrees(695700e3 / distance)
        lift = 0.567 if body == "earth" else 0.0  # Earth's air lifts the Sun a little at the horizon
        t = et + (np.arange(361) / 360 - 0.5) * length
        height, way = self.astro.track(body, lat, lon, t)
        seen = horizon.seen(height + lift, way, disc)
        # the Sun counts as up while any part of it shows
        up = float(np.mean(seen[:-1] > 0.002))
        light = float(np.mean((np.clip(np.sin(np.radians(height)), 0, None) * seen)[:-1]))
        out = {"day_length": length, "sun_up": up * length, "share": up, "highest": float(height.max()), "lowest": float(height.min()),
               "now": float(height[180]), "mean_light": light, "distance": distance, "height": height, "way": way, "seen": seen, "times": t}
        if up in (0.0, 1.0):  # polar night or midnight sun: how long until it ends?
            coarse = np.arange(1, 430) * max(DAY, length) * (1 if length < 5 * DAY else 0.05)
            hour = np.linspace(0, length, 13)[:-1]
            for ahead in coarse:
                h, w = self.astro.track(body, lat, lon, et + ahead + hour)
                s = horizon.seen(h + lift, w, disc) > 0.002
                if s.any() if up == 0 else not s.all():
                    out["changes_in"] = float(ahead)
                    break
        return out

    def earth_view(self, body: str, lat: float, lon: float, et: float, horizon: Horizon = LEVEL) -> dict[str, Any]:
        """How often Earth stands above the horizon, over whole days of this world, and how far away it is."""
        # on the Moon the Earth only sways, once a month; elsewhere it rises and sets with the day
        times = et + np.linspace(0, 27.32 * DAY if body == "moon" else 4 * self.solar_day(body), 192, endpoint=False)
        away = float(np.linalg.norm(self.astro.state("earth", et, body)[:3]))
        height, way = self.astro.track(body, lat, lon, times, "earth")
        seen = horizon.seen(height, way, max(0.05, math.degrees(6371e3 / away)))
        return {"share": float(np.mean(seen > 0.5)), "distance": away, "highest": float(height.max()), "lowest": float(height.min())}

    def summit(self, lat: float, lon: float) -> tuple[str, float] | None:
        """A surveyed summit at this very place."""
        for name, la, lo, h in catalogue.entry("earth-summits")["summits"]:
            if math.hypot(lat - la, (lon - lo) * math.cos(math.radians(la))) * 111195 < 120:
                return name, h
        return None

    # -- the report -----------------------------------------------------------------
    def report(self, body: str, lat: float, lon: float, et: float, *, full: bool = True, fine: bool = False) -> Snapshot:
        """`fine`: fetch the best terrain for the horizon if it is not on this computer yet, which can take some seconds."""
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
            height, src = g["height"], g["source"]["title"]
            bed = self.heights.sea_floor(lat, lon) if body == "earth" and self.cover.at(lat, lon) == "sea" else None
            if bed:
                snap.location["elevation"] = 0.0
                add(Quantity("depth", "Depth", -bed[0], "m", "interpolated", bed[2]["title"], f"The sea is {-bed[0]:,.0f} m deep",
                             uncertainty=f"averaged over about {bed[1] / 1000:.1f} km; narrow trenches are deeper"))
                return
            top = self.summit(lat, lon) if body == "earth" else None
            if top:
                height = top[1]
                add(Quantity("elevation", "Height", height, "m", "measured", "Surveyed height of the summit (Wikidata)", f"{height:,.0f} m, {top[0]}",
                             uncertainty=f"the terrain map shows {g['height']:,.0f} m here"))
            else:
                add(Quantity("elevation", "Height", height, "m", "interpolated", src, f"{height:,.0f} m", conditions=g["source"]["vertical"],
                             uncertainty=f"map detail here is about {g['spacing']:.0f} m" + ("; at the ten summits compared the map is 11 to 139 m too low"
                                                                                            if body == "earth" and height > 3000 else "")))
            snap.location["elevation"] = height
            s = g["slope"]
            word = "Level ground" if s < 1.5 else "Gentle slope" if s < 5 else "Sloping" if s < 12 else "Steep" if s < 25 else "Very steep"
            add(Quantity("slope", "Ground", s, "°", "interpolated", src, word if s < 1.5 else f"{word}, {s:.0f}°",
                         uncertainty=f"smoothed over about {g['spacing']:.0f} m; boulders and small pits are not on the map"))

        attempt(ground)

        if body == "earth" and (k := self.cover.at(lat, lon)):
            add(Quantity("cover", "Surface", k, "", "measured", "Natural Earth outlines (1:50 million)",
                         WORDS[k][0].upper() + WORDS[k][1:]))

        g = gravity.surface(body, c, lat, height)
        add(Quantity("gravity", "Gravity", g, "m/s²", "calculated",
                     "WGS 84 normal gravity" if body == "earth" else "Mass and size from NASA kernels",
                     f"{g:.2f} m/s²" + ("" if body == "earth" else f", {g / 9.80665 * 100:.0f} % of that on Earth"),
                     uncertainty="" if body == "earth" else "denser and lighter regions change it by up to 0.3 %"))

        spin = gravity.spin_speed(c, lat, height)
        add(Quantity("spin_boost", "Speed from rotation", spin, "m/s", "calculated", "Rotation rate from NASA kernels",
                     f"A launch to the {'east' if c['spin_rate'] > 0 else 'west'} starts with {spin:,.0f} m/s" if spin >= 1
                     else "The rotation gives a launch no speed here"))
        tilt = abs(lat)
        add(Quantity("min_inclination", "Orbits", tilt, "°", "calculated", "Geometry of the latitude",
                     "Every inclination can be reached directly" if tilt < 2 else
                     "Only polar orbits can be reached directly" if tilt > 88 else
                     f"Direct orbits from here are inclined by at least {tilt:.0f}°"))

        horizon = self.horizons.at(body, lat, lon, here=not fine) if self.horizons.known(body) else LEVEL
        if horizon is not LEVEL:
            snap.location["horizon"] = "fine" if horizon.complete else "coarse"
            i = int(horizon.angle.argmax())
            add(Quantity("horizon", "Horizon", horizon.angle.tolist(), "°", "calculated", horizon.source,
                         f"Rises to {horizon.angle[i]:.1f}° in the {compass(i * 360 / len(horizon.angle))}, {length(horizon.distance[i])} away"
                         if horizon.angle[i] > 0.5 else "Open to all sides",
                         uncertainty=f"from heights about {horizon.detail:.0f} m apart near the place" + ("" if horizon.complete else "; finer maps are not on this computer")))

        d: dict[str, Any] = {}

        def light() -> None:
            d.update(self.daylight(body, lat, lon, et, horizon))
            day = d["day_length"]
            ends = f" for another {duration(d['changes_in'])}" if "changes_in" in d else ""
            dark = body == "moon" and self.shadow.at(lat, lon)
            if dark:
                text = "Permanent shadow: the Sun never reaches this ground"
            elif d["share"] == 0:
                text = f"The Sun does not rise{ends}" if d["highest"] < 0 else f"The Sun stays behind the hills{ends}"
            elif d["share"] == 1:
                text = f"The Sun does not set{ends}"
            elif body == "earth":
                text = f"{d['sun_up'] / 3600:.1f} hours of sun on this day"
            else:
                text = f"{duration(d['sun_up'])} of sun, {duration(day - d['sun_up'])} of night"
            known = horizon is not LEVEL
            add(Quantity("daylight", "Daylight", d["sun_up"], "s", "calculated",
                         "NASA's map of permanent shadow, 240 m (Mazarico and others 2011)" if dark else
                         "NASA ephemerides and the true horizon" if known else "NASA ephemerides, level horizon", text,
                         conditions="" if known else "hills around the place are not considered", valid_for="the day of this report"))
            add(Quantity("sun_height", "Sun", d["highest"], "°", "calculated", "NASA ephemerides",
                         f"Highest on this day: {d['highest']:.1f}° above a level horizon" if d["highest"] > 0 else "Below level all day"))
            if known:  # the skyline with the path of the Sun, and of the Earth where it can be seen
                track = {"rise": [round(float(a), 2) for a in horizon.angle],
                         "sun": [[round(float(w), 1), round(float(h), 2)] for w, h in zip(d["way"][::4], d["height"][::4], strict=True)]}
                if body == "moon":
                    h, w = self.astro.track(body, lat, lon, d["times"][::4], "earth")
                    track["earth"] = [[round(float(b), 1), round(float(a), 2)] for a, b in zip(h, w, strict=True)]
                q = snap.get("horizon")
                assert q
                q.series = track

        attempt(light)

        if body == "mars":
            attempt(lambda: self._mars(snap, lat, lon, height, et, horizon))
        elif body == "earth":
            a = atmosphere.air(body, height)
            cls, src = atmosphere.ABOUT[body]
            add(Quantity("pressure", "Air pressure", a.pressure, "Pa", cls, src, f"{a.pressure / 100:,.0f} hPa, {a.pressure / 101325 * 100:.0f} % of that at sea level"))
            if full:
                attempt(lambda: self._weather(snap, lat, lon, height))
        else:
            add(Quantity("pressure", "Air", 0.0, "Pa", "measured", "No atmosphere to speak of", "None: no wind, no parachutes, no sound"))
            if d:
                attempt(lambda: self._airless(snap, body, lat, lon, height, d, horizon))

        if full and body != "earth":
            def view() -> None:
                v = self.earth_view(body, lat, lon, et, horizon)
                add(Quantity("signal_delay", "Signal delay", v["distance"] / 299792458, "s", "calculated", "NASA ephemerides",
                             f"A radio signal takes {duration(v['distance'] / 299792458)} to Earth"))
                src = "NASA ephemerides and the true horizon" if horizon is not LEVEL else "NASA ephemerides, level horizon"
                add(Quantity("earth_seen", "Earth", v["share"], "", "calculated", src,
                             "Earth never rises here: radio needs a relay" if v["share"] < 0.02 else
                             "Earth is always in view" if v["share"] > 0.98 else f"Earth is in view {v['share'] * 100:.0f} % of the time"))
            attempt(view)
        return snap

    # -- Mars ------------------------------------------------------------------------------------------------------
    def sol(self, lat: float, lon: float, height: float, et: float, horizon: Horizon = LEVEL, **options: Any) -> Sol:
        """One Martian day at a place, in the season of a moment or in one that is named (`ls`)."""
        ls = options.pop("ls", None)
        return self.mars.sol(lat, lon, height, self.astro.season("mars", et) if ls is None else ls,
                             seen=None if horizon is LEVEL else lambda h, w: horizon.seen(h, w, 0.175), **options)

    def _mars(self, snap: Snapshot, lat: float, lon: float, height: float, et: float, horizon: Horizon) -> None:
        s = self.sol(lat, lon, height, et, horizon)
        _, under = self.astro.sub_solar("mars", et)
        hour = (12 + (lon - under) / 15) % 24
        add, c = snap.quantities.append, 273.15

        def course(unit: str, **what: np.ndarray) -> dict[str, Any]:
            return {"hours": [*s.hour[::2].tolist(), 24.0], "now": hour, "unit": unit,
                    "courses": [{"name": k.replace("_", " ").capitalize(), "y": [round(float(v), 3) for v in (*y[::2], y[0])]} for k, y in what.items()]}

        heat = course("°C", ground=s.ground - c, air=s.air - c)
        season = f"solar longitude {s.ls:.0f}°, {SEASONS[int(s.ls // 90) % 4]} in the north"
        p = s.at("pressure", hour)
        add(Quantity("pressure", "Air pressure", p, "Pa", "calculated", MARS_AIR, f"{p:,.0f} Pa, {p / 101325 * 100:.1f} % of that on Earth", conditions=season,
                     uncertainty="within 7 % of what Curiosity measured in every season" if s.moved < 4000 else
                     f"the height differs by {s.moved / 1000:.0f} km from the average of the area, so the error may reach 25 %",
                     series=course("Pa", pressure=s.pressure)))
        add(Quantity("temperature", "Air temperature", s.at("air", hour) - c, "°C", "calculated", MARS_AIR,
                     f"{s.at('air', hour) - c:.0f} °C now; {s.air.min() - c:.0f} to {s.air.max() - c:.0f} °C over the day",
                     conditions=season + "; about 1.6 m above the ground", uncertainty="5 to 13 °C where landers measured it", series=heat))
        add(Quantity("ground_temperature", "Ground temperature", s.at("ground", hour) - c, "°C", "calculated", GROUND,
                     f"{s.at('ground', hour) - c:.0f} °C now; {s.ground.min() - c:.0f} to {s.ground.max() - c:.0f} °C over the day" + (", with frost of carbon dioxide" if s.frost else ""),
                     conditions=season, uncertainty="at Curiosity 2 °C at night and 7 °C by day (typical error over a year)", series=heat))
        add(Quantity("density", "Air density", s.at("pressure", hour) / (191.8 * s.at("air", hour)), "kg/m³", "calculated", MARS_AIR,
                     f"{s.at('pressure', hour) / (191.8 * s.at('air', hour)) * 1000:.0f} g/m³"))
        add(Quantity("wind", "Wind", float(s.wind.mean()), "m/s", "calculated", MARS_AIR, f"{s.wind.mean():.0f} m/s on average, {s.gust:.0f} m/s at times",
                     conditions="about 5 m above the ground, averaged over 300 km", uncertainty="hills and craters make their own winds, which are not included", series=course("m/s", wind=s.wind)))
        add(Quantity("dust", "Dust in the air", s.dust, "", "calculated", MARS_AIR, f"Optical depth {s.dust:.1f}: " +
                     ("clear" if s.dust < 0.4 else "hazy" if s.dust < 1 else "thick haze" if s.dust < 2 else "storm"), conditions=season))
        energy = float(s.light.mean()) * 88775.244 / 3.6e6
        add(Quantity("sunlight", "Sunlight", energy, "kWh/m²/sol", "calculated", "Two-stream calculation through the dust", f"{energy:.1f} kWh on each level square metre a sol",
                     uncertainty=f"{3 if s.dust < 0.7 else 10 if s.dust < 2 else 25} % less with the dust properties that were assumed before 2009",
                     series=course("W/m²", all_light=s.light, straight_from_the_Sun=s.beam * np.clip(np.sin(np.radians(s.sun)), 0, None))))
        add(Quantity("solar_power", "Solar power", energy * PANEL * DAY / 88775.244, "kWh/m²/day", "calculated", "Two-stream calculation through the dust; clean flat panel, 20 % efficient",
                     f"A clean square metre of flat panel gives {energy * PANEL:.2f} kWh a sol", uncertainty="dust that settles takes away about 0.2 % more each sol"))
        self._radiation(snap, RADIATION["dose_equivalent_msv_day"], "mSv/day", f"{RADIATION['dose_equivalent_msv_day']:.2f} mSv a day in the open", RADIATION["source"],
                        f"± {RADIATION['dose_equivalent_plus_minus']} mSv a day. {RADIATION['note']}")
        add(Quantity("soil", "Soil", [*SOIL["friction_deg"], *SOIL["cohesion_kpa"]], "", "inferred", SOIL["source"],
                     f"Friction angle {SOIL['friction_deg'][0]} to {SOIL['friction_deg'][1]}°, cohesion {SOIL['cohesion_kpa'][0]} to {SOIL['cohesion_kpa'][1]} kPa",
                     conditions=f"typical loose soil elsewhere on Mars; thermal inertia here {s.inertia:.0f} (" + ("dust" if s.inertia < 100 else "sand" if s.inertia < 300 else "crusted soil with rocks" if s.inertia < 600 else "much bare rock") + ")"))

    # -- the Moon, Phobos and Deimos ---------------------------------------------------------------------------------
    def _airless(self, snap: Snapshot, body: str, lat: float, lon: float, height: float, d: dict[str, Any], horizon: Horizon) -> None:
        add, au, c = snap.quantities.append, d["distance"] / AU, 273.15
        power = SUNLIGHT / au**2 * PANEL * 24 / 1000
        flat, turning = power * d["mean_light"], power * float(np.mean(d["seen"][:-1]))
        add(Quantity("solar_power", "Solar power", flat, "kWh/m²/day", "calculated", "Sunlight 1361 W/m² at Earth's distance; panel 20 % efficient",
                     f"A square metre gives {flat:.2f} kWh every 24 hours lying flat, {turning:.2f} kWh turned to the Sun" if turning > 0.005 else "Solar panels give nothing here",
                     conditions="averaged over this day and night"))
        if body == "moon":
            g = self.moon_ground(lat, lon, d, horizon)
            t = g["surface"]
            add(Quantity("ground_temperature", "Ground temperature", t[180] - c, "°C", "calculated", g["source"],
                         f"{t[180] - c:.0f} °C now; {t.min() - c:.0f} to {t.max() - c:.0f} °C over one lunar day", conditions=g["conditions"], uncertainty=g["uncertainty"],
                         series={"hours": [round(i * d["day_length"] / 360 / 3600, 2) for i in range(0, 361, 5)], "now": d["day_length"] / 7200, "unit": "°C",
                                 "courses": [{"name": "Ground", "y": [round(float(t[i % 360]) - c, 1) for i in range(0, 361, 5)]}]}))
            add(Quantity("deep_temperature", "Below the surface", g["deep"] - c, "°C", "calculated", g["source"], f"{g['deep'] - c:.0f} °C all the time one metre down"))
            r = lunar.RADIATION
            self._radiation(snap, r["dose_equivalent_usv_h"] * 24 / 1000, "mSv/day", f"{r['dose_equivalent_usv_h'] * 24 / 1000:.1f} mSv a day in the open", r["source"],
                            f"± {r['plus_minus'] * 24 / 1000:.1f} mSv a day. {r['note']}")
            hits = lunar.meteoroids(1e-6) * 365.25 * DAY
            add(Quantity("meteoroids", "Meteoroids", hits, "1/m²/year", "calculated", "Grün and others 1985, flux near Earth",
                         f"{hits:.1f} hits a year on each square metre by grains over a millionth of a gram", uncertainty="a factor of two to three"))
            top, below = lunar.SOIL["layers"][0]["average"], lunar.SOIL["layers"][2]["average"]
            add(Quantity("soil", "Soil", [*top, *below], "", "inferred", lunar.SOIL["source"],
                         f"Friction angle {top[1]}° and cohesion {top[0]} kPa in the top 15 cm; {below[1]}° and {below[0]:.0f} kPa from 30 to 60 cm",
                         conditions="average of the Apollo and Lunokhod places; inside permanent shadow nothing has been measured", uncertainty="weaker on crater rims and slopes"))
        else:
            noon = SUNLIGHT / au**2 * 0.93 * max(0.0, math.sin(math.radians(d["highest"])))
            if noon > 5:
                t = (noon / (0.95 * 5.670374e-8)) ** 0.25
                add(Quantity("ground_temperature", "Ground temperature", t - c, "°C", "approximated", "Balance of sunlight and heat loss for dark bare ground",
                             f"Ground in the sun reaches about {t - c:.0f} °C", uncertainty="tens of degrees", conditions="around noon, away from shadows"))

    def moon_ground(self, lat: float, lon: float, d: dict[str, Any], horizon: Horizon) -> dict[str, Any]:
        """Temperature of the ground through one lunar day; index 180 is the moment asked for. Shadow is warmed by the walls around it."""
        au = d["distance"] / AU
        taken = lunar.sunlight(d["height"][:-1], d["seen"][:-1], au)
        source, conditions, uncertainty = lunar.SOURCE, "bare soil, level ground, in this season", "8 °C against the averages of the Diviner instrument"
        if d["share"] < 0.1 and horizon.angle.mean() > 1:
            half = walls.width(horizon)
            land = walls.grid(self.heights, "moon", lat, lon, lunar.RADIUS, half, here=not horizon.complete)
            h, w = np.radians(d["height"][:-1:10]), np.radians(d["way"][:-1:10])
            way = np.stack([np.cos(h) * np.sin(w), np.cos(h) * np.cos(w), np.sin(h)], axis=1)
            from_walls = walls.warmth(land, half, way, SUNLIGHT / au**2 * 0.95)
            taken = taken + 0.94 * np.interp(np.arange(360), np.arange(0, 361, 10), np.r_[from_walls, from_walls[0]])
            source += "; light and heat from the walls around the shadow"
            conditions, uncertainty = "ground in shadow, in this season", "about 15 °C"
        elif d["highest"] < 8:
            uncertainty = "about 20 °C: the Sun only grazes this ground, so each slope and stone is warmer or colder than the level"
        g = lunar.temperatures(np.maximum(taken, 0.0))
        return {"surface": g.surface, "deep": float(g.temperature[:, int(np.searchsorted(g.depth, 1.0))].mean()) if g.depth[-1] >= 1 else float(g.temperature[:, -1].mean()),
                "source": source, "conditions": conditions, "uncertainty": uncertainty}

    @staticmethod
    def _radiation(snap: Snapshot, value: float, unit: str, text: str, source: str, note: str) -> None:
        snap.quantities.append(Quantity("radiation", "Radiation", value, unit, "inferred", source, text, uncertainty=note, conditions="measured at one other place on this world"))

    def _weather(self, snap: Snapshot, lat: float, lon: float, height: float) -> None:
        w = self.climate.at(lat, lon)
        month = MONTHS[int(snap.time[5:7]) - 1]
        src = "NASA POWER, 2001–2020 averages"
        cell = "average over an area about 50 km wide"
        field = w.get("height")
        rise = height - field if isinstance(field, (int, float)) and snap.get("depth") is None else 0.0
        shift = -0.0065 * rise if abs(rise) > 50 else 0.0  # air cools by 6.5 °C for each kilometre of height
        if shift:
            src += f", moved from {field:,.0f} m to {height:,.0f} m at 6.5 °C per km"
        t, hi, lo = w.get("T2M", {}), w.get("T2M_MAX", {}), w.get("T2M_MIN", {})
        if month in t:
            year = [t[m] + shift for m in MONTHS if m in t]
            snap.quantities.append(Quantity(
                "temperature", "Temperature", t[month] + shift, "°C", "calculated", src,
                f"{t[month] + shift:.0f} °C this month; {min(year):.0f} to {max(year):.0f} °C over the year", conditions=cell))
        if "ANN" in hi and "ANN" in lo:
            snap.quantities.append(Quantity("temperature_extremes", "Extremes", [lo["ANN"] + shift, hi["ANN"] + shift], "°C", "calculated", src,
                                            f"{lo['ANN'] + shift:.0f} to {hi['ANN'] + shift:.0f} °C are the usual extremes", conditions=cell))
        if month in (ws := w.get("WS10M", {})):
            high = rise > 500
            snap.quantities.append(Quantity("wind", "Wind", ws[month], "m/s", "approximated" if high else "calculated", src.split(", moved")[0],
                                            f"{ws[month]:.0f} m/s on a usual day this month" + (" in the country around; much stronger up here" if high else ""), conditions=cell))
        if month in (sun := w.get("ALLSKY_SFC_SW_DWN", {})):
            p = sun[month] * PANEL
            snap.quantities.append(Quantity(
                "solar_power", "Solar power", p, "kWh/m²/day", "calculated", src.split(", moved")[0] + "; flat panel, 20 % efficient",
                f"A square metre of flat panel gives {p:.2f} kWh a day this month" if p >= 0.005 else "Solar panels give nothing this month", conditions=cell))
        if "ANN" in (rain := w.get("PRECTOTCORR", {})):
            y = rain["ANN"] * 365.25
            snap.quantities.append(Quantity("rain", "Rain and snow", y, "mm/year", "calculated", src.split(", moved")[0],
                                            f"{y:,.0f} mm a year" + (", as dry as a desert" if y < 250 else ""), conditions=cell))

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
            say("info", f"Weighs {facts['mass_kg'] * g.value / 1000:,.1f} kN here")
        power = snap.get("solar_power")
        if power and facts.get("panel_area_m2"):
            kwh = power.value * facts["panel_area_m2"]
            say("good" if kwh > 1 else "warn", f"Gives about {kwh:,.0f} kWh a day", power.label)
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
