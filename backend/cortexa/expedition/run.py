"""Calculates an expedition: as it is planned, and as it goes when everything is a little different from the drawing (D-128)."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil, inf, isfinite, sqrt
from typing import Any

from cortexa.expedition import entry, people, travel
from cortexa.flight.aboard import CARBON, CAREER, FOOD, OXYGEN, STORM, WATER
from cortexa.flight.ascent import Goal, Pad, climb
from cortexa.flight.vehicle import Stage, Vehicle
from cortexa.operating.upkeep import spares
from cortexa.proving.verdict import Check, amount

LIGHT, DAY = 299792458.0, 86400.0
# NASA's three craft for 20 t: mass on entry, ballistic coefficient, lift, empty share, share of the drag that is left behind the plume, more drag across the stream
SHAPES: dict[str, tuple[Any, ...]] = {"inflatable": (49000.0, 155.0, 0.15, 0.437, 0.0, 1.0), "wings": (61800.0, 380.0, 0.55, 0.484, entry.ACROSS, entry.BROAD), "capsule": (63000.0, 500.0, 0.30, 0.40, 0.0, 1.0)}
OXYGEN_SHARE = 25.0 / 32.9  # of the propellant for the way up, as in NASA's vehicle
DIRECT = 12.9e3  # m/s: the fastest that a capsule has come home (Stardust, 2006)
QUIET = 3.0  # degrees from the Sun: closer than this nobody can talk
SUPPER = 1.15  # packing of the stores
FAST = 60.0  # days from which the weightless months count for a crew that lands


@dataclass(frozen=True, slots=True)
class Nature:
    """What nobody knows before: 1 is as drawn."""

    air: float = 1.0  # density on the day of the landing
    push: float = 1.0  # specific impulse of every engine
    dry: float = 1.0  # empty masses
    plant: float = 1.0  # output of the plant
    eats: float = 1.0  # stores used
    bones: float = 1.0
    storm: bool = False  # dust over the whole planet when they land


AS_DRAWN = Nature()


def ship(v: dict[str, Any], sky: travel.Skies, n: Nature) -> dict[str, Any]:
    """The ship from the end backwards: what it weighs before each burn, and what burns."""
    d0, d1 = v["wait"], v["wait"] + v["go"] + v["stay"]
    past = v.get("past", "no")
    there = (sky.past if past == "out" else sky.leg)("earth", "mars", d0, v["go"])
    home = (sky.past if past == "home" else sky.leg)("mars", "earth", d1, v["back"])
    out: dict[str, Any] = {"why": ""}
    if there is None or home is None:
        return out | {"why": "No orbit joins the two planets in this time."}
    if past != "no" and v["drive"] == "hybrid":
        return out | {"why": "The way past Venus is calculated only for engines that push hard. Choose another drive, or do not go past Venus."}
    if past != "no":
        x = home if past == "home" else there
        out["venus"] = {"day": (d1 if past == "home" else d0) + x.past, "height": x.height, "burn": x.burn}
    orbit, around = travel.mars_orbit(v["orbit"]), travel.ORBITS[v["begins"]]
    high = travel.ORBITS["high"]
    each = (OXYGEN * (1 - v["oxygen_back"] / 100) + WATER * (1 - v["water_back"] / 100) + FOOD) * SUPPER * n.eats
    above = v["crew"] - v["down"]
    more = 1 + v["food_more"] / 100 if n is AS_DRAWN else 1.0
    stores = {"go": each * v["crew"] * v["go"] * more, "stay": each * max(above, 0.0) * v["stay"] * more, "back": each * v["crew"] * v["back"] * more}
    whole = v["go"] + v["stay"] + v["back"]
    parts = spares(whole, v["sure"] / 100)[0]
    dead = (v["house"] * 1000) * n.dry + parts + v["capsule"] * 1000
    isp, tanks = v["isp"] * n.push, v["tanks"] / 100 * n.dry
    burns, m = [], dead
    electric = v["drive"] == "hybrid"

    def burn(name: str, speed: float) -> bool:
        nonlocal m
        a, p = travel.before(m, speed, isp, tanks)
        if not isfinite(a):
            return False
        burns.append({"name": name, "speed": speed, "propellant": p, "before": a, "isp": isp})
        m = a
        return True

    def glide(name: str, a: str, b: str, day: float, days: float) -> str:
        """The long way under electric engines."""
        nonlocal m
        speed = travel.slow(sky, a, b, day, days)
        if speed is None:
            return "The path under little thrust could not be calculated for this time."
        c = v["electric_isp"] * travel.G0 * n.push
        x = 1 - 2.718281828 ** (-speed / c)
        gone = m / (1 - x * 1.08) - m if x * 1.08 < 0.98 else inf
        p = gone / 1.08  # tanks for xenon weigh about eight hundredths of it
        takes = p * c * c / (2 * v["electric_share"] / 100 * v["megawatt"] * 1e6) / DAY
        burns.append({"name": name, "speed": speed, "propellant": p, "before": m + gone, "isp": v["electric_isp"], "days": takes, "of": days})
        m += gone
        return "" if isfinite(m) else "The electric engines would need more propellant than any ship can carry."

    if electric:
        dead += v["megawatt"] * 1000 * v["kg_kw"]
        m = dead
        if v["ends"] == "orbit" and not burn("Into the orbit round the Earth", travel.leave("earth", high, 0.0)):
            return out | {"why": "The drive cannot do it."}
        why = glide("Home between the planets", "mars", "earth", d1, v["back"])
        if why:
            return out | {"why": why}
        m += stores["back"]
        ok = burn("Leaves Mars", travel.leave("mars", orbit, 0.0))
        m += stores["stay"]
        ok = ok and burn("Into the orbit round Mars", travel.leave("mars", orbit, 0.0))
        why = glide("Out between the planets", "earth", "mars", d0, v["go"]) if ok else "The drive cannot do it."
        if why:
            return out | {"why": why}
        m += stores["go"]
        ok = burn("Leaves the Earth", travel.leave("earth", around, 0.0))
    else:
        ok = v["ends"] == "direct" or burn("Into the orbit round the Earth", travel.leave("earth", high, home.into))
        ok = ok and (home.burn < 1 or burn("Beside Venus", home.burn))
        m += stores["back"]
        ok = ok and burn("Leaves Mars", travel.leave("mars", orbit, home.out))
        m += stores["stay"]
        ok = ok and burn("Into the orbit round Mars", travel.leave("mars", orbit, there.into))
        ok = ok and (there.burn < 1 or burn("Beside Venus", there.burn))
        m += stores["go"]
        ok = ok and burn("Leaves the Earth", travel.leave("earth", around, there.out))
    if not ok or not isfinite(m):
        return out | {"why": "This drive cannot reach these speeds: its tanks and engines alone would weigh more than it can move.", "burns": burns[::-1]}
    comes = sqrt(home.into**2 + 2 * 3.986004418e14 / 6.5e6)
    return out | {"mass": m, "dead": dead, "stores": sum(stores.values()), "each": each, "spares": parts, "burns": burns[::-1], "propellant": sum(b["propellant"] for b in burns), "speed": sum(b["speed"] for b in burns), "home_speed": comes}


def landing(v: dict[str, Any], air: entry.Air, n: Nature, mass: float | None = None, angle: float | None = None) -> dict[str, Any]:
    """One lander. Its mass follows from its payload, its empty weight and what it burns."""
    m0, ballistic, lift, empty, keeps, broad = SHAPES[v["shape"]]
    payload = v["payload"] * 1000
    low = travel.stretched("mars", 50e3, travel.CHAIN[v["orbit"]] * travel.SOL)
    g = 4.282837362e13
    r = entry.RADIUS + entry.TOP
    speed = sqrt(2 * g / r - 2 * g / (low[0] + low[1]))

    def craft(m: float) -> entry.Craft:
        return entry.Craft(m, ballistic * (m / m0) / v["wide"] ** 2, lift, v["thrust"] * 1000, v["landing_isp"] * n.push, keeps, broad=broad)
    if mass is None:
        m, f, at = payload / (1 - empty - 0.16), entry.Fall(False), -11.0
        for _ in range(5):
            f, at = entry.arrive(craft(m), air, speed, v["lat"], v["most_g"], (-9.0, -10.5, -12.0, -13.5, -15.5))
            if not f.ok:
                break
            tank = f.propellant * (1 + v["land_more"] / 100)
            new = payload + empty * m + tank
            if abs(new - m) < 0.004 * m:
                break
            m = new
        tank = f.propellant * (1 + v["land_more"] / 100)
    else:
        m, at, tank = mass, angle, 0.0
        f = entry.steered(craft(m), air, *entry.relative(speed, at, v["lat"]), most_g=99.0)
    return {"ok": f.ok, "why": f.why, "mass": m, "angle": at, "speed": speed, "ballistic": craft(m).ballistic, "burnt": f.propellant, "tank": tank, "peak_g": f.peak_g, "start": f.start, "seconds": f.seconds, "way": f.rows}


def ascent(v: dict[str, Any], n: Nature, ground: float, propellant: float | None = None) -> dict[str, Any]:
    """The way up. Without a given propellant the least one that leaves the wanted speed over."""
    cabin = v["cabin"] * 1000 * n.dry + v["cargo"] + 200.0 * v["down"]
    pad = Pad("mars", v["lat"], v["lon"], ground)
    top = travel.mars_orbit(v["orbit"])[1] - 3396190.0

    def tries(p: float) -> Any:
        dry, share = p * v["up_dry"] / 100 * n.dry, 0.74
        a = Stage("First stage", dry * share, p * share, v["up_thrust"] * 1000, v["up_isp"] * n.push, throttle=0.2, engines=3)
        b = Stage("Second stage", dry * (1 - share), p * (1 - share), v["up_thrust"] * 1000 / 3, v["up_isp"] * n.push, throttle=0.2)
        return climb(Vehicle("Ascent vehicle", (a, b), cabin, 5.0, most_g=5.0), pad, Goal(100e3, None, apoapsis=top))
    if propellant is not None:
        c = tries(propellant)
        return {"ok": bool(c.ok), "why": c.why, "margin": c.margin_ms if c.ok else -1.0, "propellant": propellant}
    # the most that these engines can still lift, and from there down to the least that suffices
    most = (v["up_thrust"] * 1000 / (3.71 * 1.15) - cabin) / (1 + v["up_dry"] / 100)
    if most <= cabin * 0.5:
        return {"ok": False, "why": "Its engines cannot lift even the cabin.", "margin": -1.0, "propellant": inf, "mass": inf}
    # too little propellant does not suffice, too much weighs the engines down: the least that suffices is sought from below
    best, good, below, seen = None, inf, 0.0, None
    for f in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        c = tries(most * f)
        if c.ok and (seen is None or c.margin_ms > seen):
            seen = c.margin_ms
        if c.ok and c.margin_ms >= v["up_spare"]:
            best, good = c, most * f
            break
        below = most * f
    if best is None:
        return {"ok": False, "why": ("With any amount of propellant that its engines can lift, " + (f"at most {amount(seen)} m/s are left; {v['up_spare']:g} are wanted." if seen is not None else "it does not reach the orbit.") + " More thrust or lighter stages would help."), "margin": -1.0, "propellant": inf, "mass": inf}
    for _ in range(4):
        q = (below + good) / 2
        c = tries(q)
        if c.ok and c.margin_ms >= v["up_spare"]:
            good, best = q, c
        else:
            below = q
    high = good
    return {"ok": True, "why": "", "margin": best.margin_ms, "propellant": high, "mass": cabin + high * (1 + v["up_dry"] / 100), "empty": cabin + high * v["up_dry"] / 100}


def goods(v: dict[str, Any], up: dict[str, Any]) -> list[tuple[str, float]]:
    """What must stand on the ground, in kg."""
    each = (OXYGEN * (1 - v["oxygen_back"] / 100) + WATER * (1 - v["water_back"] / 100) + FOOD) * SUPPER * (1 + v["food_more"] / 100)
    oxygen = up["propellant"] * OXYGEN_SHARE
    return [("Ascent vehicle" + (", its methane aboard" if v["makes"] == "oxygen" else ", fuelled"), up["empty"] + up["propellant"] - (oxygen if v["makes"] == "oxygen" else 0.0)), ("House, rover and tools", v["home"] * 1000), ("Power station", v["kw"] * v["kw_kg"]),
            ("Food, water and air", each * v["down"] * v["stay"]), ("Spare parts", spares(v["stay"], v["sure"] / 100)[0])]


def made(v: dict[str, Any], n: Nature) -> float:
    """kg of oxygen that the plant makes before the crew sets out."""
    return v["kw"] * 24.66 * v["ahead"] / 1.0275 * v["runs"] / 100 / v["kwh_kg"] * n.plant


def calculate(v: dict[str, Any], sky: travel.Skies, ground: float, ls: float, tell: Any = lambda *_: None) -> dict[str, Any]:
    """The expedition as it is planned."""
    checks: list[Check] = []
    tell(0.05, "The ways between the planets")
    s = ship(v, sky, AS_DRAWN)
    whole, land_day = v["go"] + v["stay"] + v["back"], v["wait"] + v["go"]
    if s["why"]:
        checks.append(Check("ship", "The ship", False, s["why"], -1.0))
    else:
        filled = s["mass"] + s["propellant"] * v["ship_more"] / 100
        n = ceil(filled / 1000 / v["lift"])
        s |= {"filled": filled, "launches": n}
        checks.append(Check("ship", "The ship", n <= v["launches"], f"It weighs {amount(filled / 1000)} t before it leaves, {amount(s['propellant'] * (1 + v['ship_more'] / 100) / 1000)} t of it propellant, and changes its speed by {amount(s['speed'] / 1000)} km/s in all. That takes {n} launches; you allow {v['launches']:g}.", v["launches"] / n - 1))
        for b in s["burns"]:
            if b.get("days"):
                checks.append(Check(f"slow-{b['name'][:3].lower()}", b["name"], b["days"] <= b["of"], f"The electric engines must push for {amount(b['days'])} days; {b['of']:g} are there.", b["of"] / b["days"] - 1))
        if v["ends"] == "direct":
            checks.append(Check("home", "Into the air of the Earth", s["home_speed"] <= DIRECT, f"The capsule comes with {amount(s['home_speed'] / 1000)} km/s. The fastest that ever came home had 12.9, and nobody was in it.", DIRECT / s["home_speed"] - 1))
    tell(0.25, "The landing")
    air = entry.Air(v["lat"], v["lon"], ground, ls, 14.0)
    l = landing(v, air, AS_DRAWN)
    if l["ok"]:
        checks.append(Check("landing", "The landing", True, f"The lander weighs {amount(l['mass'] / 1000)} t when it meets the air at {amount(l['speed'] / 1000)} km/s. Its engines start at {l['start']['mach']:.1f} times the speed of sound, {amount(l['start']['height'] / 1000)} km up, and burn {amount(l['burnt'] / 1000)} t. It carries {amount(l['tank'] / 1000)}.", None))
        checks.append(Check("load", "Load on the crew", l["peak_g"] <= v["most_g"], f"{l['peak_g']:.1f} times their weight on the Earth, after {v['go']:g} days without weight.", v["most_g"] / l["peak_g"] - 1))
    else:
        checks.append(Check("landing", "The landing", False, l["why"], -1.0))
    tell(0.55, "The way up")
    up = ascent(v, AS_DRAWN, ground)
    needs: list[tuple[str, float]] = []
    if up["ok"]:
        checks.append(Check("climb", "Up again", True, f"The vehicle weighs {amount(up['mass'] / 1000)} t at lift-off, {amount(up['propellant'] / 1000)} t of it propellant. It reaches its orbit with {amount(up['margin'])} m/s left.", None))
        needs = goods(v, up)
        have, need = v["landers"] * v["payload"] * 1000, sum(k for _, k in needs)
        checks.append(Check("goods", "What must stand on the ground", have >= need, f"{amount(need / 1000)} t are needed and {amount(have / 1000)} t can be landed.", have / need - 1))
        checks.append(Check("largest", "The heaviest single piece", needs[0][1] <= v["payload"] * 1000, f"The ascent vehicle weighs {amount(needs[0][1] / 1000)} t when it lands; one lander carries {v['payload']:g} t.", v["payload"] * 1000 / needs[0][1] - 1))
        if v["makes"] == "oxygen":
            get, want = made(v, AS_DRAWN), up["propellant"] * OXYGEN_SHARE
            checks.append(Check("oxygen", "Oxygen for the way up", get >= want, f"{amount(want / 1000)} t are needed and {amount(get / 1000)} t are made in {v['ahead']:g} days with {v['kw']:g} kW. Only then does the crew leave the Earth.", get / want - 1))
    else:
        checks.append(Check("climb", "Up again", False, up["why"], -1.0))
    checks.append(Check("power", "Electricity for the house", v["kw"] >= v["live_kw"], f"{v['kw']:g} kW stand there; the house needs {v['live_kw']:g}.", v["kw"] / max(v["live_kw"], 1e-6) - 1))
    tell(0.9, "The people")
    left = people.cover(v.get("cover", 0.0), v.get("outside", 3.0))
    gets, low = people.dose(v["wait"], v["go"], v["stay"], v["back"], left), [people.dose(v["wait"], v["go"], v["stay"], v["back"], left, q) for q in (0.0, 1.0)]
    checks.append(Check("dose", "Radiation", gets <= v["dose"], f"{amount(gets)} mSv for each, if the Sun keeps its usual round of eleven years; {amount(low[0])} if it were most active all the time, {amount(low[1])} if it were quiet. NASA allows {CAREER:g} in a whole career"
                        + (". This plan keeps that" if gets <= CAREER else "") + f". You allow {v['dose']:g}. A great outburst of the Sun would add {STORM[0]} to {STORM[1]}.", v["dose"] / gets - 1, None, "radiation-career"))
    bones = [(v["go"]) / 30.44 * x for x in people.BONES], [(v["go"] + v["back"]) / 30.44 * x for x in people.BONES]
    checks.append(Check("bones", "Bones", None, f"They lose {bones[0][0]:.0f} to {bones[0][1]:.0f} % of the density of hip and spine before they land, {bones[1][0]:.0f} to {bones[1][1]:.0f} % on both ways. What the weight of Mars does to them in between, nobody knows."))
    ill = people.illness(v["crew"], whole)
    checks.append(Check("illness", "Illness", None, f"About {ill[0]:.0f} complaints of all kinds. With a chance of {people.chance(ill[1]) * 100:.0f} % somebody falls so ill that a crew of the space station would fly home; here nobody can. {people.chance(ill[2]) * 100:.1f} % for a death."))
    far = [sky.apart(v["wait"] + x * whole / 200) for x in range(201)]
    quiet = sum(1 for _, a in far if a < QUIET) * whole / 200
    checks.append(Check("talk", "Talking", None, f"A question and its answer take up to {max(f for f, _ in far) * 2 / LIGHT / 60:.0f} minutes. For {quiet:.0f} days the Sun stands between them and nobody is heard."))
    judged = [c for c in checks if c.passes is not None]
    bad = [c for c in judged if not c.passes]
    thin = min((c for c in judged if c.margin is not None), key=lambda c: c.margin)
    text = f"Does not hold: {bad[0].name}. {bad[0].text}" if bad else f"Holds. {whole:.0f} days away from the Earth. The smallest margin: {thin.name}, {thin.margin * 100:.0f} %."
    return {"outcome": "exceeds_limit" if bad else "within_limits", "summary": text, "checks": [vars_of(c) for c in checks], "ship": s, "landing": l, "ascent": up, "goods": needs, "dose": low, "gets": gets, "days": whole, "danger": ill,
            "far": {"days": [round(v["wait"] + x * whole / 200, 1) for x in range(201)], "minutes": [round(f / LIGHT / 60, 2) for f, _ in far]}, "steps": steps(v, s)}


def vars_of(c: Check) -> dict[str, Any]:
    return {k: getattr(c, k) for k in ("id", "name", "text", "hours", "rule", "idle")} | {"passes": None if c.passes is None else bool(c.passes), "margin": None if c.margin is None else float(c.margin)}


def steps(v: dict[str, Any], s: dict[str, Any]) -> list[dict[str, Any]]:
    d = v["wait"]
    venus = s.get("venus")
    first = max(d - v["ahead"] - 250, 0.0)
    out = [(first, "The landers with the cargo set out."), (d - v["ahead"], "The plant begins to make oxygen.") if v["makes"] == "oxygen" else None, (d, "The crew leaves the Earth."), (d + v["go"], f"They reach Mars. {v['down']:g} land."),
           (d + v["go"] + v["stay"], "They climb back to their ship and leave Mars."), (d + v["go"] + v["stay"] + v["back"], "They are home."),
           (venus["day"], f"They pass Venus {amount(venus['height'] / 1000)} km above it, and it bends their way.") if venus else None]
    return [{"day": round(x[0]), "text": x[1]} for x in sorted((x for x in out if x), key=lambda x: x[0])]


def send(v: dict[str, Any], planned: dict[str, Any], sky: travel.Skies, ground: float, ls: float, n: Nature, tell: Any = lambda *_: None) -> dict[str, Any]:
    """The expedition as it goes. What was loaded stays as planned; what is needed follows from the true values."""
    log, d, ended = [], v["wait"], ""
    say = lambda day, text, bad=False: log.append({"day": round(day), "text": text, "level": "bad" if bad else "info"})  # noqa: E731
    found: list[dict[str, Any]] = []

    def weigh(id: str, name: str, has: float, needs: float, unit: str, thought: float) -> bool:
        found.append({"id": id, "name": name, "has": has, "needs": needs, "thought": thought, "unit": unit, "holds": bool(has >= needs)})
        return has >= needs
    start = max(d - v["ahead"] - 250, 0.0)
    say(start, "The landers with the cargo set out.")
    up = planned["ascent"]
    if v["makes"] == "oxygen":
        get, want = made(v, n), up["propellant"] * OXYGEN_SHARE
        if not weigh("oxygen", "Oxygen made on Mars", get / 1000, want / 1000, "t", made(v, AS_DRAWN) / 1000):
            say(d, f"The plant has made {amount(get / 1000)} t of the {amount(want / 1000)} t of oxygen. Without it nobody comes home, so the crew does not leave the Earth.", True)
            return _end(v, "exceeds_limit", "The crew stays at home: the plant on Mars has not made enough oxygen.", log, found, d - start)
        say(d, f"The plant has made {amount(get / 1000)} t of oxygen. The crew leaves the Earth.")
    else:
        say(d, "The crew leaves the Earth.")
    tell(0.3, "The way there")
    real = ship(v, sky, n)
    carried = planned["ship"]["propellant"] * (1 + v["ship_more"] / 100)
    need = real.get("propellant", inf)
    enough = weigh("propellant", "Propellant of the ship", carried / 1000, need / 1000 if isfinite(need) else 9e9, "t", planned["ship"]["propellant"] / 1000)
    # what is missing shows at the last burns: those that leave Mars and brake at the Earth
    day = d + v["go"]
    tell(0.5, "The landing")
    air = entry.Air(v["lat"], v["lon"], ground, ls, 14.0, n.storm, n.air)
    l = landing(v, air, n, planned["landing"]["mass"], planned["landing"]["angle"])
    if n.storm:
        say(day, "Dust covers the whole planet. The air is warmer, and thinner near the ground than expected." if not l["ok"] else "Dust covers the whole planet when they arrive.")
    tank = planned["landing"]["tank"]
    if not weigh("landing", "Propellant of the lander", tank / 1000, (l["burnt"] / 1000) if l["ok"] else 9e9, "t", planned["landing"]["burnt"] / 1000):
        say(day, l["why"] if not l["ok"] else f"The landing needs {amount(l['burnt'] / 1000)} t of propellant; {amount(tank / 1000)} t are aboard. The tanks run dry above the ground.", True)
        return _end(v, "crew_lost", "The landing fails. The crew of the lander is lost.", log, found, day - start)
    say(day, f"{v['down']:g} people land. The engines started at {l['start']['mach']:.1f} times the speed of sound and burnt {amount(l['burnt'] / 1000)} t; {amount((tank - l['burnt']) / 1000)} t were left.")
    each = planned["ship"]["each"] * (1 + v["food_more"] / 100)
    ate = weigh("stores", "Stores for each person and day", each, planned["ship"]["each"] * n.eats, "kg", planned["ship"]["each"])
    if not ate:
        say(day + v["stay"] * 0.6, "The stores go faster than planned. The rations are cut.", True)
    day += v["stay"]
    tell(0.8, "The way up")
    a = ascent(v, n, ground, up["propellant"])
    weigh("climb", "Speed left after the climb", a["margin"] if a["ok"] else -1.0, 0.0, "m/s", up["margin"])
    if not a["ok"] or a["margin"] < 0:
        say(day, "The ascent vehicle does not reach the orbit.", True)
        return _end(v, "crew_lost", "The way up fails. The crew is lost.", log, found, day - start)
    say(day, f"They climb back to the ship. {amount(a['margin'])} m/s are left for the meeting; {amount(up['margin'])} were planned.")
    if not enough:
        say(day, "The ship has too little propellant to reach the way home.", True)
        return _end(v, "crew_lost", "The ship cannot leave Mars with the propellant that is left. The crew is lost.", log, found, day - start)
    day += v["back"]
    bones = (v["go"] + v["back"]) / 30.44 * sum(people.BONES) / 2 * n.bones
    say(day, f"They are home after {planned['days']:.0f} days. On both ways they have lost {bones:.0f} % of the density of hip and spine.")
    return _end(v, "within_limits" if ate else "exceeds_limit", f"The expedition is home after {planned['days']:.0f} days." + ("" if ate else " The stores did not last; the crew went hungry."), log, found, day - start)


def _end(v: dict[str, Any], outcome: str, text: str, log: list[dict[str, Any]], found: list[dict[str, Any]], days: float) -> dict[str, Any]:
    return {"outcome": outcome, "summary": text, "log": log, "found": found, "days": days, "co2_kg": round(CARBON * v["crew"] * days)}
