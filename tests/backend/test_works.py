"""The rocket works, the fleet and what is still to be done, as the interface uses them."""

from __future__ import annotations

from conftest import needs_data
from test_api import ok, wait

pytestmark = needs_data


def test_from_an_idea_to_something_in_orbit(client):
    p = ok(client.post("/api/projects", json={"name": "Works"}))
    et = ok(client.get("/api/time", params={"utc": "2026-12-25T15:00:00"}))["et"]
    kit = ok(client.get("/api/works"))
    assert {"start", "engines", "fuels", "feeds", "metals", "coats"} <= set(kit)
    spec = kit["start"]
    f = ok(client.post("/api/works/figures", json={"spec": spec}))
    reach = {r["id"]: r for r in f["reach"]["rows"]}
    assert 15e3 < reach["orbit"]["kg"] < 30e3 and reach["moon"]["kg"] > reach["mars"]["kg"] > 0 == reach["pluto"]["kg"]
    # an engine of one's own: tried, and safer for it
    mine = {**spec["stages"][0]["engine"], "pressure_bar": 120, "name": "Loud one"}
    kept = ok(client.post("/api/works/engines", json={"engine": mine}))
    before = ok(client.post("/api/works/engine", json=mine))
    burn = ok(client.post("/api/works/burn", json={"project_id": p["id"], "engine": mine, "seconds": 120}))
    after = ok(client.post("/api/works/engine", json=mine))
    assert burn["verdict"] in ("holds", "fails") and after["risk"] < before["risk"] and after["good"] + after["bad"] == 1
    assert "illustrative" in burn["assessment"]["limits"][0]
    assert any(e["id"] == kept["id"] and not e["ready"] for e in ok(client.get("/api/works"))["engines"])
    ok(client.request("DELETE", f"/api/works/engines/{kept['id']}"))
    ok(client.post("/api/works/squeeze", json={"project_id": p["id"], "spec": spec, "name": "First"}))
    # saved, changed, flown with a satellite aboard
    one = ok(client.post("/api/works/save", json={"project_id": p["id"], "spec": spec, "name": "First"}))
    two = ok(client.post("/api/works/save", json={"project_id": p["id"], "spec": {**spec, "coat": "orange"}, "name": "First", "asset_id": one["asset_id"]}))
    assert (one["number"], two["number"]) == (1, 2) and two["recipe"]["works"]["coat"] == "orange"
    s = ok(client.post("/api/sites", json={"project_id": p["id"], "name": "Cape", "body": "earth", "latitude": 28.6, "longitude": -80.6}))
    j = wait(client, ok(client.post("/api/flights/launch", json={"site_id": s["id"], "version_id": two["id"], "et": et, "luck": False, "cargo_hangar_key": "satellite"}))["job_id"])
    t = ok(client.get(f"/api/tests/{j['experiment_id']}"))
    assert t["verdict"] == "holds" and t["setup"]["payload_kg"] == 2600 and t["metrics"]["learned"]
    craft = next(c for c in ok(client.get("/api/fleet", params={"project_id": p["id"]})) if c["id"] == t["id"])
    assert craft["name"] == "Satellite" and craft["body"] == "earth" and len(craft["path"]) == 120
    assert client.get(f"/api/fleet/{t['id']}/model").content[:4] == b"glTF"
    ok(client.patch(f"/api/fleet/{t['id']}", json={"name": "Eye"}))
    assert any(c["name"] == "Eye" for c in ok(client.get("/api/fleet")))
    ok(client.patch(f"/api/fleet/{t['id']}", json={"retired": True}))
    assert not any(c["id"] == t["id"] for c in ok(client.get("/api/fleet")))
    done = {f["key"]: f["done"] for f in ok(client.get("/api/frontier", params={"project_id": p["id"]}))}
    assert done["own"] and not done["t100"]


def test_a_rocket_that_cannot_be_built_is_not_saved(client):
    p = ok(client.post("/api/projects", json={"name": "Too thin"}))
    spec = ok(client.get("/api/works"))["start"]
    thin = {**spec, "diameter": 2.0, "nose": 2.4}
    assert ok(client.post("/api/works/figures", json={"spec": thin}))["problems"]
    r = client.post("/api/works/save", json={"project_id": p["id"], "spec": thin, "name": "Needle"})
    assert r.status_code == 400
