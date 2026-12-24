"""The rocket works, the fleet and the trials, as the interface uses them."""

from __future__ import annotations

from conftest import needs_data
from test_api import ok, wait

pytestmark = needs_data


def test_from_an_idea_to_something_in_orbit(client):
    p = ok(client.post("/api/projects", json={"name": "Works"}))
    kit = ok(client.get("/api/works"))
    assert {"start", "engines", "fuels", "feeds", "metals", "coats"} <= set(kit)
    spec = kit["start"]
    f = ok(client.post("/api/works/figures", json={"spec": spec}))
    reach = {r["id"]: r for r in f["reach"]["rows"]}
    assert 15e3 < reach["orbit"]["kg"] < 25e3 and len(reach) == 3
    assert reach["moon"]["kg"] < 2500 and reach["mars"]["kg"] == 0  # two kerosene stages of ordinary weight do not carry much that far
    third = {"engine": next(e for e in kit["engines"] if e["id"] == "hydrogen-space"), "count": 1, "propellant_kg": 16000}
    far = {r["id"]: r for r in ok(client.post("/api/works/figures", json={"spec": {**spec, "stages": [*spec["stages"], third]}}))["reach"]["rows"]}
    assert far["moon"]["kg"] > far["mars"]["kg"] > 1000
    # an engine of one's own, on the stand
    mine = {**spec["stages"][0]["engine"], "pressure_bar": 120, "name": "Loud one"}
    kept = ok(client.post("/api/works/engines", json={"engine": mine}))
    worked = ok(client.post("/api/works/engine", json=mine))
    burn = ok(client.post("/api/works/burn", json={"project_id": p["id"], "engine": mine, "seconds": 120}))
    assert burn["verdict"] == "holds" and burn["metrics"]["headline"]["thrust"] == worked["thrust_sea_n"]
    assert "not a test of a real engine" in burn["assessment"]["limits"][1]
    assert any(e["id"] == kept["id"] and not e["ready"] for e in ok(client.get("/api/works"))["engines"])
    ok(client.request("DELETE", f"/api/works/engines/{kept['id']}"))
    ok(client.post("/api/works/squeeze", json={"project_id": p["id"], "spec": spec, "name": "First"}))
    # saved, changed, flown with a satellite aboard
    one = ok(client.post("/api/works/save", json={"project_id": p["id"], "spec": spec, "name": "First"}))
    two = ok(client.post("/api/works/save", json={"project_id": p["id"], "spec": {**spec, "coat": "orange"}, "name": "First", "asset_id": one["asset_id"]}))
    assert (one["number"], two["number"]) == (1, 2) and two["recipe"]["works"]["coat"] == "orange"
    s = ok(client.post("/api/sites", json={"project_id": p["id"], "name": "Cape", "body": "earth", "latitude": 28.6, "longitude": -80.6}))
    satellite = ok(client.post("/api/hangar/satellite/version", json={"sizes": {}}))["id"]
    plan = {"rocket": {"version": two["id"]}, "pad": {"site": s["id"]}, "craft": [{"version": satellite}], "steps": [{"do": "cast", "parts": [two["recipe"]["works"]["stages"][-1].get("name", "Stage 2")]}]}
    j = wait(client, ok(client.post("/api/flights/fly", json={"project_id": p["id"], "plan": plan}))["job_id"])
    t = ok(client.get(f"/api/tests/{j['experiment_id']}"))
    assert t["verdict"] == "holds", t["assessment"]["summary"]
    assert t["setup"]["payload_kg"] == 2600 and next(iter(t["lock"]["designs"].values()))["version_id"] == satellite
    craft = next(c for c in ok(client.get("/api/fleet", params={"project_id": p["id"]})) if c["flight"] == t["id"])
    assert craft["name"] == "Satellite" and craft["body"] == "earth" and len(craft["path"]) == 180 and craft["parts"][0]["model"] == f"design.{satellite}"
    ok(client.patch(f"/api/fleet/{craft['id']}", json={"name": "Eye"}))
    assert any(c["name"] == "Eye" for c in ok(client.get("/api/fleet")))
    ok(client.patch(f"/api/fleet/{craft['id']}", json={"retired": True}))
    assert not any(c["id"] == craft["id"] for c in ok(client.get("/api/fleet")))


def test_a_rocket_that_cannot_be_built_is_not_saved(client):
    p = ok(client.post("/api/projects", json={"name": "Too thin"}))
    spec = ok(client.get("/api/works"))["start"]
    thin = {**spec, "diameter": 2.0, "nose": 2.4}
    assert ok(client.post("/api/works/figures", json={"spec": thin}))["problems"]
    r = client.post("/api/works/save", json={"project_id": p["id"], "spec": thin, "name": "Needle"})
    assert r.status_code == 400
