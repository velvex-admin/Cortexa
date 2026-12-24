"""The mission board says 'works' only when it does."""

from __future__ import annotations

from cortexa.experiments import records
from cortexa.missions import plans
from cortexa.registry import assets, sites


def _thing(tx, store, project, name, origin="owner", sizes=None, **facts):
    a = next((x for x in tx.rows("asset") if x["name"] == name), None) or assets.create(tx, name=name, kind="vehicle", origin=origin, project_id=None if origin == "hangar" else project["id"])
    recipe = {"parameters": {k: {"value": v} for k, v in (sizes or {}).items()}, "features": []}
    return assets.commit(tx, store, asset_id=a["id"], parent_id=None, asset_class="parametric", recipe=recipe, properties={"facts": facts, "n": len(tx.rows("asset_version"))}, stamp={}, files={})


def _flown(tx, project, vehicle, site, payload):
    return records.create(tx, project_id=project["id"], kind="flight", title="t", lock={"vehicle": {"asset_id": vehicle["asset_id"], "version_id": vehicle["id"]}},
                          setup={"payload_kg": payload}, execution={}, metrics={"headline": {}}, outcome="within_limits", summary="Reaches orbit", fidelity="L1",
                          evidence="E1", assumptions=[], limits=[], site_id=site["id"])


def test_cargo_adds_up_and_an_empty_flight_proves_little(db, store, project):
    with db.begin() as tx:
        site = sites.claim(tx, project_id=project["id"], name="Pad", body="earth", body_name="Earth", latitude=5, longitude=5, elevation=0, frame="x")
        rocket = _thing(tx, store, project, "Rocket", payload_kg=12000)
        crate = _thing(tx, store, project, "Crate", mass_kg=10000)
        m = plans.create(tx, project["id"], "Two crates")
        nodes = [{"id": "r", "kind": "vehicle", "name": "Rocket", "version_id": rocket["id"]}, {"id": "s", "kind": "site", "name": "Pad", "site_id": site["id"]},
                 {"id": "a", "kind": "cargo", "name": "A", "version_id": crate["id"]}, {"id": "b", "kind": "cargo", "name": "B", "version_id": crate["id"]}]
        links = [{"id": "l1", "source_id": "r", "target_id": "s", "kind": "launches_from"}, {"id": "l2", "source_id": "r", "target_id": "a", "kind": "transports"},
                 {"id": "l3", "source_id": "r", "target_id": "b", "kind": "transports"}]
        _flown(tx, project, rocket, site, 0)

        def status():
            return {x["id"]: x["status"] for x in plans.evaluate(tx, m["id"])["links"]}

        plans.save(tx, m["id"], name="Two crates", goal="", nodes=nodes[:3], links=links[:2])
        assert status() == {"l1": "stale", "l2": "satisfied"}
        _flown(tx, project, rocket, site, 10000)
        assert status() == {"l1": "satisfied", "l2": "satisfied"}
        plans.save(tx, m["id"], name="Two crates", goal="", nodes=nodes, links=links)
        assert status() == {"l1": "stale", "l2": "violated", "l3": "violated"}


def test_another_size_from_the_hangar_is_not_a_newer_version(db, store, project):
    with db.begin() as tx:
        site = sites.claim(tx, project_id=project["id"], name="Ice", body="earth", body_name="Earth", latitude=5, longitude=5, elevation=0, frame="x")
        six = _thing(tx, store, project, "Solar field", origin="hangar", sizes={"rows": 6})
        sites.install(tx, site_id=site["id"], version_id=six["id"], name="Solar field", east=0, north=0, heading=0, lift=0, slope=0, body_name="Earth")
        _thing(tx, store, project, "Solar field", origin="hangar", sizes={"rows": 4})
        s = sites.standing(tx)[0]
        assert s["latest_number"] == s["number"]
        renewed = _thing(tx, store, project, "Solar field", origin="hangar", sizes={"rows": 6})
        assert sites.standing(tx)[0]["latest_number"] == renewed["number"]
