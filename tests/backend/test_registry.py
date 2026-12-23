"""What the owner makes must survive: nothing is overwritten, copies can be restored, tampering shows."""

from __future__ import annotations

import sqlite3

import pytest
from cortexa.core.errors import CortexaError
from cortexa.core.settings import Paths
from cortexa.registry import assets, backup, events, projects, sites
from sqlalchemy.exc import DatabaseError


def make_version(tx, store, asset, n=1, parent=None):
    return assets.commit(tx, store, asset_id=asset["id"], parent_id=parent, asset_class="parametric", recipe={"n": n}, properties={"facts": {}},
                         stamp={"cortexa": "t"}, message=f"v{n}", files={"display.glb": ("display", f"model {n}".encode())})


def test_records_cannot_be_changed_or_deleted(db, store, project):
    with db.begin() as tx:
        a = assets.create(tx, name="Hut", kind="structure", origin="owner", project_id=project["id"])
        v = make_version(tx, store, a)
    for statement in ("UPDATE asset_version SET message='x'", "DELETE FROM asset_version", "UPDATE event_log SET at='x'", "DELETE FROM event_log",
                      "DELETE FROM asset", "DELETE FROM project"):
        with pytest.raises(DatabaseError), db.begin() as tx:
            tx.sql(statement)
    with db.begin() as tx:
        assert tx.need("asset_version", v["id"])["message"] == "v1"


def test_versions_are_numbered_and_identical_files_stored_once(db, store, project):
    with db.begin() as tx:
        a = assets.create(tx, name="Hut", kind="structure", origin="owner", project_id=project["id"])
        one = make_version(tx, store, a)
        two = make_version(tx, store, a, 2, one["id"])
        b = assets.create(tx, name="Same", kind="structure", origin="owner", project_id=project["id"])
        same = make_version(tx, store, b)
        assert [one["number"], two["number"], same["number"]] == [1, 2, 1]
        assert assets.file_of(tx, one["id"], "display") == assets.file_of(tx, same["id"], "display")
        assert store.read(assets.file_of(tx, two["id"], "display")) == b"model 2"
        assert assets.latest(tx, a["id"])["id"] == two["id"]


def test_a_draft_survives_and_restoring_keeps_history(db, store, project):
    with db.begin() as tx:
        a = assets.create(tx, name="Hut", kind="structure", origin="owner", project_id=project["id"])
        one = make_version(tx, store, a)
        make_version(tx, store, a, 2, one["id"])
        assets.restore_to_draft(tx, one["id"])
        assert tx.get("asset_draft", a["id"])["recipe"] == {"n": 1}
        assert len(assets.versions(tx, a["id"])) == 2


def test_the_chain_of_events_shows_tampering(tmp_path, project, db):
    with db.begin() as tx:
        for i in range(5):
            events.record(tx, "note.written", text=str(i))
        assert events.verify_chain(tx)[0]
    db.close()
    raw = sqlite3.connect(tmp_path / "t.sqlite")
    raw.execute("DROP TRIGGER event_log_no_update")
    raw.execute("UPDATE event_log SET payload=replace(payload,'3','9') WHERE seq=5")
    raw.commit()
    raw.close()
    from cortexa.registry.db import Database

    again = Database(tmp_path / "t.sqlite")
    with again.begin() as tx:
        assert not events.verify_chain(tx)[0]
    again.close()


def test_a_standing_structure_keeps_its_version(db, store, project):
    with db.begin() as tx:
        a = assets.create(tx, name="Hut", kind="structure", origin="owner", project_id=project["id"])
        one, two = make_version(tx, store, a), make_version(tx, store, a, 2)
        s = sites.claim(tx, project_id=project["id"], name="Here", body="moon", body_name="Moon", latitude=1, longitude=2, elevation=0, frame="x")
        i = sites.install(tx, site_id=s["id"], version_id=one["id"], name="Hut", east=0, north=0, heading=370, slope=None, body_name="Moon")
        assert i["heading"] == 10
    with pytest.raises(DatabaseError), db.begin() as tx:
        tx.update("installation", i["id"], version_id=two["id"])
    with db.begin() as tx:
        sites.remove(tx, i["id"])
        assert sites.standing(tx, s["id"]) == []
        assert tx.need("installation", i["id"])["state"] == "removed"


def test_bad_places_and_names_are_refused(db, project):
    with db.begin() as tx:
        for name, lat in (("", 0), ("x", 91)):
            with pytest.raises(CortexaError):
                sites.claim(tx, project_id=project["id"], name=name, body="mars", body_name="Mars", latitude=lat, longitude=0, elevation=0, frame="")


def test_a_failed_change_leaves_nothing_behind(db):
    with pytest.raises(RuntimeError), db.begin() as tx:
        projects.create(tx, "Half", "")
        raise RuntimeError
    with db.begin() as tx:
        assert projects.listing(tx) == []


def test_copy_restore_and_damage(tmp_path):
    from cortexa.registry.db import Database
    from cortexa.registry.store import BlobStore

    paths = Paths(tmp_path / "a")
    paths.create()
    db = Database(paths.db)
    store = BlobStore(paths.blobs)
    with db.begin() as tx:
        p = projects.create(tx, "Kept", "")
        a = assets.create(tx, name="Hut", kind="structure", origin="owner", project_id=p["id"])
        make_version(tx, store, a)
    assert backup.drill(db, paths)["ok"]
    target = tmp_path / "drive" / "Cortexa World"
    target.parent.mkdir()
    backup.save(db, paths.blobs, target)
    assert backup.verify(target)["ok"] and backup.relation(db, target) == "same"
    with db.begin() as tx:
        projects.create(tx, "Later", "")
    assert backup.relation(db, target) == "device_newer"
    other = Paths(tmp_path / "b")
    other.create()
    backup.restore(target, other)
    back = Database(other.db)
    with back.begin() as tx:
        assert [p["name"] for p in projects.listing(tx)] == ["Kept"]
        assert BlobStore(other.blobs).read(assets.file_of(tx, assets.latest(tx, a["id"])["id"], "display")) == b"model 1"
        projects.create(tx, "Elsewhere", "")
    assert backup.relation(back, target) == "device_newer"
    assert backup.relation(db, target) == "device_newer"
    # the drive goes on without this computer, then both have moved on
    backup.save(back, other.blobs, target)
    assert backup.relation(db, target) == "diverged"
    blob = next(f for f in target.rglob("*") if f.is_file() and f.stat().st_size == len(b"model 1"))
    blob.write_bytes(b"model X")
    assert not backup.verify(target)["ok"]
    back.close()
    db.close()
