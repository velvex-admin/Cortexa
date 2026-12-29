"""Inventions, their versions and the path from idea to acceptance: nothing is skipped, and evidence belongs to one version."""

from __future__ import annotations

import sqlite3

import pytest
from conftest import needs_data

GOOD = {"strength": 420, "insulation": "fibre", "thickness": 10, "heater": 100, "oxygen": 1.1, "co2_capacity": 1.2}


def test_an_older_world_receives_the_new_tables(tmp_path):
    """A database of version 2.0's first form, with work in it, opens and keeps everything."""
    from alembic import command
    from cortexa.registry.db import Database
    from sqlalchemy import create_engine

    path = tmp_path / "old.sqlite"
    cfg = Database._alembic()
    engine = create_engine(f"sqlite:///{path}")
    with engine.connect() as c:
        cfg.attributes["connection"] = c
        command.upgrade(cfg, "0001")
        c.commit()
    engine.dispose()
    raw = sqlite3.connect(path)
    raw.execute("INSERT INTO project (id,name,created_at,updated_at) VALUES ('p','Kept','2026','2026')")
    raw.commit()
    raw.close()
    db = Database(path)
    assert db.migrated_from == "0001" and db.revision() == "0012"
    with db.begin() as tx:
        assert tx.need("project", "p")["name"] == "Kept" and tx.rows("invention") == [] and tx.rows("operation") == [] and tx.rows("thing") == [] and tx.rows("work") == []
    db.close()


def test_a_draft_remembers_where_each_value_comes_from(db, project):
    from cortexa.core.errors import Conflict, CortexaError
    from cortexa.proving import ledger

    with db.begin() as tx:
        i = ledger.create(tx, project["id"], "suit", "Suit A", "", "a7lb")
        o = i["draft"]["origins"]
        assert o["oxygen"]["basis"] == "measured" and o["oxygen"]["entry"] == "a7lb" and i["draft"]["values"]["pressure"] == pytest.approx(25.855)
        assert "co2_capacity" not in i["draft"]["values"]  # not published for Apollo: left empty, not guessed
        changed = ledger.change(tx, i["id"], values=i["draft"]["values"] | {"oxygen": 1.5})
        assert changed["draft"]["origins"]["oxygen"] == {"basis": "entered", "source": "You"} and changed["draft"]["origins"]["leak"]["basis"] == "measured"
        for bad in ({"oxygen": 1e9}, {"insulation": "magic"}, {"oxygen": "much"}):
            with pytest.raises(CortexaError):
                ledger.change(tx, i["id"], values=i["draft"]["values"] | bad)
        assert ledger.save(tx, i["id"], "first")["number"] == 1
        with pytest.raises(Conflict):
            ledger.save(tx, i["id"])
    with pytest.raises(Exception, match="cannot be changed"), db.begin() as tx:
        tx.sql("UPDATE invention_version SET message='x'")
    with pytest.raises(Exception, match="cannot be deleted"), db.begin() as tx:
        tx.sql("DELETE FROM invention")


def make(c, name="Mars suit", purpose="A light suit for eight hours of work outside at Jezero, with fibre in place of foil.", kind="suit", **values):
    pid = c.post("/api/projects", json={"name": "Proving", "description": ""}).json()["id"]
    i = c.post("/api/proving/inventions", json={"project_id": pid, "name": name, "purpose": purpose, "kind": kind}).json()
    c.put(f"/api/proving/inventions/{i['id']}", json={"values": i["draft"]["values"] | values})
    v = c.post(f"/api/proving/inventions/{i['id']}/versions", json={"message": "first"}).json()["versions"][0]
    return i["id"], v["id"]


@needs_data
def test_the_whole_path_in_its_order(client):
    c = client
    _, v = make(c, **GOOD)
    state = c.get(f"/api/proving/versions/{v}").json()
    assert state["standing"]["level"] == 2 and state["standing"]["next"] == "review-mcr"
    r = c.post(f"/api/proving/versions/{v}/tests", json={"step": "place"})
    assert r.status_code == 400 and "First: concept review" in r.json()["message"]
    able = [f for f in c.get(f"/api/proving/versions/{v}/facilities").json()]
    assert able[0]["able"] and any(not f["able"] and f["bars"] for f in able)
    expected = {"numbers": 3, "laboratory": 4, "conditions": 5, "facility": 6, "place": 7, "sequence": 8}
    for _ in range(20):
        s = c.get(f"/api/proving/versions/{v}").json()["standing"]
        if s["next"] == "mission":
            break
        if s["next"].startswith("review"):
            a = c.post(f"/api/proving/versions/{v}/reviews", json={"review": s["next"]}).json()
            assert a["metrics"]["answer"] != "not ready", (s["next"], a["metrics"]["points"])
        else:
            t = c.post(f"/api/proving/versions/{v}/tests", json={"step": s["next"], "facility": "jsc-chamber-b"}).json()
            assert t["verdict"] == "holds", (s["next"], t["assessment"]["summary"])
            assert c.get(f"/api/proving/versions/{v}").json()["standing"]["level"] == expected[s["next"]]
    s = c.get(f"/api/proving/versions/{v}").json()["standing"]
    assert s["level"] == 8 and s["next"] == "mission"
    # no real chamber has been asked, and nobody but Cortexa has judged: the record says so
    e = c.get(f"/api/proving/versions/{v}").json()["evidence"]
    assert len(e) == 12 and c.get(f"/api/tests/{e[0]['id']}").json()["assessment"]["limits"]


GOOD_ONES = {
    "rover": {"battery": 7000, "area": 6.5},
    "habitat": {"oxygen_kg": 900},
    "power": {"battery": 18000, "area": 48},
    "plant": {},
    "relay": {},
}


@needs_data
@pytest.mark.parametrize("kind", GOOD_ONES)
def test_every_kind_can_go_the_whole_way(client, kind):
    c = client
    i, v = make(c, name=kind, purpose="Shows that this kind of invention can be tested from its idea to its acceptance.", kind=kind, **GOOD_ONES[kind])
    place = next(f["id"] for f in c.get(f"/api/proving/versions/{v}/facilities").json() if f["able"])
    for _ in range(20):
        s = c.get(f"/api/proving/versions/{v}").json()["standing"]
        if s["next"] == "mission":
            break
        what = ("reviews", {"review": s["next"]}) if s["next"].startswith("review") else ("tests", {"step": s["next"], "facility": place})
        a = c.post(f"/api/proving/versions/{v}/{what[0]}", json=what[1]).json()
        assert a["verdict"] == "holds", (s["next"], a["assessment"]["summary"], a["metrics"].get("points"))
    assert s["level"] == 8 and s["next"] == "mission"
    row = c.get(f"/api/proving/versions/{v}/compare").json()["rows"]
    models = next(k for k in c.get("/api/proving").json()["kinds"] if k["id"] == kind)["models"]
    assert row[0]["id"] == v and len(row) == 1 + len(models) and all(r["said"] for r in row[1:])
    for m in models:  # and each real one can be the beginning of an invention
        n = c.post("/api/proving/inventions", json={"project_id": c.get("/api/projects").json()[0]["id"], "name": m["name"], "purpose": "", "kind": kind, "model": m["id"]})
        assert n.status_code == 200 and any(o.get("entry") == m["id"] for o in n.json()["draft"]["origins"].values()), n.text


@needs_data
def test_a_new_version_starts_from_nothing_and_a_bad_one_stops(client):
    c = client
    i, v = make(c, strength=420)
    assert c.post(f"/api/proving/versions/{v}/reviews", json={"review": "review-mcr"}).json()["verdict"] == "holds"
    now = c.get(f"/api/proving/inventions/{i}").json()
    c.put(f"/api/proving/inventions/{i}", json={"values": now["draft"]["values"] | {"battery": 20}})
    after = c.post(f"/api/proving/inventions/{i}/versions", json={"message": "tiny battery"}).json()
    new = after["versions"][0]
    assert new["number"] == 2 and new["next"] == "review-mcr" and after["versions"][1]["next"] == "numbers"
    c.post(f"/api/proving/versions/{new['id']}/reviews", json={"review": "review-mcr"})
    t = c.post(f"/api/proving/versions/{new['id']}/tests", json={"step": "numbers"}).json()
    assert t["verdict"] == "fails" and "battery" in t["assessment"]["summary"]
    s = c.get(f"/api/proving/versions/{new['id']}").json()["standing"]
    assert s["level"] == 2 and s["next"] == "numbers" and s["items"][3]["last"]["verdict"] == "fails"


@needs_data
def test_real_suits_beside_it_and_a_try_without_record(client):
    c = client
    _, v = make(c, **GOOD)
    out = c.get(f"/api/proving/versions/{v}/compare").json()
    rows = {r["id"]: r for r in out["rows"]}
    assert rows[v]["outcome"] == "within_limits" and all(rows[m]["outcome"] == "exceeds_limit" for m in ("a7lb", "emu", "xemu"))  # none was made for Mars
    assert "strength of its fabric" in rows["a7lb"]["said"] and not any(k["id"] == "strength" for k in rows["a7lb"]["checks"])
    kinds = c.get("/api/proving").json()
    assert all(k["trust"] and all(t["agrees"] for t in k["trust"]) and k["limits"] for k in kinds["kinds"]) and [s["level"] for s in kinds["steps"]] == list(range(1, 10))
    begin = {f["id"]: f["start"] for f in next(k for k in kinds["kinds"] if k["id"] == "suit")["fields"] if f["start"] is not None}
    t = c.post("/api/proving/try", json={"values": begin}).json()
    assert t["left_out"] and len(t["cases"][0]["series"]["hours"]) > 100
    moon = c.post("/api/proving/try", json={"values": begin | {"body": "moon", "lat": -89.5, "lon": 0.0, "place": "South pole"}, "case": "worst"}).json()
    assert moon["cases"] and moon["cases"][0]["conditions"]["gravity"] == pytest.approx(1.62, abs=0.02)
