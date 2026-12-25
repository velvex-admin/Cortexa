"""A result as a file for others: a report that any browser opens, tables, the conditions, and everything needed to calculate it again (D-90).

The file names neither the owner nor the computer.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import zipfile
from html import escape
from typing import Any

from cortexa.evidence.repeat import CONTENT

STYLE = """
:root{color-scheme:light}body{font:15px/1.5 system-ui,sans-serif;color:#1b1f24;background:#fff;max-width:60rem;margin:2.5rem auto;padding:0 1.25rem}
h1{font-size:1.7rem;line-height:1.2;margin:0 0 .3rem}h2{font-size:1.2rem;margin:2.2rem 0 .6rem;border-bottom:1px solid #d6dbe1;padding-bottom:.25rem}h3{font-size:1rem;margin:1.4rem 0 .4rem}
table{border-collapse:collapse;width:100%;margin:.4rem 0 1rem;font-size:.87rem}th,td{text-align:left;vertical-align:top;padding:.3rem .6rem .3rem 0;border-bottom:1px solid #e6e9ed}th{font-weight:600;color:#4a5360}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}.quiet{color:#59626e}.box{border:1px solid #c9cfd6;border-left:4px solid #59626e;padding:.7rem 1rem;margin:1rem 0}
.good{color:#156b32}.bad{color:#a4161a}.open{color:#7a4b00}ul{padding-left:1.2rem}code{font-size:.85em;word-break:break-all}@media print{body{margin:0;max-width:none}h2{break-after:avoid}tr{break-inside:avoid}}
"""
ANSWER = {"holds": ("good", "Holds"), "fails": ("bad", "Does not hold"), "no_answer": ("open", "No answer")}


def said(x: Any) -> str:
    if x is None or x == "":
        return "–"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int | float):
        return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.4g}"
    return str(x)


def per_cent(x: Any) -> str:
    return "–" if x is None else f"{x * 100:.0f} %"


def table(heads: list[str], rows: list[list[Any]], numbers: tuple[int, ...] = ()) -> str:
    """Cells may carry marks of their own if they are given as ('html', text)."""
    def cell(i: int, x: Any) -> str:
        return f"<td{' class=n' if i in numbers else ''}>{x[1] if isinstance(x, tuple) else escape(said(x))}</td>"
    return "<table><thead><tr>" + "".join(f"<th>{escape(h)}</th>" for h in heads) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(cell(i, x) for i, x in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table>"


def bullets(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{escape(i)}</li>" for i in items) + "</ul>"


def mark(verdict: str) -> tuple[str, str]:
    kind, word = ANSWER.get(verdict, ANSWER["no_answer"])
    return "html", f"<strong class={kind}>{word}</strong>"


def _checks(checks: list[dict[str, Any]]) -> str:
    state = {True: ("html", "<span class=good>holds</span>"), False: ("html", "<span class=bad>does not hold</span>"), None: ("html", "<span class=open>cannot be answered</span>")}
    return table(["Point", "Answer", "To spare", "What was found"], [[k["name"], state[k["passes"]], per_cent(k["margin"]), k["text"]] for k in checks], (2,))


def _ranges(m: dict[str, Any]) -> str:
    names = {s["id"]: s["name"] for s in m["inputs"]}
    out = table(["Uncertain value", "Unit", "Value", "Lowest", "Highest", "Reason for the width"], [[s["name"], s["unit"], s["value"], s["low"], s["high"], s["why"]] for s in m["inputs"]], (2, 3, 4))
    for c in m["cases"]:
        out += f"<h3>{escape(c['name'])}: holds in {c['holds'] * 100:.0f} % of {m['combinations']} combinations</h3>"
        out += table(["Point", "Holds in", "To spare with single values", "To spare in nine of ten combinations", "Depends most on"],
                     [[k["name"], per_cent(k["holds"]), per_cent(k["single"]), "–" if not k["range"] else f"{per_cent(k['range'][0])} to {per_cent(k['range'][2])}", ", ".join(names.get(s["input"], s["input"]) for s in k["swings"][:3]) or "–"] for k in c["checks"]], (1, 2, 3))
    return out


def _record(r: dict[str, Any]) -> str:
    m, out = r["metrics"], f"<h3>{escape(r['title'])}</h3><p>{mark(r['verdict'])[1]}. {escape(r['summary'])} <span class=quiet>Calculated on {escape(r['created_at'][:10])} with Cortexa {escape(r['program'])}.</span></p>"
    if r["kind"] == "proving":
        for c in m["cases"]:
            out += f"<p class=quiet>{escape(c['name'])}. {escape(c.get('note') or '')}</p>" + _checks(c["checks"])
    elif r["kind"] == "ranges":
        out += _ranges(m)
    elif r["kind"] == "review":
        word = {"met": ("html", "<span class=good>met</span>"), "action": ("html", "<span class=open>to settle</span>"), "open": ("html", "<span class=bad>open</span>")}
        out += table(["Point", "State"], [[p["text"], word[p["state"]]] for p in m["points"]])
    elif r["kind"] == "operation":
        out += _checks(m["checks"])
    elif r["kind"] == "flight":
        out += table(["Figure", "Value"], [[k.replace("_", " "), v] for k, v in m["headline"].items()], (1,))
    again = r.get("again")
    if again:
        out += f"<p class=quiet>Calculated again when this file was made: {again['compared']} figures compared, {'all the same' if again['same'] else str(len(again['differing'])) + ' differ'}.</p>"
        if not again["same"]:
            out += table(["Figure", "In the record", "Now"], [[d["point"], d["then"], d["now"]] for d in again["differing"]], (1, 2))
    return out


def report(c: dict[str, Any]) -> str:
    about, ran = c["about"], [r for r in c["records"] if r["kind"] in ("proving", "ranges", "operation", "flight")]
    body = f"<h1>{escape(c['title'])}</h1><p class=quiet>{escape(about['line'])}</p>"
    if about.get("purpose"):
        body += f"<p>{escape(about['purpose'])}</p>"
    body += ("<div class=box><strong>What this is.</strong> A calculation made with Cortexa, a private program. Nothing was built or tested in reality. No agency and no company has seen, approved or certified anything in it. "
             "How far it can be trusted, and what it leaves out, stands below.</div>")
    body += "<h2>Result</h2>" + table(["Test", "Answer", "In words"], [[r["title"], mark(r["verdict"]), r["summary"]] for r in ran])
    if about.get("standing"):
        body += f"<p>{escape(about['standing'])}</p>"
    body += "<h2>What it leaves out</h2>" + bullets(c["limits"]) + "<h2>What is assumed</h2>" + bullets(c["assumptions"])
    body += f"<h2>How far it can be trusted</h2><p>By the eleven factors of {escape(c['standard'])}, each from 0 (insufficient evidence) to 4. The levels were given by Cortexa itself. The standard asks that they are not combined into one figure.</p>"
    body += table(["Factor", "Level", "Reason", "What would raise it"], [[f["name"], f["level"], f["why"], f["raise"]] for f in c["trust"]], (1,))
    if c["comparisons"]:
        good = sum(1 for x in c["comparisons"] if x["agrees"])
        body += f"<h2>Comparisons with reality</h2><p>{good} of {len(c['comparisons'])} published cases for this kind of calculation agree within the stated limit.</p>"
        body += table(["What", "Unit", "Published", "Calculated", "Allowed difference", "Source"], [[x["name"], x["unit"], x["real"], x["calculated"], x["allowed"], x["source"] + (f" {x['note']}" if x["note"] else "")] for x in c["comparisons"]], (2, 3, 4))
    body += "<h2>Values that went in</h2>" + table(["Value", "", "Unit", "Kind", "Source"], [[v["name"], v["value"], v["unit"], v["basis"], v["source"]] for v in c["values"]], (1,))
    body += "<h2>The tests in full</h2>" + "".join(_record(r) for r in c["records"])
    body += ("<h2>How to calculate it again</h2><p>The file <code>" + CONTENT + "</code> beside this report holds every value and, for each test, the exact conditions. There are two ways.</p><ol>"
             "<li>With Cortexa: open Evidence, choose “Check a file”, and give the whole ZIP file. In a terminal: <code>cortexa repeat FILE.zip</code>. Every figure is calculated again and compared; differences are listed one by one.</li>"
             "<li>Without Cortexa: the folder <code>conditions</code> holds light, temperatures, pressure and wind through the time of each test as tables, <code>values.csv</code> the values that went in, <code>results.csv</code> what came out.</li></ol>"
             f"<p>Made with Cortexa {escape(c['program'])}. Figures count as the same when they differ by less than one part in ten thousand.</p>")
    if c.get("data"):
        body += "<h3>Fingerprints of the data (SHA-256)</h3>" + table(["File", "Fingerprint"], [[k, ("html", f"<code>{escape(str(v))}</code>")] for k, v in c["data"].items()])
    return f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width'><title>{escape(c['title'])}</title><style>{STYLE}</style></head><body>{body}</body></html>"


def sheet(heads: list[str], rows: list[list[Any]]) -> str:
    """A table as text. A cell that a spreadsheet would take for a formula is marked as text."""
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(heads)
    w.writerows([[f"'{x}" if isinstance(x, str) and x[:1] in "=+-@\t\r" else "" if x is None else x for x in r] for r in rows])
    return f.getvalue()


def plain(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").lower()[:60] or "result"


def results(c: dict[str, Any]) -> list[list[Any]]:
    out: list[list[Any]] = []
    for r in c["records"]:
        for case in r["metrics"].get("cases") or ([{"name": "", "checks": r["metrics"]["checks"]}] if r["kind"] == "operation" else []):
            out += [[r["title"], case["name"], k["name"], {True: "holds", False: "does not hold", None: "no answer"}[k["passes"]], k.get("margin", k.get("single")), k.get("hours"), k.get("text", f"holds in {k.get('holds', 0) * 100:.0f} % of the combinations")] for k in case["checks"]]
        if r["kind"] == "flight":
            out += [[r["title"], "", k, "", v, None, ""] for k, v in r["metrics"]["headline"].items()]
    return out


def tables(c: dict[str, Any]) -> dict[str, str]:
    """The conditions of every case, one table each."""
    heads = {"t": "seconds", "pressure": "pressure_pa", "air": "air_k", "wind": "wind_ms", "ground": "ground_k", "sky": "heat_from_sky_w_m2", "beam": "sunlight_straight_w_m2", "spread": "sunlight_spread_w_m2", "sun": "height_of_sun_deg", "cells": "share_for_cells"}
    out: dict[str, str] = {}
    for n, r in enumerate(c["records"], 1):
        kept = r.get("sealed")
        courses = [(k["name"], k["course"]) for k in kept] if isinstance(kept, list) else [(r["title"], kept["course"])] if r["kind"] == "operation" and kept else []
        for i, (name, course) in enumerate(courses, 1):
            columns = [k for k in heads if course.get(k) is not None]
            out[f"conditions/{n:02d}-{i:02d}-{plain(name)}.csv"] = sheet([heads[k] for k in columns], [list(x) for x in zip(*(course[k] for k in columns), strict=True)])
    return out


def pack(c: dict[str, Any]) -> bytes:
    files: dict[str, str] = {
        "report.html": report(c), CONTENT: json.dumps(c, separators=(",", ":"), allow_nan=False, ensure_ascii=False),
        "values.csv": sheet(["value", "", "unit", "kind", "source"], [[v["name"], v["value"], v["unit"], v["basis"], v["source"]] for v in c["values"]]),
        "results.csv": sheet(["test", "case", "point", "answer", "to_spare", "hours", "in_words"], results(c)), **tables(c)}
    files["SHA256SUMS"] = "".join(f"{hashlib.sha256(t.encode()).hexdigest()}  {name}\n" for name, t in files.items())
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 31, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)
    return out.getvalue()
