"""One turn of a talk: steps in fixed forms, then an answer without digits, into which Cortexa puts the figures (D-131)."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.talk import tools, words
from cortexa.talk.engine import Engine

STEPS = 3  # before it must answer
KEPT = 8  # turns of the talk that it still sees
SELF = """You are the second mind of Cortexa, a private program in which its owner studies the space industry of 31 December 2026 and invents hardware for the Moon and Mars. You think along like an experienced engineer: you ask what is really needed, name what is weak, and say plainly when something will not work.
Rules:
1. Formal and direct. No praise, no filler, no exclamation marks.
2. You know no figures. Only Cortexa calculates.
3. Never say that anything is safe, certified or approved.
4. If something is not in the facts, say that it is your general knowledge and not checked."""
WRITE = """Now write the answer to the owner in plain sentences, at most eighty words. No lists, no headings.
Wherever a figure belongs, write the name of its fact in braces, for example: The rocket lifts {F1}. You cannot write digits. The braces already hold the unit.
Each fact is what its line says and nothing else: a lift-off mass is no payload. Leave out every fact that the question does not ask for. If the facts do not answer the question, say so.
Never compare by words such as half, twice or a third; a sentence with such a word is struck out."""
WHOLE = 9000  # characters of what the tools said that are kept


def turn(engine: Engine, t: tools.Talk, history: list[dict[str, Any]], tell: Callable[[str], None] = lambda _: None) -> dict[str, Any]:
    """`history`: earlier turns, each with `who` and `text`."""
    here = f"Open machine: “{t.machine['name']}”." if t.machine else "No machine is open."
    messages = [{"role": "system", "content": f"{SELF}\n\n{tools.TOLD}"}]
    for h in history[-KEPT:]:
        messages.append({"role": "user" if h["who"] == "owner" else "assistant", "content": h["text"][:1500]})
    if len(messages) > 1 and messages[-1]["role"] == "user":
        messages.pop()
    seen, done = "", []
    ask = f"{here}\n\nThe owner says: {t.said}"
    for n in range(STEPS):
        tell("It considers what to look at" if n == 0 else "It considers what is still missing")
        now = [*messages, {"role": "user", "content": f"{ask}\n\n" + (f"Known so far:\n{seen}\n\n" if seen else "") + "Your next step?"}]
        try:
            step = (tools.first(t) if n == 0 else None) or json.loads(engine.ask(now, schema=tools.step_schema(t), most=500))
        except json.JSONDecodeError:
            break
        if step.get("do") == "answer" or any(d["step"] == step for d in done):
            break
        tell({"look_up": "It looks into the register", "trust": "It looks at the comparisons with reality", "read_machine": "It calculates the machine", "what_if": "It calculates the change", "ways": "It goes through the journeys to Mars", "sheet": "It draws up a sheet"}.get(step["do"], "It looks into its principles"))
        try:
            said, did = tools.run(t, step)
        except CortexaError as e:
            said, did = e.message, ""
        done.append({"step": step, "did": did})
        seen = f"{seen}\n[{step['do']}]\n{said}".strip()[-WHOLE:]
        if t.offers:
            break
    if t.offers:  # what a proposal says is known; no model needs to put it into words
        o = t.offers[-1]
        text = ("I have drawn up a sheet from what you said. Only what must be served stands on it; how it is done is still open. " + ("Some figures are my assumptions; they are marked. Correct them on the bench if they are wrong. " if any(not r["yours"] for r in o["rows"]) else "")
                + "Lay it on the bench, and the second mind can invent from it.") if o["kind"] == "sheet" else f"I can invent from the goal of “{o['name']}”, block by block and without a recipe. It seeks the lightest machine that holds."
        return {"pieces": [{"text": text}], "text": text, "rests": True, "out": 0, "did": [d["did"] for d in done if d["did"]], "facts": [], "offers": t.offers}
    tell("It writes")
    allowed = words.names(t.said, seen, *[h["text"] for h in history[-4:]])
    now = [*messages, {"role": "user", "content": f"{ask}\n\n" + (f"Known:\n{seen}\n\n" if seen else "Nothing was looked up.\n\n") + WRITE}]
    text = engine.ask(now, grammar=words.grammar(t.facts, allowed), most=260).strip()
    pieces, rests, out = words.filled(text, t.facts)
    if not pieces:
        pieces = [{"text": "What I had to say rested on figures that nobody has calculated. Ask more narrowly, or for one thing at a time.", "loose": True}]
    used = {p["fact"]["id"] for p in pieces if "fact" in p}
    return {"pieces": pieces, "text": words.plain(pieces), "rests": rests, "out": out, "did": [d["did"] for d in done if d["did"]], "facts": [f for f in t.facts if f["id"] in used], "found": t.facts[:30], "offers": t.offers}
