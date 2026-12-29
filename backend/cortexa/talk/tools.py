"""What the second mind can do while it talks: look up, calculate, and propose. Each tool answers with facts, and only facts carry figures (D-131).

It never changes anything: a new sheet or a long thought is a proposal, and the owner presses the button (D-46).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.industry.register import Register
from cortexa.laboratory import machine, matter
from cortexa.laboratory.blocks import PLACES, PROCESSES
from cortexa.laboratory.known import does, goal, store
from cortexa.mind import thinking
from cortexa.mind.principles import PRINCIPLES
from cortexa.talk import words

LABEL = {"published": "Published", "measured": "Measured", "estimate": "Estimate"}
MADE = [s.id for s in matter.SUBSTANCES.values() if s.id in ("O2", "H2", "H2O", "CH4")]


@dataclass(slots=True)
class Talk:
    """One turn: what is known so far, and where the tools may look."""

    said: str
    register: Register
    evidence: Callable[[], list[dict[str, Any]]]
    machine: dict[str, Any] | None = None  # the one that is open: id, name, plan
    ways: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    facts: list[dict[str, Any]] = field(default_factory=list)
    offers: list[dict[str, Any]] = field(default_factory=list)

    def fact(self, text: str, value: str, label: str, source: str = "", go: dict[str, str] | None = None, say: str = "") -> str:
        """Notes a figure and gives the line that the model sees. `say`: the words that a sentence must hold for the figure to need no name behind it."""
        old = next((f for f in self.facts if f["text"] == text and f["value"] == value), None)
        if old:
            return f"{old['id']}: {text} = {value} ({label})"
        id = f"F{len(self.facts) + 1}"
        self.facts.append({"id": id, "text": text, "value": value, "label": label, "source": source, **({"go": go} if go else {}), **({"say": say} if say else {})})
        return f"{id}: {text} = {value} ({label})"


def amount(x: float, unit: str) -> str:
    if unit == "K":
        return f"{x - 273.15:.0f} °C"
    a = abs(x)
    n = f"{x:,.0f}" if a >= 100 else f"{x:.3g}"
    return f"{n} {unit}".strip()


# -- looking up --------------------------------------------------------------------------------------------------------------------------------
def look_up(t: Talk, query: str) -> str:
    """Entries of the register that fit, the first with its figures."""
    found = t.register.search(query, 6)
    if not found:
        parts = [w for w in query.split() if len(w) > 3]
        seen: dict[str, dict[str, Any]] = {}
        for w in parts:
            for e in t.register.search(w, 4):
                seen.setdefault(e["id"], e)
        found = list(seen.values())[:6]
    if not found:
        return "The register holds nothing under these words."
    lines = []
    for i, b in enumerate(found[:2]):
        e = t.register.full(b["id"])
        go = {"entry": e["id"]}
        lines.append(f"{e['name']} ({e['kind_name']}, {e.get('status', 'in use')}): {e['summary'][:260 if i == 0 else 110]}")
        for f in [f for f in e["figures"] if f["value"] is not None][: 8 if i == 0 else 2]:
            lines.append("  " + t.fact(f"{e['name']}: {f['label'].lower()}", f["text"], LABEL.get(f["basis"], "Estimate"), (f["source"] or {}).get("title", ""), go))
    if len(found) > 2:
        lines.append("Also in the register: " + ", ".join(b["name"] for b in found[2:]))
    return "\n".join(lines)


def trust(t: Talk, query: str) -> str:
    """How calculations compare with reality."""
    want = [w for w in query.lower().split() if len(w) > 2]
    rows = [(sum(w in f"{c['subject']} {c['name']} {c.get('area', '')}".lower() for w in want), c) for c in t.evidence()]
    top = max((n for n, _ in rows), default=0)
    fit = [c for n, c in rows if n and n >= top - (top > 2)]
    best = sorted(fit, key=lambda c: c["agrees"])[:3] + sorted((c for c in fit if c["agrees"]), key=lambda c: -abs(c["calculated"] - c["real"]) / (abs(c["real"]) or 1))[:3]
    best = list({f"{c['subject']}{c['name']}": c for c in best}.values())
    if not best:
        return "No comparison with reality fits these words. Then the calculation has none, or it stands under another name."
    out = [t.fact("Comparisons with reality that fit these words", str(len(fit)), "Calculated") + "; " + t.fact("of them within their tolerance", str(sum(c["agrees"] for c in fit)), "Calculated") + ". The ones that agree worst:"]
    for c in best:
        of = re.sub(r",? \b(?:19|20)\d\d\b", "", f"{c['subject']}, {c['name']}")  # a year is a figure, and the model must not try to write one
        a, b = t.fact(f"{of}: real", f"{c['real']:.4g} {c['unit']}", "Measured or published", c["source"], say=re.sub(r"[^A-Za-z ]", " ", c["name"])), t.fact(f"{of}: calculated", f"{c['calculated']:.4g} {c['unit']}", "Calculated", say=re.sub(r"[^A-Za-z ]", " ", c["name"]))
        out.append(f"{a}\n  {b}: {'agrees within its tolerance' if c['agrees'] else 'does NOT agree. ' + c.get('note', '')[:240]}")
    return "\n".join(out)


def principles(t: Talk, query: str) -> str:
    want = [w for w in query.lower().split() if len(w) > 3]
    rows = sorted(((sum(w in f"{p.name} {p.says}".lower() for w in want), p) for p in PRINCIPLES), key=lambda r: -r[0])
    return "\n".join(f"{p.name}: {p.says}" for n, p in rows[:4] if n) or "None of the principles fits these words. Known: " + ", ".join(p.name for p in PRINCIPLES)


# -- the open machine ------------------------------------------------------------------------------------------------------------------------------
def read_machine(t: Talk) -> str:
    """What the open machine does, what limits it, what it rests on."""
    if not t.machine:
        return "No machine is open. The owner can open one in the laboratory, or you can propose a sheet."
    m = t.machine["plan"]
    a = machine.answer(m)
    if a["lacks"] or a["never"]:
        return "It cannot be calculated: " + (a["lacks"] or a["never"])[0]["text"]
    lines = [f"The machine “{t.machine['name']}” at {PLACES[m['place']]['name']}. Result: {a['summary']}"]
    for g in a["goals"]:
        lines.append(f"{t.fact(g['text'], amount(g['found'], g['unit']), 'Calculated', say=g['name'])}: {'reached' if g['met'] else 'NOT reached'}")
    r = thinking.read(m)
    for g in r["goals"]:
        if g["limits"]:
            lines.append(f"“{g['text']}” is LIMITED by: " + "; ".join(f"{x['of']}, {x['name'].lower()} (more of it would make this {'better' if x['gain'] > 0 else 'worse'})" for x in g["limits"][:3]))
        if g["rests"]:
            lines.append(f"It rests on what nobody knows exactly: {g['rests'][0]['of']}, {g['rests'][0]['name'].lower()}")
    if r.get("test"):
        lines.append(f"The test that would tell most: {r['test']['of']}, {r['test']['name'].lower()}")
    if r.get("held") is not None:
        lines.append(t.fact("Of eight machines built in thought, those that hold", f"{r['held']} of {r['tries']}", "Calculated"))
    if a.get("weight"):
        lines.append(t.fact("What it would weigh with everything it holds", amount(a["weight"]["brought"], "kg"), "Estimated", say="weighs"))
        for p in a["weight"]["parts"][:3]:
            lines.append("  " + t.fact(f"of it {p['name']}", amount(p["kg"], "kg"), "Estimated", p["source"]))
    lines.append("Its blocks: " + "; ".join(f"{x['name']} ({x['kind']})" for x in (*m["stores"], *m["processes"])))
    return "\n".join(lines)


def what_if(t: Talk, block: str, value: str, to: float) -> str:
    """One value of the open machine changed, and everything calculated again. Nothing is saved."""
    if not t.machine:
        return "No machine is open."
    m = t.machine["plan"]
    rows = [(x, v) for x, v in thinking.values_of(m)]
    def like(a: str, b: str) -> float:
        """Share of the words of b that a holds, by their beginnings."""
        p, q = (re.findall(r"[a-z]{3,}", s.lower().replace("_", " ")) for s in (a, b))
        return sum(any(w[:5] == u[:5] for u in p) for w in q) / max(len(q), 1)
    said = f"{block} {value}"
    near = [(x, v) for x, v in rows if like(said, x["name"]) >= 0.5]
    best = max(near, key=lambda r: like(said, r[0]["name"]) + 2 * like(value, r[1].name) + 0.1 * like(value, r[1].unit), default=None)
    hit = best if best and like(value, best[1].name) > 0 else None
    if not hit:
        return "There is no such value. There are: " + "; ".join(f"{x['name']}: {v.name.lower()} in {v.unit}" for x, v in (near or rows)[:24])
    x, v = hit
    if not v.low <= to <= v.high:
        return f"{v.name} must lie between {v.low:g} and {v.high:g} {v.unit}."
    before, after = machine.answer(m), machine.answer(machine.changed(m, [(x["id"], v.id, to)]))
    if after["never"]:
        return "Impossible: " + after["never"][0]["text"]
    lines = [f"{x['name']}, {v.name.lower()}: {t.fact('It is now', amount(x['values'][v.id], v.unit), 'Entered')}, {t.fact('Tried', amount(to, v.unit), 'Tried')}"]
    for g, h in zip(before["goals"], after["goals"], strict=False):
        lines.append(f"“{g['text']}”: {t.fact(f"{g['text']}, before", amount(g['found'], g['unit']), 'Calculated', say=g['name'] + ' before')}, {t.fact(f"{g['text']}, after", amount(h['found'], h['unit']), 'Calculated', say=g['name'])}, {'reached' if h['met'] else 'NOT reached'}")
    lines.append("Afterwards: " + after["summary"])
    return "\n".join(lines)


# -- proposing -------------------------------------------------------------------------------------------------------------------------------------------
SHEET = {"type": "object", "additionalProperties": False, "required": ["name", "place", "hours", "power_w", "store_wh", "warm", "make", "most_kg"], "properties": {
    "name": {"type": "string", "maxLength": 60}, "place": {"enum": list(PLACES)}, "hours": {"type": "number"}, "power_w": {"type": "number"}, "store_wh": {"type": "number"},
    "warm": {"anyOf": [{"type": "null"}, {"type": "object", "additionalProperties": False, "required": ["name", "kg", "at_least_c", "at_most_c", "loses_w_per_k"], "properties": {"name": {"type": "string", "maxLength": 40}, "kg": {"type": "number"}, "at_least_c": {"type": "number"}, "at_most_c": {"type": "number"}, "loses_w_per_k": {"type": "number"}}}]},
    "make": {"anyOf": [{"type": "null"}, {"type": "object", "additionalProperties": False, "required": ["substance", "kg"], "properties": {"substance": {"enum": MADE}, "kg": {"type": "number"}}}]}, "most_kg": {"type": "number"}}}


def sheet(t: Talk, s: dict[str, Any]) -> str:
    """A sheet with only what must be served, as a proposal. Numbers that the owner did not say are named as assumed."""
    s = {**s, "hours": s["hours"] if s["hours"] > 0 else 354.0, "warm": s["warm"] if s["warm"] and s["warm"]["kg"] > 0 else None, "make": s["make"] if s["make"] and s["make"]["kg"] > 0 else None}
    stores, does_, goals = [], [], []
    given = words.numbers(t.said)
    said: list[tuple[str, float, str]] = [("Length of the trial", s["hours"], "h")]
    battery = s["store_wh"] if s["store_wh"] > 0 else max(5 * s["power_w"], 500.0)
    if s["power_w"] > 0 or s["warm"] or s["make"]:
        stores.append(store("bus", "bus", "Battery and lines", wh=battery, start=100))
        said.append(("Battery to begin with", battery, "Wh"))
    if s["power_w"] > 0:
        does_.append(does("needs", "load", "What must be served", ports={"bus": "bus"}, watt=s["power_w"]))
        said.append(("Electricity that must be there all the time", s["power_w"], "W"))
        goals.append(goal("bus", 0.05 * battery, True))
    if s["warm"]:
        w = s["warm"]
        low, high = w["at_least_c"], w["at_most_c"]
        if high - low < 15 or low < -200:  # not said, or nonsense: what electronics usually bear
            low, high = (low, low + 60) if low in given or -low in given else (-20.0, 50.0)
        w = {**w, "loses_w_per_k": w["loses_w_per_k"] if w["loses_w_per_k"] > 0 else 0.1}
        stores.append(store("warm", "body", w["name"], kg=max(w["kg"], 0.1), cp=900, t0=(low + high) / 2 + 273.15, bears=high + 273.15))
        does_.append(does("loses", "conduct", "Warmth that it loses", ports={"from": "warm", "to": "ground"}, wk=max(w["loses_w_per_k"], 0.01)))
        goals += [goal("warm", low + 273.15, True), goal("warm", high + 273.15, True, True)]
        said += [(f"Mass of {w['name']}", w["kg"], "kg"), ("It may cool to", low, "°C"), ("It may warm to", high, "°C"), ("Loses for each degree", w["loses_w_per_k"], "W/K")]
    if s["make"]:
        k = s["make"]
        stores.append(store("made", "tank", matter.SUBSTANCES[k["substance"]].name, k["substance"], kg=0, room=2 * k["kg"], t=90 if k["substance"] in ("O2", "CH4") else 20 if k["substance"] == "H2" else 293))
        goals.append(goal("made", k["kg"]))
        said.append((f"{matter.SUBSTANCES[k['substance']].name} to be made", k["kg"], "kg"))
        if not does_:
            does_.append(does("control", "load", "Control", ports={"bus": "bus"}, watt=20))
    if not goals:
        return "The sheet has no goal: say what must be served, kept warm or made."
    plan: dict[str, Any] = {"place": s["place"], "hours": s["hours"], "stores": stores, "processes": does_, "goals": goals}
    if s["most_kg"] > 0:
        plan["most_kg"] = s["most_kg"]
        said.append(("It may weigh at most", s["most_kg"], "kg"))
    try:
        plan = machine.clean(plan)
    except CortexaError as e:
        return "This sheet cannot be: " + e.message
    near = lambda x: any(abs(x - y * k) < 1e-6 * max(abs(x), 1) for y in given for k in (1, 24, 1000, 0.001, 24.66, 708.7 / 24))  # noqa: E731
    rows = [{"text": a, "value": amount(b, c) if c != "°C" else f"{b:g} °C", "yours": bool(near(b))} for a, b, c in said]
    t.offers.append({"kind": "sheet", "name": s["name"] or "Sheet from the talk", "place": PLACES[s["place"]]["name"], "rows": rows, "plan": plan})
    return "The sheet is proposed to the owner with a button; it is not created yet."


def offer_invent(t: Talk) -> str:
    if not t.machine:
        return "No machine is open. Propose a sheet first."
    if not t.machine["plan"]["goals"]:
        return "The open machine has no goal; without one nothing can be invented."
    t.offers.append({"kind": "invent", "machine": t.machine["id"], "name": t.machine["name"]})
    return "A button is shown with which the owner can let the second mind invent from the goal of the open machine, block by block. It takes some minutes. What it finds stands under “Second mind” of that machine."


def ways(t: Talk, drive: str, soil: float) -> str:
    """Journeys to Mars with a usual ship, by the search over all windows."""
    if not t.ways:
        return "The ways to Mars cannot be calculated here."
    r = t.ways({"drive": drive, "cover": soil})
    lines = ["With a usual ship for four people" + (", a nuclear drive" if drive == "nuclear" else ", oxygen and methane") + ". The days count from 31 December 2026."]
    for p in r["picks"]:
        if p.get("none"):
            lines.append(p["name"] + ": there is none")
            continue
        n = p["name"].replace("NASA's 600 mSv", "NASA's limit")
        lines.append(f"{n}: " + ", ".join(t.fact(f"{n}: {a}", b, "Calculated", go={"mode": "expedition"}, say=c) for a, b, c in (("sets out", f"day {p['wait']:,.0f}", "sets"), ("the way there", f"{p['go']:.0f} days", "there"), ("the stay at Mars", f"{p['stay']:.0f} days", "mars"), ("the way back", f"{p['back']:.0f} days", "back"), ("radiation for each", f"{p['dose']:,.0f} mSv", "radiation"), ("mass of the ship", f"{p['mass'] / 1000:,.0f} t", "ship"))))
    kept = next((p for p in r["picks"] if p["id"] == "career"), None)
    lines.append("With this ship NASA's limit of radiation " + ("is kept by no journey." if not kept or kept.get("none") else f"can be kept, by a journey such as “{kept['name']}”."))
    lines.append(t.fact("NASA's limit of radiation for a whole career", "600 mSv", "Published", "NASA-STD-3001", say="limit"))
    return "\n".join(lines)


def step_schema(t: Talk) -> dict[str, Any]:
    """The forms in which the model can choose its next step."""
    def tool(name: str, **args: Any) -> dict[str, Any]:
        return {"type": "object", "additionalProperties": False, "required": ["do", *args], "properties": {"do": {"const": name}, **args}}
    text = {"type": "string", "maxLength": 80}
    out = [tool("answer"), tool("look_up", query=text), tool("trust", query=text), tool("principles", query=text), tool("sheet", sheet=SHEET), tool("ways", drive={"enum": ["chemical", "nuclear"]}, soil={"type": "number"})]
    if t.machine:
        out += [tool("read_machine"), tool("what_if", block=text, value=text, to={"type": "number"}), tool("invent")]
    return {"anyOf": out}


ABOUT = (  # questions whose first step needs no model
    (re.compile(r"\bmars\b", re.I), re.compile(r"\b(?:ways?|journeys?|trips?|travel\w*|voyages?|radiation|dose|departure|return|round trip)\b", re.I), {"do": "ways", "drive": "nuclear", "soil": 75.0}),
    (re.compile(r"\bcortexa\b|\bcalculat\w+\b|\byou\b", re.I), re.compile(r"\bhow (?:well|good|exact\w*|accurate\w*|precise\w*|reliable|trustworthy)\b|\btrust\b", re.I), {"do": "trust"}),
)
OPEN = re.compile(r"\b(?:this|the|my) (?:open )?machine\b", re.I)


def first(t: Talk) -> dict[str, Any] | None:
    """The first step, where the question itself says which one it is."""
    for a, b, step in ABOUT:
        if a.search(t.said) and b.search(t.said):
            return step | ({"query": " ".join(w for w in re.findall(r"[A-Za-z0-9]+", t.said) if w.lower() not in PLAIN)[:80]} if step["do"] == "trust" else {})
    if t.machine and OPEN.search(t.said) and not re.search(r"\bif\b|\d", t.said):
        return {"do": "read_machine"}
    return None


PLAIN = set("how well good exact exactly accurate accurately precise precisely reliable trustworthy trust does do can i you is are the a an of on in for to and cortexa calculate calculates calculated calculation calculations your".split())


TOLD = f"""You choose one step at a time, as JSON:
- look_up: the register of the space industry on 31 December 2026 (rockets, landers, suits, stations, engines, technologies, agencies). query: one name, or two or three words.
- trust: use it when the owner asks how good, how exact or how trustworthy Cortexa is. query: the subject, for example landings Mars.
- principles: principles of engineering that solve a kind of problem (keep warm, get rid of heat, store energy, get oxygen).
- sheet: proposes an empty sheet for a new machine from what the owner wants: what must be served, kept warm or made, where, and how long. Use it when the owner wants to invent, build or design something. Copy the owner's figures exactly. Take 0 where nothing was said about electricity, battery or greatest weight. Places: {', '.join(f'{k} ({v["name"]})' for k, v in PLACES.items())}. A lunar night lasts 354 hours.
- ways: use it for every question about journeys to Mars: when to go, how long, which radiation, which ship. It goes through all of them until 2042. soil: g/cm2 over the house on Mars, 0 or 75.
- read_machine: what the open machine does, what limits it, what it weighs. Only if one is open.
- what_if: one value of the open machine changed and calculated again. Only if one is open.
- invent: offers to let the second mind invent from the goal of the open machine. Only if one is open.
- answer: enough is known; the answer is written next. Choose it as soon as the question can be answered; never look up the same thing twice.
Look up or calculate before you answer whenever a figure or a fact about real hardware is asked for."""


def run(t: Talk, step: dict[str, Any]) -> tuple[str, str]:
    """What Cortexa says to the model, and what the owner is told meanwhile."""
    k = step["do"]
    if k == "look_up":
        near = sorted(((sum(w[:6] in f"{p.name} {p.says}".lower() for w in re.findall(r"[a-z]{4,}", step["query"].lower())), p) for p in PRINCIPLES), key=lambda r: -r[0])[0]
        return look_up(t, step["query"]) + (f"\nA principle that may bear on it: {near[1].name}: {near[1].says}" if near[0] >= 2 else ""), f"looked up “{step['query']}” in the register"
    if k == "trust":
        return trust(t, step["query"]), f"compared “{step['query']}” with reality"
    if k == "principles":
        return principles(t, step["query"]), f"went through the principles for “{step['query']}”"
    if k == "read_machine":
        return read_machine(t), "calculated the open machine and moved each of its values"
    if k == "what_if":
        return what_if(t, step["block"], step["value"], float(step["to"])), f"calculated {step['block']} with another {step['value'].lower()}"
    if k == "sheet":
        return sheet(t, step["sheet"]), "drew up a sheet"
    if k == "invent":
        return offer_invent(t), "offers to invent"
    if k == "ways":
        return ways(t, step["drive"], float(step["soil"])), "went through every journey to Mars until 2042"
    return "", ""


__all__ = ["PROCESSES", "TOLD", "Talk", "first", "run", "step_schema"]
