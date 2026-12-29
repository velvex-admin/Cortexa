"""What the model may write, and what is made of it (D-131).

In its answers it cannot write a digit: the grammar has none. Where a figure belongs it names a fact, {F3}, and Cortexa puts the figure in, with where it comes from.
Names that hold a digit, such as Falcon 9, are allowed only if they stand in the question or in a fact.
"""

from __future__ import annotations

import re
from typing import Any

# words that are figures in disguise: a sentence with one of them is not shown, because nobody has calculated it
SPOKEN = re.compile(r"\b(?:half|halves|thirds?|quarters?|fourths?|fifths?|sixths?|sevenths?|eighths?|ninths?|tenths?|hundredths?|thousandths?|twice|thrice|double[sd]?|triple[sd]?|(?:\w+)?fold|dozens?|hundreds?|thousands?|millions?|billions?|trillions?|(?:fif|six|seven|eigh|nine)teen|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-\w+)?|per ?cent|percent(?:age)?|"
                    r"(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-\w+)? (?:times|kilograms?|kilometres?|metres?|tonnes?|tons?|watts?|kilowatts?|hours?|days?|years?|degrees?|seconds?|minutes?))\b", re.IGNORECASE)
NAMES = re.compile(r"(?<![\w.,])(?:[A-Z][\w'-]*(?:[ -][A-Z][\w'-]*)*[ -]\d+[A-Za-z]?(?:\.\d+)?[A-Za-z]?|[A-Za-z]{1,6}\d+[A-Za-z0-9]*)(?![\w])")


WORD = 'word ::= [A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff ,.;:()?!/\u2019\u201c\u201d\'"\\n-]'  # letters and stops, nothing with which a figure could be drawn


def names(*texts: str) -> list[str]:
    """Names with a digit in them: Falcon 9, CO2, Ariane 6."""
    out: list[str] = []
    for t in texts:
        for m in NAMES.finditer(t):
            if m[0] not in out and not re.fullmatch(r"F\d+", m[0]):
                out.append(m[0])
    return out[:60]


def _quoted(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def grammar(facts: list[dict[str, Any]], allowed: list[str]) -> str:
    refs = " | ".join(_quoted(f"{{{f['id']}}}") for f in facts)
    known = " | ".join(_quoted(n) for n in sorted(allowed, key=len, reverse=True))
    parts = ["word", *(["ref"] if refs else []), *(["name"] if known else [])]
    return "\n".join([f"root ::= part{{1,900}}", f"part ::= {' | '.join(parts)}", WORD, *([f"ref ::= {refs}"] if refs else []), *([f"name ::= {known}"] if known else [])])


UNITS = re.compile(r"^\s*(?:kilograms?|kg|tonnes?|tons?|t|metres?|meters?|m|kilometres?|km|seconds?|s|minutes?|hours?|h|days?|watts?|W|kilowatts?|kW|watt-hours?|kilowatt-hours?|Wh|kWh|degrees(?: Celsius)?|Celsius|kelvins?|K|millisieverts?|mSv|decibels?|dB)\b(?=[\s.,;)]|$)")


LOOP = re.compile(r"(\b[^{}]{4,60}?)\1{2,}")  # small models sometimes fall into saying the same again and again


def _key(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2]


def fits(fact: dict[str, Any], sentence: str) -> bool:
    """Whether the sentence says itself what the figure is. If not, its name is written behind it, so that a figure in the wrong place shows itself."""
    said = set(_key(sentence))
    want = _key(fact.get("say") or fact["text"])
    return bool(want) and sum(any(w[:5] == s[:5] for s in said) for w in want) >= 0.75 * len(want)


def filled(text: str, facts: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], bool, int]:
    """The answer in pieces: words, and facts in their places. Whether it rests on any fact, and how many sentences were taken out because they held a figure of nobody."""
    by = {f["id"]: f for f in facts}
    pieces: list[dict[str, Any]] = []
    out = 0
    for sentence in re.findall(r".+?(?:[.?!](?=\s|$)|\n|$)\s*", re.sub(r" {2,}", " ", text), re.DOTALL):
        if SPOKEN.search(sentence) or LOOP.search(sentence):
            out += 1
            continue
        held = [by[x] for x in re.findall(r"\{(F\d+)\}", sentence) if x in by]
        sentence = re.sub(r"\bday (?=\{(F\d+)\})", lambda m: "" if by.get(m[1], {}).get("value", "").startswith("day") else m[0], sentence)
        for bit in re.split(r"(\{F\d+\})", sentence):
            m = re.fullmatch(r"\{(F\d+)\}", bit)
            if m and m[1] in by:
                pieces.append({"fact": by[m[1]], "named": not fits(by[m[1]], sentence)})
            elif bit:
                if pieces and "fact" in pieces[-1]:  # the figure brings its unit; the model likes to say it again
                    bit = re.sub(UNITS, "", bit, count=1)
                if bit:
                    pieces.append({"text": bit, **({} if held else {"loose": True})})
    # what was cut off in the middle of a sentence says nothing
    while pieces and "text" in pieces[-1] and not re.search(r"[.?!:]\s*$", pieces[-1]["text"]):
        cut = re.search(r"^.*[.?!](?=\s)", pieces[-1]["text"], re.DOTALL)
        if cut:
            pieces[-1]["text"] = cut[0]
            break
        pieces.pop()
        while pieces and "fact" in pieces[-1]:
            pieces.pop()
    return pieces, any("fact" in p for p in pieces), out


def plain(pieces: list[dict[str, Any]]) -> str:
    return "".join(p["text"] if "text" in p else p["fact"]["value"] + (f" ({p['fact']['text']})" if p.get("named") else "") for p in pieces).strip()


def numbers(text: str) -> set[float]:
    """Every number that the owner has written."""
    out = set()
    for x in re.findall(r"-?\d+(?:[.,]\d+)?", text.replace("−", "-")):
        out.add(float(x.replace(",", ".")))
    for x in re.findall(r"\d{1,3}(?:,\d{3})+", text):
        out.add(float(x.replace(",", "")))
    small = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100, "thousand": 1000}
    out |= {float(v) for k, v in small.items() if re.search(rf"\b{k}\b", text, re.IGNORECASE)}
    return out
