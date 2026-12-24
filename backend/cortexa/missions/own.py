"""The owner's own programmes: from the aim to the assessment after the flight, in the order that NASA prescribes (D-87).

NPR 7123.1D names the reviews and their order, NPR 8705.2C what must be shown before people fly. Each review reads what is written down
and what has been calculated, and answers ready, ready with actions or not ready, with its reasons. A review in Cortexa is no approval.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.industry.register import register
from cortexa.missions import proof
from cortexa.registry import events
from cortexa.registry.db import Tx

GOALS = {
    "earth_orbit": ("Orbit around the Earth", "earth"), "station": ("A station in Earth orbit", "earth"), "moon_orbit": ("Orbit around the Moon", "moon"), "moon": ("The ground of the Moon", "moon"),
    "mars_orbit": ("Orbit around Mars", "mars"), "mars": ("The ground of Mars", "mars"),
}
MEASURES = {
    "down_kg": ("Mass brought to the ground there", "kg", "at least"), "orbit_kg": ("Mass brought into the orbit", "kg", "at least"), "stay_h": ("Stay on the ground", "hours", "at least"),
    "within_km": ("Distance from the chosen place", "km", "at most"), "days": ("Whole length of the flight", "days", "at most"), "return": ("The crew or the samples come back to the Earth", "", "yes"),
}
HARDWARE = ("rocket", "ship", "lander", "rover", "station", "suit", "power", "technology")
STEPS: tuple[tuple[str, str, str, str, str], ...] = (  # id, kind, name, what it asks, rule
    ("mcr", "review", "Concept review", "Is it clear what the programme is for, where it goes, and how its success will be measured?", "review-mcr"),
    ("srr", "review", "Requirements review", "Can every requirement be measured, is all hardware named, and is the category of planetary protection fixed?", "review-srr"),
    ("mdr", "review", "Definition review", "Is there a rocket and a craft for every part of the way, and can the crew survive a failure in each phase?", "review-mdr"),
    ("pdr", "review", "Preliminary design review", "Is every technology ready, or is there one that can take its place?", "review-pdr"),
    ("rehearsal", "flight", "Calculated flight", "The whole flight is calculated once and meets every requirement.", "review-cdr"),
    ("cdr", "review", "Critical design review", "Does the design hold with margin, as the calculated flight shows it?", "review-cdr"),
    ("uncrewed", "flight", "Flight test without crew", "The same rocket and craft fly the same way with nobody on board.", "human-rating-flight-test"),
    ("frr", "review", "Flight readiness review", "Are direction and weather in order, all actions closed, and every invention fully tested?", "review-frr"),
    ("mission", "flight", "The mission", "The flight itself.", "review-frr"),
    ("pfar", "review", "Assessment after the flight", "Did the mission meet its requirements, and what was learned?", "review-pfar"),
)
NAMES = {i: n for i, _, n, _, _ in STEPS}
FLIGHTS = {i for i, k, *_ in STEPS if k == "flight"}
PLAN_FIXED = "Reviews have been passed with this plan. Withdraw them first, back to the concept review; then it can be changed."


def _text(value: Any, most: int) -> str:
    return " ".join(str(value or "").split())[:most]


def clean(given: dict[str, Any]) -> dict[str, Any]:
    """The choices of a programme, with everything named that does not exist."""
    r = register()
    goal = given.get("goal") or ""
    if goal and goal not in GOALS:
        raise CortexaError("Choose where the programme goes.")
    hardware = list(dict.fromkeys(str(h) for h in given.get("hardware") or []))[:20]
    for h in hardware:
        if r.get(h)["kind"] not in HARDWARE:
            raise CortexaError(f"{r.get(h)['name']} is no hardware.")
    place = str(given.get("place") or "")
    if place and (r.get(place)["kind"] != "place" or goal and r.get(place).get("body") != GOALS[goal][1]):
        raise CortexaError("That place does not lie where the programme goes.")
    asked = []
    for q in (given.get("requirements") or [])[:12]:
        if q.get("measure") not in MEASURES:
            raise CortexaError("A requirement needs a measure from the list.")
        value = None
        if q["measure"] != "return":
            try:
                value = float(q.get("value"))  # type: ignore[arg-type]
            except (TypeError, ValueError) as e:
                raise CortexaError(f"“{MEASURES[q['measure']][0]}” needs a number.") from e
            if not 0 < value < 1e7:
                raise CortexaError(f"“{MEASURES[q['measure']][0]}” needs a number above zero.")
        asked.append({"measure": q["measure"], "value": value})
    crew = int(given.get("crew") or 0)
    if not 0 <= crew <= 20:
        raise CortexaError("A crew has 0 to 20 members.")
    return {"goal": goal, "place": place, "crew": crew, "hardware": hardware, "inventions": list(dict.fromkeys(str(i) for i in given.get("inventions") or []))[:10], "requirements": asked,
            "backups": {str(k): _text(v, 200) for k, v in (given.get("backups") or {}).items() if _text(v, 200)}, "survival": _text(given.get("survival"), 2000), "life": bool(given.get("life"))}


def create(tx: Tx, project_id: str, name: str, aim: str) -> dict[str, Any]:
    tx.need("project", project_id)
    if not _text(name, 80):
        raise CortexaError("The programme needs a name.")
    now = now_iso()
    row = tx.insert("programme", id=new_id(), project_id=project_id, name=_text(name, 80), aim=_text(aim, 2000), choices=clean({}), state="active", created_at=now, updated_at=now)
    events.record(tx, "programme.created", project_id=project_id, subject_type="programme", subject_id=row["id"], name=row["name"])
    return row


def change(tx: Tx, id: str, *, name: str | None = None, aim: str | None = None, choices: dict[str, Any] | None = None, state: str | None = None) -> dict[str, Any]:
    row = tx.need("programme", id)
    new: dict[str, Any] = {"updated_at": now_iso()}
    if name is not None and _text(name, 80):
        new["name"] = _text(name, 80)
    if state in ("active", "archived"):
        new["state"] = state
    if aim is not None:
        new["aim"] = _text(aim, 2000)
    if choices is not None:
        new["choices"] = clean({**row["choices"], **choices})
    if done(tx, row) and (new.get("aim", row["aim"]) != row["aim"] or new.get("choices", row["choices"]) != row["choices"]):
        raise CortexaError(PLAN_FIXED)
    tx.update("programme", id, **new)
    return tx.need("programme", id)


# -- where it stands --------------------------------------------------------------------------------------------------------------------

def key(id: str, step: str) -> str:
    return f"own/{id}/{step}"


def done(tx: Tx, row: dict[str, Any]) -> dict[str, dict[str, Any]]:
    head = key(row["id"], "")
    return {r["step"][len(head):]: r for r in tx.rows("programme_step", project_id=row["project_id"]) if r["withdrawn_at"] is None and r["step"].startswith(head)}


def path(row: dict[str, Any]) -> list[str]:
    return [i for i, *_ in STEPS if i != "uncrewed" or row["choices"]["crew"] > 0]


def following(tx: Tx, row: dict[str, Any]) -> str | None:
    have = done(tx, row)
    return next((s for s in path(row) if s not in have), None)


def must_be_next(tx: Tx, row: dict[str, Any], step: str) -> None:
    if step not in path(row):
        raise CortexaError("There is no such step in this programme.")
    if step in done(tx, row):
        raise CortexaError("This step is done already. Withdraw it first if you want to do it anew.")
    turn = following(tx, row)
    if turn != step:
        raise CortexaError(f"The turn of “{NAMES[step]}” has not come. First: “{NAMES[turn or step]}”.", missing=[turn])


def mission_id(id: str, step: str) -> str:
    return f"{key(id, step)}#flight"


def flights(tx: Tx, row: dict[str, Any], step: str) -> list[dict[str, Any]]:
    rows = tx.rows("experiment", order="created_at", desc=True, project_id=row["project_id"], kind="flight", mission_id=mission_id(row["id"], step))
    return [{"id": r["id"], "title": r["title"], "verdict": r["verdict"], "summary": r["assessment"]["summary"], "at": r["created_at"]} for r in rows[:6]]


def full(tx: Tx, id: str, inventions: list[dict[str, Any]]) -> dict[str, Any]:
    row = tx.need("programme", id)
    have, turn = done(tx, row), following(tx, row)
    rules = {r["id"]: r for r in register().rules}
    steps = []
    for i, kind, name, about, rule in STEPS:
        if i not in path(row):
            continue
        d = have.get(i)
        steps.append({"id": i, "kind": kind, "name": name, "about": about, "rule": {k: rules[rule][k] for k in ("id", "title", "text")} if rule in rules else None,
                      "state": d["how"] if d else "open" if i == turn else "waits", "decision": {k: d[k] for k in ("id", "how", "flights", "result", "created_at")} if d else None,
                      "flights": flights(tx, row, i) if kind == "flight" else [], "mission_id": mission_id(id, i) if kind == "flight" else None})
    c = row["choices"]
    return {**{k: row[k] for k in ("id", "project_id", "name", "aim", "state", "choices", "created_at", "updated_at")}, "steps": steps, "next": turn, "category": category(c),
            "parts": [{"id": h, "name": (e := register().get(h))["name"], "kind": e["kind"], "trl": e.get("trl"), "status": e.get("status")} for h in c["hardware"]],
            "used": [i for i in inventions if i["id"] in c["inventions"]], "place_name": register().get(c["place"])["name"] if c["place"] else "",
            "past": len([r for r in tx.rows("programme_step", project_id=row["project_id"]) if r["withdrawn_at"] and r["step"].startswith(key(id, ""))])}


def listing(tx: Tx, project_id: str) -> list[dict[str, Any]]:
    out = []
    for row in tx.rows("programme", order="updated_at", desc=True, project_id=project_id):
        turn = following(tx, row)
        out.append({"id": row["id"], "name": row["name"], "aim": row["aim"], "state": row["state"], "steps": len(path(row)), "done": len(done(tx, row)), "next": NAMES[turn] if turn else None})
    return out


def may_fly(tx: Tx, id: str, step: str) -> None:
    row = tx.need("programme", id)
    if step not in FLIGHTS:
        raise CortexaError("That step is no flight.")
    must_be_next(tx, row, step)


# -- the rules --------------------------------------------------------------------------------------------------------------------------------

def category(c: dict[str, Any]) -> dict[str, Any] | None:
    """The category of planetary protection that the published policy gives to such a mission."""
    rules = {r["id"]: r for r in register().rules}
    goal = c["goal"]
    if goal in ("moon_orbit", "moon"):
        v = rules["protection-moon"]["values"]
        lat = register().get(c["place"])["lat"] if c["place"] else None
        polar = lat is not None and (lat <= v["polar_south_of_deg"] or lat >= v["polar_north_of_deg"])
        name, id = v["categories"]["orbit" if goal == "moon_orbit" else "polar_or_shadowed" if polar else "surface"], "protection-moon"
        if goal == "moon" and lat is None:
            name += f", or {v['categories']['polar_or_shadowed']} near a pole; it depends on the place, which is not chosen yet"
    elif goal in ("mars_orbit", "mars"):
        id = "protection-mars-orbit" if goal == "mars_orbit" else "protection-mars-crew" if c["crew"] else "protection-mars-life" if c["life"] else "protection-mars-lander"
        name = {"protection-mars-orbit": "III", "protection-mars-crew": "IVa, with the principles for crews", "protection-mars-life": "IVb", "protection-mars-lander": "IVa"}[id]
    else:
        return None
    back = goal == "mars" and any(q["measure"] == "return" for q in c["requirements"])
    return {"name": name + (", and V with restricted return" if back else ""), "rules": [{k: rules[i][k] for k in ("id", "title", "text")} for i in [id, *(["protection-return"] if back else [])]]}


def asked(q: dict[str, Any]) -> str:
    name, unit, way = MEASURES[q["measure"]]
    return name if way == "yes" else f"{name}: {way} {q['value']:g} {unit}"


def judge(q: dict[str, Any], c: dict[str, Any], x: dict[str, Any], took_s: float) -> tuple[bool, str]:
    """Whether a flight meets a requirement, and by how much."""
    world, value = GOALS[c["goal"]][1], q["value"]
    if q["measure"] == "return":
        return proof.shown(proof.Need("home"), x)
    if q["measure"] == "stay_h":
        return proof.shown(proof.Need("stayed", world=world, hours=value), x)
    if q["measure"] == "days":
        return took_s / 86400 <= value, f"It took {took_s / 86400:,.1f} days."
    if q["measure"] == "within_km":
        e = register().get(c["place"]) if c["place"] else None
        here = [d for d in x["down"] if d["world"] == world]
        if e is None or not here:
            return False, "No place is chosen." if e is None else f"It did not land on {proof.NAMES[world]}."
        far = proof.apart(world, here[-1]["at"], (e["lat"], e["lon"]))
        return far <= value, f"It came down {far:,.1f} km away."
    if q["measure"] == "down_kg":
        got = max((sum(p["dry_kg"] + p["propellant_kg"] for p in g["parts"]) for g in x["left"] if g["world"] == world and g.get("ground")), default=0.0)
        got = max(got, x["touched"].get(world, 0.0))
        return got >= value, f"{got:,.0f} kg reached the ground."
    got = sum(p["dry_kg"] + p["propellant_kg"] for g in x["left"] if g["world"] == world and not g.get("ground") for p in g["parts"])
    return got >= value, f"{got:,.0f} kg are in orbit there."


def proves(row: dict[str, Any], step: str, e: dict[str, Any], x: dict[str, Any], took_s: float) -> list[dict[str, Any]]:
    """What a flight of this programme must show."""
    c, out = row["choices"], []

    def point(ok: bool, text: str, seen: str = "", action: bool = False) -> None:
        out.append({"state": "met" if ok else "action" if action else "open", "text": text, "seen": seen})

    point(x["ok"], "The flight was carried out to its end within all limits.", "" if x["ok"] else e["assessment"]["summary"])
    world = GOALS[c["goal"]][1]
    if c["goal"] == "station":
        point(bool(x["docked"]), "It docks with a station.", "")
    elif c["goal"] in ("moon", "mars"):
        ok, seen = proof.shown(proof.Need("landed", world=world), x)
        point(ok, f"It lands on {proof.NAMES[world]}.", seen)
    else:
        point(world in x["worlds"], f"It reaches {proof.NAMES[world]}.")
    for h in c["hardware"]:
        entry = register().get(h)
        if entry["kind"] == "rocket":
            point(x["rocket"] == h or h in x["rockets"], f"{entry['name']} carries it.", "" if x["rocket"] == h else "This flight used another rocket.")
        elif entry["kind"] in ("ship", "lander"):
            point(h in x["models"], f"{entry['name']} takes part.")
    for q in c["requirements"]:
        point(*_turned(judge(q, c, x, took_s), asked(q)))
    if c["crew"] and step == "uncrewed":
        ok, seen = proof.shown(proof.Need("uncrewed"), x)
        point(ok, "Nobody is on board.", seen)
    elif c["crew"]:
        ok, seen = proof.shown(proof.Need("crew", n=c["crew"]), x)
        point(ok, f"A crew of {c['crew']} is on board.", seen)
    return out


def _turned(answer: tuple[bool, str], text: str) -> tuple[bool, str, str]:
    return answer[0], text, answer[1]


# -- the reviews ------------------------------------------------------------------------------------------------------------------------------

def review(tx: Tx, row: dict[str, Any], step: str, inventions: list[dict[str, Any]], points_of: Callable[[str, str], list[dict[str, Any]]]) -> dict[str, Any]:
    """The answer of a review. `inventions`: those of the project with the readiness of their newest version; `points_of(step, flight)`: what an accepted flight shows."""
    must_be_next(tx, row, step)
    c, r = row["choices"], register()
    points: list[dict[str, Any]] = []

    def point(ok: bool, text: str, rule: str = "", action: bool = False) -> None:
        points.append({"state": "met" if ok else "action" if action else "open", "text": text, "rule": rule})

    parts = [r.get(h) for h in c["hardware"]]
    rockets = [e for e in parts if e["kind"] == "rocket"]
    ships = [e for e in parts if e["kind"] == "ship"]
    landers = [e for e in parts if e["kind"] == "lander"]
    mine = [i for i in inventions if i["id"] in c["inventions"]]
    if step == "mcr":
        n = len(row["aim"].split())
        point(n >= 8, "The aim is written down." if n >= 8 else "The aim is too short to judge. Say in a sentence what the programme is for and what will be known afterwards.")
        point(bool(c["goal"]), f"It goes to: {(g := GOALS[c['goal']][0])[0].lower() + g[1:]}." if c["goal"] else "Choose where the programme goes.")
        point(bool(c["requirements"]), "Success can be measured." if c["requirements"] else "Add at least one requirement with a number, or nobody can say whether the programme has succeeded.")
        point(bool(parts or mine), "Hardware or inventions are named." if parts or mine else "Name at least one piece of hardware or one invention.")
    elif step == "srr":
        for q in c["requirements"]:
            point(True, asked(q) + ".")
        if any(q["measure"] == "within_km" for q in c["requirements"]):
            point(bool(c["place"]), "The place is chosen." if c["place"] else "A distance from a place is asked for, but no place is chosen.")
        if c["goal"] in ("moon", "mars"):
            point(any(q["measure"] in ("down_kg", "stay_h", "within_km") for q in c["requirements"]), "A requirement speaks about the ground." if any(q["measure"] in ("down_kg", "stay_h", "within_km") for q in c["requirements"])
                  else "The programme lands, but no requirement says what must be brought there, how long it stays, or how near to the place it comes down.")
        if c["crew"]:
            point(any(q["measure"] == "return" for q in c["requirements"]), "The crew comes back: this is a requirement." if any(q["measure"] == "return" for q in c["requirements"]) else "People are on board, but nothing says that they come back. Add this requirement.",
                  "human-rating-package")
        k = category(c)
        if k:
            point(True, f"Planetary protection: category {k['name']}.", k["rules"][0]["id"])
    elif step == "mdr":
        point(bool(rockets), "A rocket is named: " + ", ".join(e["name"] for e in rockets) + "." if rockets else "No rocket is named.")
        for e in rockets:
            gone = e.get("status") in ("ended", "cancelled")
            point(not gone, f"{e['name']} is no longer built." if gone else f"{e['name']} can be used.", action=gone)
        if c["goal"] in ("moon", "mars"):
            point(bool(landers) or c["goal"] == "mars" and bool(ships), "A lander is named: " + ", ".join(e["name"] for e in landers) + "." if landers else "No lander is named.")
        if c["crew"]:
            point(bool(ships), "A ship for the crew is named: " + ", ".join(e["name"] for e in ships) + "." if ships else "People need a ship that brings them back through the air. None is named.")
            towers = [e for e in ships if (e.get("figures", {}).get("crew") or {}).get("value")]
            point(bool(towers), "The ship was built for a crew." if towers else "The named ship was not built for people.", "launch-abort")
            seats = max(((e["figures"]["crew"]["value"] or 0) for e in towers), default=0)
            if towers:
                point(seats >= c["crew"], f"It has {seats} seats for a crew of {c['crew']}.")
            n = len(c["survival"].split())
            point(n >= 20, "How the crew survives a failure in each phase is written down." if n >= 20 else
                  "Write down how the crew would survive a failure on the pad, during the climb, on the way, on the ground there and during the return. At least a few sentences.", "human-rating-survival")
    elif step == "pdr":
        for e in parts:
            t = e.get("trl")
            backup = c["backups"].get(e["id"])
            if t is None or t >= 6:
                point(True, f"{e['name']}: " + (f"readiness level {t}." if t else "no level is stated."), "trl-6-by-pdr")
            else:
                point(bool(backup), f"{e['name']} stands at readiness level {t}, below 6. " + (f"What takes its place if it is not ready: {backup}" if backup else "Name what takes its place if it is not ready."), "trl-6-by-pdr")
        for i in mine:
            level, backup = i["level"], c["backups"].get(i["id"])
            point(level >= 6 or bool(backup), f"Your invention {i['name']}: readiness {level} in Cortexa. " + ("" if level >= 6 else f"Back-up: {backup}" if backup else "Below 6 a back-up must be named, or test it further under Proving."), "trl-6-by-pdr")
        gone = [i for i in c["inventions"] if i not in {m["id"] for m in mine}]
        point(not gone, "Every invention named still exists." if not gone else "An invention that this programme names has been put away.")
    elif step == "cdr":
        points += points_of("rehearsal", done(tx, row)["rehearsal"]["flights"][0])
    elif step == "frr":
        rehearsal = done(tx, row)["uncrewed" if c["crew"] else "rehearsal"]
        points += [p for p in points_of("gates", rehearsal["flights"][0]) if p["state"] != "note"]
        if c["crew"]:
            point(True, "A flight without crew came first.", "human-rating-flight-test")
            point(False, "In reality the Administrator of NASA must sign the certificate of human rating before people fly. Cortexa cannot give it.", "human-rating-certificate", True)
        for i in mine:
            point(i["level"] >= 8, f"Your invention {i['name']}: readiness {i['level']} in Cortexa." + ("" if i["level"] >= 8 else " Before a flight it must have passed the full test sequence, level 8. Go on under Proving."), "trl-8")
        for k in ("mdr", "pdr", "cdr"):
            for p in done(tx, row)[k]["result"]["points"]:
                if p["state"] == "action":
                    point(False, f"Still to be settled from the {NAMES[k].lower()}: {p['text']}", p.get("rule", ""), True)
    elif step == "pfar":
        points += points_of("mission", done(tx, row)["mission"]["flights"][0])
        for i in mine:
            good = i["body"] in (None, GOALS[c["goal"]][1])
            point(good, f"Your invention {i['name']} was used on {proof.NAMES[GOALS[c['goal']][1]]}, for which it was tested. It reaches readiness 9 in Cortexa." if good else
                  f"Your invention {i['name']} was tested for another world. This flight proves nothing about it.", "trl-9", True)
    else:
        raise CortexaError("That step is a flight, not a review.")
    answer = "not ready" if any(p["state"] == "open" for p in points) else "ready with actions" if any(p["state"] == "action" for p in points) else "ready"
    return {"answer": answer, "points": points}


def decide(tx: Tx, row: dict[str, Any], step: str, how: str, ids: list[str], result: dict[str, Any]) -> None:
    s = tx.insert("programme_step", id=new_id(), project_id=row["project_id"], step=key(row["id"], step), how=how, flights=ids, result=result, note="", created_at=now_iso())
    events.record(tx, "programme.reviewed" if how == "reviewed" else "step.accepted", project_id=row["project_id"], subject_type="programme", subject_id=row["id"], step=s["step"], name=NAMES[step], programme=row["name"], answer=result["answer"])


def withdraw(tx: Tx, row: dict[str, Any], step: str) -> None:
    """Takes back a decision and every later one."""
    have = done(tx, row)
    if step not in have:
        raise CortexaError("There is nothing to withdraw: this step is not done.")
    for s in reversed(path(row)[path(row).index(step):]):
        if s in have:
            tx.update("programme_step", have[s]["id"], withdrawn_at=now_iso())
    events.record(tx, "step.withdrawn", project_id=row["project_id"], subject_type="programme", subject_id=row["id"], step=key(row["id"], step), name=NAMES[step], programme=row["name"])
