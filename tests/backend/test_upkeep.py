"""Faults F1 to F11 of version 1.2.0: damage is noticed and healed, nothing is lost silently, nothing is cleared unasked."""

from __future__ import annotations

import json
import os
import sqlite3
import time

import pytest

from cortexa.core.errors import CortexaError


def test_a_damaged_stored_file_is_noticed_and_healed_from_the_safety_copy(tmp_path, db, project):
    from cortexa.registry import backup
    from cortexa.registry.store import BlobStore

    copy = tmp_path / "copy"
    store = BlobStore(tmp_path / "blobs", lambda: [copy])
    with db.begin() as tx:
        h = store.put(tx, b"a drawing of a wheel", "text/plain")
    backup.save(db, tmp_path / "blobs", copy)
    p = store.path(h)
    p.chmod(0o644)
    p.write_bytes(b"a drawing of a whee1")  # the same length, one letter changed
    assert store.read(h) == b"a drawing of a wheel" and p.read_bytes() == b"a drawing of a wheel"
    assert p.with_name(p.name + ".broken").exists()  # set aside, not deleted
    for f in (p, copy / "files" / h[:2] / h):
        f.chmod(0o644)
        f.write_bytes(b"damaged")
    with pytest.raises(CortexaError, match="damaged"):
        store.read(h)


def test_a_flight_lost_in_a_crash_leaves_a_record(shared, tmp_path):
    from cortexa.core.bus import Bus
    from cortexa.simulation.jobs import Kind, Supervisor

    s = shared
    filed = []
    j = Supervisor(s.db, tmp_path / "runs", Bus())
    j.register("probe", Kind(command=["true"], needs_mb=1, timeout=1, finish=lambda id, state, result, folder: filed.append((id, state, result))))
    folder = tmp_path / "runs" / "lost-one"
    folder.mkdir(parents=True)
    (folder / "job.json").write_text(json.dumps({"id": "lost-one"}))
    with s.db.begin() as tx:
        tx.insert("job", id="lost-one", kind="probe", title="A flight", project_id=None, state="running", created_at="2026-12-31", message="")
    assert j.recover() == ["lost-one"]
    assert filed == [("lost-one", "lost", None)]


def test_a_full_disk_does_not_stop_the_maps(tmp_path, monkeypatch):
    from cortexa.data.tilecache import TileCache

    c = TileCache(tmp_path / "tiles.sqlite")
    c.put("map:a", 1, 0, 0, b"kept", "image/jpeg")

    def full(*_):
        raise sqlite3.OperationalError("database or disk is full")

    real = c._put
    monkeypatch.setattr(c, "_put", full)
    c.put("map:a", 1, 1, 0, b"not kept", "image/jpeg")
    assert c.refusing and c.get("map:a", 1, 0, 0) == (b"kept", "image/jpeg") and c.get("map:a", 1, 1, 0) is None
    monkeypatch.setattr(c, "_put", real)
    c.put("map:a", 1, 1, 0, b"kept again", "image/jpeg")
    assert not c.refusing
    c.close()


def test_changed_data_files_are_found_and_set_aside(tmp_path):
    from cortexa.data import catalogue, downloads, upkeep

    d = tmp_path / "datasets"
    (d / "maps").mkdir(parents=True)
    for id in ("moon-lroc-colour", "mars-viking"):
        f = d / "maps" / f"{id}.tiles"
        f.write_bytes(b"a map of " + id.encode())
        catalogue.note_installed(d, id, file=f"maps/{f.name}", sha256=downloads.sha256(f))
    assert upkeep.examine(d) == {"checked": 2, "damaged": []}
    (d / "maps" / "mars-viking.tiles").write_bytes(b"a map of mars-vikinG")
    got = upkeep.examine(d)
    assert len(got["damaged"]) == 1 and "Mars" in got["damaged"][0]
    assert (d / "maps" / "mars-viking.tiles.broken").exists() and not (d / "maps" / "mars-viking.tiles").exists()


def test_only_what_nothing_uses_is_offered_for_clearing(tmp_path):
    from cortexa.data import upkeep
    from cortexa.data.heights import Heights
    from cortexa.data.maps import Maps
    from cortexa.data.remote import Remote
    from cortexa.data.tilecache import TileCache

    d, cache, remote = tmp_path / "datasets", TileCache(tmp_path / "t.sqlite"), Remote()
    maps, heights = Maps(d, cache, remote), Heights(d, cache, remote)
    keep = [maps.pack("mars-viking").path, d / "terrain" / "mars-mola-16.npy", d / "kernels" / "de442s.bsp", d / "names" / "names.sqlite"]
    old = [d / "maps" / "mars-viking.tiles", d / "maps" / "venus-magellan.tiles", d / "kernels" / "nep097_2000_2050.bsp", d / "kernels" / "de442s.bsp.broken"]
    for f in keep + old:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"x")
    assert sorted(upkeep.leftovers(d, maps, heights)) == sorted(old)

    runs = tmp_path / "runs"
    long_ago = time.time() - 40 * 86400
    for name, age in (("ended", long_ago), ("still-going", long_ago), ("new", time.time())):
        (runs / name).mkdir(parents=True)
        os.utime(runs / name, (age, age))
    assert [f.name for f in upkeep.old_workings(runs, {"still-going"})] == ["ended"]
    copies = tmp_path / "backups"
    copies.mkdir()
    for n in range(5):
        (copies / f"before-{n}.sqlite").write_bytes(b"x")
        os.utime(copies / f"before-{n}.sqlite", (n, n))
    assert [f.name for f in upkeep.old_copies(copies)] == ["before-0.sqlite", "before-1.sqlite"]
    cache.close()
    remote.close()


def test_impossible_requests_are_refused(client):
    c = client
    project = c.post("/api/projects", json={"name": "Limits"}).json()["id"]
    for path in ("/api/ground?body=mars&lat=95&lon=0", "/api/nearest?body=mars&lat=nan&lon=0", "/api/report?body=mars&lat=0&lon=0&et=nan", "/api/ground?body=earth&lat=0&lon=0&span=-4"):
        assert c.get(path).status_code == 422, path
    assert c.get("/api/ground?body=venus&lat=0&lon=0").status_code == 404
    long = {"project_id": project, "name": "x" * 100_000, "body": "earth", "latitude": 0, "longitude": 0}
    assert c.post("/api/sites", json=long).status_code == 422
    site = c.post("/api/sites", json=long | {"name": "Pad"}).json()["id"]
    made = c.post("/api/structures", json={"site_id": site, "hangar_key": "habitat", "east": 0, "north": 0}).json()
    assert c.patch(f"/api/structures/{made['id']}", json={"east": 1e6, "north": 0, "heading": 0}).status_code == 422
    assert c.patch(f"/api/structures/{made['id']}", json={"east": 10, "north": 0, "heading": 90}).status_code == 200


def test_the_owner_sees_what_the_checks_compared():
    from cortexa.simulation import verify

    for c in verify.run():
        assert c["ok"] and c["unit"] and c["source"] and c["error"] <= c["tolerance"]
