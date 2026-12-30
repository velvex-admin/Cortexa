"""Talking with the second mind: what the model may write, what Cortexa makes of it, and that nothing happens without the owner (D-131)."""

from __future__ import annotations

import json
import re

import pytest
from conftest import needs_data

from cortexa.industry.register import register
from cortexa.laboratory import known, machine
from cortexa.talk import dialog, tools, words
from cortexa.talk.packs import PACKS


class Puppet:
    """Stands in for the language model: gives the steps and the answer it was told."""

    def __init__(self, *lines):
        self.lines, self.asked = list(lines), []

    def ask(self, messages, *, schema=None, grammar="", most=0):
        self.asked.append((messages, schema, grammar))
        x = self.lines.pop(0)
        return json.dumps(x) if isinstance(x, dict) else x


def talk(said, m=None, ways=None):
    return tools.Talk(said, register(), lambda: [{"subject": "Falcon 9", "name": "Power of its sound", "unit": "dB", "real": 195.4, "calculated": 195.0, "agrees": True, "source": "BYU", "note": ""}], m, ways)


def test_the_grammar_has_no_digits():
    facts = [{"id": "F1", "text": "a", "value": "5 t", "label": "Published"}]
    g = words.grammar(facts, ["Falcon 9", "CO2"])
    assert not re.search(r"0-9|\\d", g) and "[^" not in g and '"{F1}"' in g and '"Falcon 9"' in g and '"{F2}"' not in g
    assert words.names("Falcon 9 and CO2, not 12 or 30 kg; Artemis III") == ["Falcon 9", "CO2"]
    payload = [{"id": "F1", "text": "Falcon 9: payload to low Earth orbit", "value": "22.8 t", "label": "Published"}, {"id": "F2", "text": "Falcon Heavy: lift-off mass", "value": "1,420 t", "label": "Published"}]
    pieces, rests, out = words.filled("Falcon 9 has a payload to low Earth orbit of {F1}. Falcon Heavy carries {F2} to orbit. That is roughly one-eighth of its mass. It lands on legs.", payload)
    assert rests and out == 1 and [p["named"] for p in pieces if "fact" in p] == [False, True]  # a figure in the wrong place shows its name
    assert "1,420 t (Falcon Heavy: lift-off mass)" in words.plain(pieces) and "eighth" not in words.plain(pieces)
    assert [p["text"].strip() for p in pieces if p.get("loose")] == ["It lands on legs."]
    assert words.plain(words.filled("It has a lift-off mass of {F2}  tonnes, Falcon Heavy.", payload)[0]) == "It has a lift-off mass of 1,420 t, Falcon Heavy."
    pieces, _, out = words.filled("It agrees. The load in ical mass was ical mass was ical mass was ical mass was ical mass was", payload)
    assert out == 1 and words.plain(pieces) == "It agrees."
    assert words.plain(words.filled("It agrees. Falcon 9 lifts {F1} and then it", payload)[0]) == "It agrees."
    assert not words.SPOKEN.search("Two stages lift it.") and words.SPOKEN.search("It takes twelve days.") and words.SPOKEN.search("tenfold")


def test_a_turn_looks_up_and_answers_with_figures_of_the_register():
    e = Puppet({"do": "look_up", "query": "Falcon 9"}, {"do": "answer"}, "It carries {F1}.")
    r = dialog.turn(e, talk("What can Falcon 9 carry?"), [])
    assert r["out"] == 0
    assert r["rests"] and r["did"] == ["looked up “Falcon 9” in the register"]
    f = r["facts"][0]
    assert f["go"] == {"entry": "falcon-9"} and f["source"] and re.search(r"\d", f["value"]) and f["value"] in r["text"]
    assert e.asked[0][1]["anyOf"] and "{F1}" in e.asked[2][2]  # steps in fixed forms, the answer by the grammar


def test_it_reads_and_changes_the_open_machine_without_saving():
    m = {"id": "x", "name": "Small reactor", "plan": machine.clean(known.kilopower())}
    before = json.dumps(m["plan"])
    said = tools.read_machine(t := talk("What limits it?", m))
    assert "Small reactor" in said and "is LIMITED by" in said and any(f["text"].startswith("What it would weigh") for f in t.facts)
    said = tools.what_if(t, "Radiator", "area", 10.0)
    assert "NOT reached" in said and json.dumps(m["plan"]) == before
    assert "NOT reached" in tools.what_if(t, "Kilopower", "radiator_area in m²", 10.0) and "There is no such value" in tools.what_if(t, "Sails", "area", 10.0)
    assert "read_machine" not in json.dumps(tools.step_schema(talk("x"))) and "read_machine" in json.dumps(tools.step_schema(t))


def test_plain_questions_need_no_model_for_their_first_step():
    m = {"id": "m", "name": "Kilopower", "plan": machine.clean(known.kilopower())}
    assert tools.first(talk("Which ways to Mars keep the radiation below the limit of NASA?"))["do"] == "ways"
    how = tools.first(talk("How well does Cortexa calculate landings on Mars?"))
    assert how["do"] == "trust" and how["query"] == "landings Mars"
    assert tools.first(talk("What limits this machine?", m)) == {"do": "read_machine"} and tools.first(talk("What limits this machine?")) is None
    assert tools.first(talk("What happens to the machine if its radiator has only 20 m2?", m)) is None
    assert tools.first(talk("How much can Falcon 9 carry?")) is None and tools.first(talk("I want to keep a box warm on Mars")) is None


def test_a_sheet_is_a_proposal_and_names_what_was_assumed():
    t = talk("Keep a box of 30 kg warm for 354 hours with less than 60 kg")
    said = tools.sheet(t, {"name": "Box", "place": "moon-middle", "hours": 354, "power_w": 0, "store_wh": 0, "warm": {"name": "Box", "kg": 30, "at_least_c": -20, "at_most_c": 40, "loses_w_per_k": 0.1}, "make": None, "most_kg": 60})
    o = t.offers[0]
    assert o["kind"] == "sheet" and "not created yet" in said
    yours = {r["text"]: r["yours"] for r in o["rows"]}
    assert yours["Mass of Box"] and yours["It may weigh at most"] and not yours["It may cool to"]
    assert o["plan"]["most_kg"] == 60 and machine.answer(o["plan"])["goals"]
    assert "no goal" in tools.sheet(t, {"name": "", "place": "mars", "hours": 24, "power_w": 0, "store_wh": 0, "warm": None, "make": None, "most_kg": 0})


def test_trust_and_nonsense():
    t = talk("How good is the sound?")
    assert "agrees within its tolerance" in tools.trust(t, "sound Falcon") and "No comparison" in tools.trust(t, "zebra")
    assert "nothing" in tools.look_up(t, "qqqq zzzz")
    assert "A sail for sunlight" in tools.run(t, {"do": "look_up", "query": "solar sail sunlight"})[0]
    assert all(re.fullmatch(r"[0-9a-f]{64}", p.sha256) and p.url.startswith("https://huggingface.co/") and re.search(r"/resolve/[0-9a-f]{40}/", p.url) for p in PACKS.values())


@needs_data
def test_a_talk_over_the_server(client):
    project = client.get("/api/projects").json()[0]["id"] if client.get("/api/projects").json() else client.post("/api/projects", json={"name": "Talks"}).json()["id"]
    s = client.app.state.services.talks
    id = client.post("/api/talks", json={"project_id": project}).json()["id"]
    a = client.get("/api/talks/about").json()
    assert {p["id"] for p in a["packs"]} == {"small", "large"} and a["ready"] in (None, "small", "large")
    if not a["ready"]:
        assert client.post(f"/api/talks/{id}", json={"text": "Hello"}).status_code == 400
    t = talk("x")
    tools.sheet(t, {"name": "Lamp", "place": "moon-ridge", "hours": 100, "power_w": 20, "store_wh": 0, "warm": None, "make": None, "most_kg": 0})
    s._add(id, {"who": "owner", "text": "A lamp of 20 W"})
    s._add(id, {"who": "mind", "text": "Here.", "offers": t.offers})
    made = client.post(f"/api/talks/{id}/take", json={"turn": 1, "number": 0}).json()["machine"]
    m = client.get(f"/api/laboratory/machines/{made}").json()
    assert m["name"] == "Lamp" and m["plan"]["goals"] and client.get(f"/api/talks/{id}").json()["machine"]["id"] == made
    assert client.get(f"/api/talks?project_id={project}").json()[0]["turns"] == 2
    client.post(f"/api/talks/{id}/away")
    assert client.get(f"/api/talks?project_id={project}").json() == []


def test_the_program_that_runs_it_ends_with_it(tmp_path):
    from cortexa.core.errors import Unavailable
    from cortexa.talk.engine import Engine
    e = Engine(tmp_path / "none", tmp_path / "log")
    with pytest.raises(Unavailable):
        e.start(tmp_path / "model", 1)
    assert not e.running
    e.stop()


def test_the_runner_leaves_when_its_parent_is_another(tmp_path):
    import subprocess
    import sys
    from cortexa.talk import runner
    r = subprocess.run([sys.executable, runner.__file__, str(tmp_path), "none", "1", "1", "1", "1"], capture_output=True, timeout=20)
    assert r.returncode == 0 and not r.stdout and not r.stderr


PRETEND = """
import http.server, threading, time
class CommonParams:
    def __init__(self): self.model, self.cpuparams, self.cpuparams_batch = type("M", (), {})(), type("C", (), {})(), type("C", (), {})()
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers()
    def log_message(self, *a): pass
class Server:
    def __init__(self, p):
        time.sleep(1.5)  # a model takes its time
        self.listening_address = "here"
        s = http.server.HTTPServer(("127.0.0.1", p.port), H); threading.Thread(target=s.serve_forever, daemon=True).start()
"""


def test_the_model_is_not_taken_away_while_it_starts_nor_after_an_answer(tmp_path, monkeypatch):
    import threading
    import time

    from cortexa.talk import engine

    (tmp_path / "program").mkdir()
    (tmp_path / "program" / "xllamacpp.py").write_text(PRETEND)
    monkeypatch.setattr(engine, "IDLE", 1.0)  # shorter than the start takes
    e = engine.Engine(tmp_path / "program", tmp_path / "log")
    one = threading.Thread(target=lambda: e.start(tmp_path / "model", 0))
    one.start()
    while one.is_alive():
        e.rest()  # as the server does every 30 seconds
        time.sleep(0.05)
    time.sleep(0.4)  # the thread that began it has ended
    assert e.running, (tmp_path / "log").read_text()
    time.sleep(1)
    e.rest()
    assert not e.running  # and when nobody talks, its memory is given back
