"""What an operation shows: whether it holds, what happened on which day, its hardest day, and what one fault would do."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np

from cortexa.operating import faults as breaks
from cortexa.operating.base import Model, Result, dose, fine
from cortexa.operating.links import Links, spells
from cortexa.operating.plan import STORES
from cortexa.proving import habitat, power, relay, verdict
from cortexa.proving.verdict import Check, amount, between

ENOUGH = 0.9  # share of the planned drives and walks that must have been made
CLOSED = 1e-6  # share by which what came in may differ from what went out
LIMITS = [
    "In a dust storm the energy of solar cells is uncertain. Compared with the rover Opportunity the calculation agreed on one day and was too high by about 40 % on another (July 2007).",
    "Machines do not wear out and nothing fails unless a fault is set. How often real machines fail is not calculated.",
    "All parts hang on one net without losses in cables. Only plants and charging are switched off when electricity runs short; after a blackout people are taken to have lived through it.",
    "The weather of Mars is the average of a season for the hour of the day, over about 300 km; single windy or cloudy days are not contained.",
    "Walks are judged by one calculated day in ten. Accidents, illness and tiredness are not modelled.",
    "Supplies arrive on the day that is entered. Whether a rocket could bring them then is a question for the flights.",
    "This is a calculation. It shows which plans fail. It cannot show that people would live through the real thing.",
]
ASSUMPTIONS = [
    "The operation begins at the moment at which the worlds are held, and from there runs on its own clock with the real seasons and distances.",
    "A battery gives back 95 % of what is put into it and is full at the beginning.",
    f"An antenna on the Earth hears from {10} degrees above its horizon. Within two degrees of the Sun no commands are sent, as NASA does it.",
    "A source of its own on a rover loses 1.5 % (panels) or 4.8 % (radioisotopes) a year, its battery 3 %.",
]


def contact(m: Model, l: Links | None) -> dict[str, Any]:
    """Through how many hours of each day the Earth can be reached, directly and through relay satellites."""
    if l is None:
        return {}
    step, day = float(l.t[1] - l.t[0]), m.w.day
    n = int(m.days * day / step)
    direct, quiet = l.direct[:n], l.quiet[:n]
    index = np.minimum((l.t[:n] / day).astype(int), m.days - 1)
    hours = np.bincount(index, weights=direct * step / 3600, minlength=m.days)
    gaps = [(a, b) for a, b in spells(~direct & ~quiet)]
    longest = max(((b - a) * step / 3600 for a, b in gaps), default=0.0)
    out: dict[str, Any] = {"hours": hours, "longest": longest, "delay": np.interp(np.arange(m.days) * day, l.t, l.delay), "relays": [],
                           "quiet": [(int(a * step / day), int(np.ceil(b * step / day))) for a, b in spells(quiet)] if m.v["body"] == "mars" else [],
                           "stations": [{"id": s, "hours": round(float(u[:n].mean()) * day / 3600, 2)} for s, u in zip(l.stations, l.up, strict=True)],
                           "windows": [{"from": round(a * step / 3600, 2), "to": round(b * step / 3600, 2)} for a, b in spells(direct[: int(3 * day / step)])]}
    for p in m.of["relay"]:
        v = p["values"] | {"lat": m.v["lat"], "lon": m.v["lon"], "silence": m.v["silence"]}
        far, sun = float(l.delay.max()) * 299792458.0, None
        d = relay.day(v, relay.space(v, "The operation, the Earth at its farthest", far, sun))
        out["relays"].append({"part": p["id"], "name": p["name"], "passes": d.figures.get("passes"), "mbit": d.figures.get("mean_mbit"), "least": d.figures.get("least_mbit"), "silent": d.figures.get("silent_h")})
    waits = [longest, *(x["silent"] for x in out["relays"] if x["silent"] is not None and x["passes"])]
    out["wait"] = min(waits) if hours.any() or len(waits) > 1 else float(m.days * day / 3600)
    return out


def _day(m: Model, r: Result, i: int) -> int:
    return r.first + i // m.per


def _battery(m: Model, r: Result, id: str, check: str, name: str) -> Check:
    grid, c = r.nets[id]
    out = np.nonzero(c.short > 1e-9)[0]
    came, went = float(grid.gain.sum()) * m.dt / 3.6e6, sum(float(x) for x in r.channels[f"{id}.used"].y)
    share = c.charge / grid.capacity
    low = int(np.argmin(share))
    text = f"{amount(came)} kWh are given and {amount(went)} used in {r.days} days. "
    if len(out):
        dark = len({int(i) // m.per for i in out})
        return Check(check, name, False, text + f"The battery is empty for the first time on day {_day(m, r, int(out[0]))}, and on {dark} day{'s' if dark != 1 else ''} in all; {amount(float(c.short.sum()) / 1000)} kWh are missing.", None, float(out[0]) * m.dt / 3600)
    return Check(check, name, True, text + f"The battery falls to {share[low] * 100:.0f} % at the lowest, on day {_day(m, r, low)}.", 1 / (1 - float(share[low])) - 1 if share[low] < 0.95 else None)


def _warmth(m: Model, r: Result, id: str, part: dict[str, Any], check: str, name: str) -> Check:
    y = r.nets[id][1].inside[part["id"]] - 273.15
    low, high = part["values"]["low_c"], part["values"]["high_c"]
    bad = np.nonzero((y < low - 0.5) | (y > high + 0.5))[0]
    text = f"It is {between(float(y.min()), float(y.max()))}; {low:g} to {high:g} °C are allowed."
    return Check(check, name, not len(bad), text + (f" The first time outside of that is day {_day(m, r, int(bad[0]))}." if len(bad) else ""), None, float(bad[0]) * m.dt / 3600 if len(bad) else None)


def _open(p: dict[str, Any], what: str, c: Check, why: str) -> Check:
    """A check of real hardware that cannot be judged, because what it rests on is not published."""
    return replace(c, passes=None, margin=None, hours=None, text=f"{why} Not judged. {c.text}") if what in p.get("leave", ()) else c


def checks(m: Model, r: Result, link: dict[str, Any]) -> list[Check]:
    out: list[Check] = []
    v, long = m.v, m.w.day / 3600
    if "base" in r.nets:
        out.append(_battery(m, r, "base", "power", "Electricity of the base"))
    for p in m.of["habitat"]:
        one = p["values"] | {"people": m.people * p["count"] * p["values"]["modules"] / m.houses / p["count"], "stay": min(v["stay"], r.days), "days": 1.0}
        still = habitat.day(one, fine(m.c, 0.0, 24.0), leave=("oxygen", "co2", "leak", "water", "food", "warmth", "power", "dose"))
        out += [replace(k, id=f"{p['id']}.{k.id}", name=f"{p['name']}: {k.name.lower()}" if len(m.of["habitat"]) > 1 else k.name) for k in still.checks if k.id in ("shell", "room", "mixture", "storm")]
        out.append(_warmth(m, r, "base", p, f"{p['id']}.warmth", f"{p['name']}: warmth"))
    for p in m.of["power"]:
        out.append(_warmth(m, r, "base", p, f"{p['id']}.warmth", f"{p['name']}: warmth of its battery"))
        s = p["values"]
        if s["source"] != "solar":
            waste = s["atomic_heat"] - s["atomic_w"] if s["source"] == "atomic" else s["reactor_heat"] - power.engine(s)
            can = power.rejects(s, m.c)
            hot = int(np.argmin(can))
            out.append(_open(p, "heat", Check(f"{p['id']}.heat", f"{p['name']}: waste heat", float(can[hot]) >= waste, f"Each source must lose {amount(waste)} W. At the warmest moment, on day {hot // m.per}, its radiator gives off {amount(max(float(can[hot]), 0))} W.",
                                              float(can[hot]) / waste - 1 if waste > 0 else None), "The size of its radiator is not published."))
    for k, name in STORES if m.people else ():
        lacks, b = np.nonzero(r.lacked[k] > 1e-9)[0], r.mass[k]
        a_day = b["used"] / r.days
        text = f"{amount(b['used'])} kg are used, {amount(b['came'])} arrive or are made. "
        if len(lacks):
            out.append(Check(f"store.{k}", name, False, text + f"The store is empty on day {r.first + int(lacks[0])}; {amount(float(r.lacked[k].sum()))} kg are missing by the end.", None, float(lacks[0]) * long))
        else:
            least = int(np.argmin(r.stores[k]))
            low = float(r.stores[k][least])
            out.append(Check(f"store.{k}", name, True, text + (f"The least that is left is {amount(low)} kg on day {r.first + least}, enough for {amount(low / a_day)} days." if a_day > 0 else "Nothing is used."), low / b["used"] if b["used"] > 0 else None))
    if r.co2 is not None and m.people:
        worst = int(np.argmax(r.co2))
        most = float(r.co2[worst])
        out.append(Check("co2", "Carbon dioxide", most <= 400.0, f"It rises to {amount(min(most, 1e5))} Pa on day {r.first + worst}; NASA allows 400 Pa." if most > 400 else f"It stays at {amount(most)} Pa or below; NASA allows 400 Pa.", 400 / most - 1, float(np.argmax(r.co2 > 400)) * long if most > 400 else None, "cabin-co2"))
        whole, outside = dose(m)
        out.append(Check("dose", "Radiation", whole <= 600, f"One person receives {amount(whole)} mSv in {min(v['stay'], r.days):g} days, {amount(outside)} of it on walks. 600 mSv are allowed in a whole career.", 600 / whole - 1, None, "radiation-career"))
    for w in m.walking:
        if w["planned"]:
            share = w["done"] / w["planned"]
            why = ", ".join(f"{k} ({n})" for k, n in w["why"].items())
            out.append(Check(f"{w['part']}.walks", f"{w['name']}: walks", share >= ENOUGH, f"{w['done']} of {w['planned']} planned walks can be made; nine tenths are asked." + (f" What stops the others: {why}." if why else "") + (f" On {w['dark']} days none was planned, because the Sun was down." if w["dark"] else ""), share / ENOUGH - 1))
    for p in m.of["rover"]:
        id, trip = p["id"], m.trips[p["id"]]
        out.append(_open(p, "battery", _battery(m, r, id, f"{id}.power", f"{p['name']}: electricity"), "Its battery is not published; that of a usual rover stands in."))
        out.append(_open(p, "warmth", _warmth(m, r, id, p, f"{id}.warmth", f"{p['name']}: warmth"), "How it is kept warm is not published; the figures of a usual rover stand in."))
        done, all_ = float(r.km[id].sum()), p["values"]["distance"] * trip["planned"]
        c = r.nets[id][1]
        text = f"It drives {amount(done)} of the {amount(all_)} km that were planned; nine tenths are asked."
        if trip["stuck"]:
            text += " Its wheels spin on this ground."
        if trip["dark"]:
            text += f" On {trip['dark']} days none was planned, because the Sun was down."
        if c.refused[id] or c.broken[id]:
            text += f" {c.refused[id]} drives did not begin and {c.broken[id]} were cut short because the battery was too low."
        out.append(Check(f"{id}.way", f"{p['name']}: way", done >= ENOUGH * all_ * (1 - 1e-6), text, done / (ENOUGH * all_) - 1 if all_ else None))
    for p in m.of["plant"]:
        made, pv = np.cumsum(r.made[p["id"]]), p["values"]
        on = float(r.nets["base"][1].works[p["id"]].mean())
        text = f"It makes {amount(float(made[-1]))} kg of oxygen in {r.days} days and runs {on * 100:.0f} % of the time."
        if p["how"]["to"] == "tank":
            by = int(min(pv["within"], r.days)) - 1
            asked = pv["needed"] * p["count"] * min(1.0, r.days / pv["within"])
            out.append(Check(f"{p['id']}.output", f"{p['name']}: output", float(made[by]) >= asked, text + f" By day {by + 1} it has made {amount(float(made[by]))} kg; {amount(asked)} are asked.", float(made[by]) / asked - 1))
        else:
            need = m.people * habitat.OXYGEN * m.w.day / 86400 * r.days
            out.append(Check(f"{p['id']}.output", f"{p['name']}: output", float(made[-1]) > 0, text + f" That is {float(made[-1]) / need * 100:.0f} % of what the people breathe." if need else text, None))
    if link:
        waits, ways = link["wait"], "directly" + (" or through a relay satellite" if link["relays"] else "")
        text = f"The Earth can be reached {ways}; the longest time without contact is {amount(waits)} hours, and {v['silence']:g} are allowed."
        for a, b in link["quiet"]:
            text += f" From day {a} to day {b} the Sun stands in between and no commands are sent."
        out.append(Check("contact", "Contact with the Earth", waits <= v["silence"], text, v["silence"] / max(waits, 0.1) - 1))
    worst = max([c.balance(g, m.dt)["error"] for g, c in r.nets.values()] + [b["error"] for b in r.mass.values()], default=0.0)
    out.append(Check("balance", "Balance of energy and mass", worst < CLOSED, f"What came in equals what was used, lost and left, to {worst * 1e9:.1g} parts in a thousand million." if worst < CLOSED else f"What came in and what went out differ by {worst * 100:.2g} %. The calculation contradicts itself and may not be used.", None))
    return out


def log(m: Model, r: Result, link: dict[str, Any]) -> list[dict[str, Any]]:
    """What happened on which day."""
    out: list[dict[str, Any]] = []
    names = {p["id"]: p["name"] for p in m.plan["parts"]} | {"base": "The base"}

    def say(day: int, text: str, level: str = "") -> None:
        if 0 <= day < r.first + r.days:
            out.append({"day": day, "text": text, "level": level})

    for s in m.plan["supplies"]:
        say(s["day"], "Supplies arrive: " + ", ".join(f"{amount(s[k])} kg of {n.lower() if k != 'air' else 'air'}" for k, n in STORES if s[k]) + ".")
    for f in m.plan["faults"]:
        if f.get("hidden"):
            continue
        what = breaks.FAULTS[f["fault"]]
        say(f["day"], f"{names[f['part']]}: {what.name.lower()} ({f['size']:g} {what.unit}).", "bad")
        if f["lasts"]:
            say(f["day"] + f["lasts"], f"{names[f['part']]}: repaired.")
    for id, (_, c) in r.nets.items():
        for a, b in _joined(np.add.reduceat(c.short, np.arange(0, len(c.short), m.per)) > 1e-9, 3):
            say(r.first + a, f"{names[id]}: the battery runs empty" + (f", again and again until day {r.first + b - 1}." if b - a > 1 else "."), "bad")
    for k, name in STORES if m.people else ():
        for a, _ in _joined(r.lacked[k] > 1e-9, 1):
            say(r.first + a, f"{name}: the store is empty.", "bad")
    for a, b in link.get("quiet", []):
        say(a, f"The Sun stands between Mars and the Earth: no commands until day {b}.")
    if len(m.w.dust):
        for a, b in _joined(m.w.dust[: r.days] > 1.5, 5):
            say(a, f"Dense dust hides the Sun until day {b} (optical depth up to {float(m.w.dust[a:b].max()):.1f}).", "warn")
    if m.v["body"] == "moon":
        sunny = np.add.reduceat(m.c.beam > 0, np.arange(0, len(m.c.t), m.per)) > 0
        nights = [(a, b) for a, b in _joined(~sunny, 0) if b - a > 1]
        for a, b in nights[:40]:
            say(a, f"The Sun sets for {b - a} days.")
    stay = int(m.v.get("stay") or 0)
    if m.people and stay:
        for d in range(stay, m.days, stay):
            say(d, "A new crew takes over.")
    return sorted(out, key=lambda x: x["day"])


def _joined(on: np.ndarray, gap: int) -> list[tuple[int, int]]:
    """Stretches of days, joined where fewer than `gap` days lie between them."""
    out: list[tuple[int, int]] = []
    for a, b in spells(np.asarray(on, bool)):
        if out and a - out[-1][1] <= gap:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def hardest(m: Model, r: Result) -> dict[str, Any] | None:
    """Three days, step by step, around the one on which a battery is lowest."""
    if not r.nets:
        return None
    id = "base" if "base" in r.nets else next(iter(r.nets))
    grid, c = r.nets[id]
    day = int(np.argmax(np.add.reduceat(c.short, np.arange(0, len(c.short), m.per)))) if c.short.sum() > 1e-9 else int(np.argmin(c.charge / grid.capacity)) // m.per
    a = max(min(day - 1, r.days - 3), 0) * m.per
    b = min(a + 3 * m.per, len(c.charge))
    cut = np.arange(a, b, max((b - a) // 216, 1))
    used = grid.use + sum(c.heater.values()) + sum(t.watt * c.works[t.id] for t in grid.tasks)
    room = next((p for p in m.of["habitat"]), None) if id == "base" else next(p for p in m.of["rover"] if p["id"] == id)
    charts = [{"title": "Electricity", "unit": "W", "courses": [{"name": "Used", "y": _line(used[cut], 0)}, {"name": "Given", "y": _line(grid.gain[cut], 0)}]},
              {"title": "Charge of the battery", "unit": "%", "courses": [{"name": "Charge", "y": _line((c.charge / grid.capacity * 100)[cut], 1)}]}]
    if room is not None:
        charts.append({"title": f"Temperature: {room['name']}", "unit": "°C", "free": True, "courses": [{"name": "Inside", "y": _line(c.inside[room["id"]][cut] - 273.15, 1)}, {"name": "Outside", "y": _line(m.outside[cut] - 273.15, 1)}]})
    return {"day": day, "of": id, "hours": [round(float(i - a) * m.dt / 3600, 3) for i in cut], "from": a // m.per, "charts": charts}


def _line(y: np.ndarray, digits: int) -> list[float]:
    return [round(float(x), digits) for x in y]


def singles(m: Model, r: Result) -> list[dict[str, Any]]:
    """Each fault alone, in its usual size, on the day on which it does the most harm, and left unrepaired for thirty days."""
    out = []
    if not r.nets:
        return out
    worst = int(np.argmin(np.minimum.reduce([(c.charge / g.capacity).reshape(-1, m.per).min(axis=1) for g, c in r.nets.values()])))
    first = max(min(worst - 5, m.days - 30), 1)
    last = min(first + 30, m.days)
    if last <= first:
        return out
    was = {k: c.passes for k, c in ((x.id, x) for x in _short_checks(m, m.run(m.plan["faults"], first, last, r)))}
    for p in m.plan["parts"]:
        for f in breaks.fitting(p):
            size = breaks.usual(p, f)
            x = m.run([*m.plan["faults"], {"day": first, "part": p["id"], "fault": f.id, "size": size, "lasts": 0}], first, last, r)
            new = [c for c in _short_checks(m, x) if c.passes is False and was.get(c.id) is not False]
            soon = min((c for c in new if c.hours is not None), key=lambda c: c.hours or 0.0, default=None)
            out.append({"part": p["id"], "name": p["name"], "fault": f.id, "what": f.name, "size": size, "unit": f.unit, "day": first, "holds": not new,
                        "text": "Everything still holds for thirty days." if not new else "; ".join(f"{c.name.lower() if c.name[1:2].islower() else c.name}" for c in new) + (f", after {verdict.words(soon.hours)}." if soon is not None and soon.hours is not None else ".")})
    return sorted(out, key=lambda x: x["holds"])


def _short_checks(m: Model, r: Result) -> list[Check]:
    """The checks that a few weeks can answer."""
    out = []
    if "base" in r.nets:
        out.append(_battery(m, r, "base", "power", "Electricity of the base"))
        for p in [*m.of["habitat"], *m.of["power"]]:
            out.append(_warmth(m, r, "base", p, f"{p['id']}.warmth", f"{p['name']}: warmth"))
    for p in m.of["rover"]:
        out += [_battery(m, r, p["id"], f"{p['id']}.power", f"{p['name']}: electricity"), _warmth(m, r, p["id"], p, f"{p['id']}.warmth", f"{p['name']}: warmth")]
    for k, name in STORES if m.people else ():
        lacks = np.nonzero(r.lacked[k] > 1e-9)[0]
        out.append(Check(f"store.{k}", name, not len(lacks), "", None, float(lacks[0]) * m.w.day / 3600 if len(lacks) else None))
    if r.co2 is not None:
        over = np.nonzero(r.co2 > 400.0)[0]
        out.append(Check("co2", "Carbon dioxide", not len(over), "", None, None))
    return out


def summary(m: Model, r: Result, l: Links | None) -> dict[str, Any]:
    """The whole answer, ready to be kept."""
    link = contact(m, l)
    all_ = checks(m, r, link)
    unit = "Martian days" if m.v["body"] == "mars" else "days"
    open_ = tuple(c.id for c in all_ if c.passes is None)  # rests on figures that nobody has published: shown, but not part of the answer
    d = verdict.conclude(all_, open_, f"Runs for {r.days} {unit}.", r.days * m.w.day / 3600, {}, {})
    text = d.summary
    first = min((c for c in all_ if c.passes is False and c.hours is not None), key=lambda c: c.hours or 0.0, default=None)
    if first is not None:
        text += f" The first to fail: {first.name[0].lower() + first.name[1:]}, on day {int((first.hours or 0) * 3600 / m.w.day)}."
    if open_:
        text += f" {len(open_)} point{'s' if len(open_) != 1 else ''} could not be judged, because the figures are not published."
    # a calculation that contradicts itself answers nothing
    outcome = "numerical_instability" if any(c.id == "balance" and c.passes is False for c in all_) else d.outcome
    energy = {id: {k: round(x / 1000, 3) if k != "error" else x for k, x in c.balance(g, m.dt).items()} for id, (g, c) in r.nets.items()}
    out = {"outcome": outcome, "summary": text, "days": r.days, "day": m.w.day,
           "checks": [{k: getattr(c, k) for k in ("id", "name", "passes", "text", "margin", "hours", "rule")} for c in all_],
           "channels": [{"id": c.id, "name": c.name, "unit": c.unit, "part": c.part, "free": c.free, "exact": c.exact, "y": _line(c.y, 3 if abs(c.y).max() < 100 else 1)} for c in r.channels.values()],
           "energy": energy, "mass": {k: {a: round(x, 2) if a != "error" else x for a, x in b.items()} for k, b in r.mass.items()},
           "log": log(m, r, link), "hardest": hardest(m, r),
           "season": _line(m.w.season, 1), "dust": _line(m.w.dust, 2), "names": {p["id"]: p["name"] for p in m.plan["parts"]}}
    if link:
        out["contact"] = {**link, "hours": _line(link["hours"], 2), "delay": _line(link["delay"], 1), "longest": round(link["longest"], 2), "wait": round(link["wait"], 2)}
    sun = m.c.beam * np.sin(np.radians(np.clip(m.c.sun, 0, 90))) + m.c.spread
    out["light"] = _line(sun.reshape(-1, m.per).mean(axis=1) * m.w.day / 3.6e6, 2)
    out["cold"], out["warm"] = _line(m.c.ground.reshape(-1, m.per).min(axis=1) - 273.15, 1), _line(m.c.ground.reshape(-1, m.per).max(axis=1) - 273.15, 1)
    return out

