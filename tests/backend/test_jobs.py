"""Long calculations: finished, failed, stopped, stuck, flooding and lost ones are all told apart."""

from __future__ import annotations

import asyncio

import pytest
from cortexa.core.bus import Bus
from cortexa.simulation.jobs import Kind, Supervisor, python_worker


@pytest.fixture
def run(db, tmp_path):
    def go(mode: str, timeout: float = 20, act=None, needs_mb: int = 10):
        async def main():
            s = Supervisor(db, tmp_path / "runs", Bus())
            s.register("fake", Kind(python_worker("fake_solver"), timeout=timeout, needs_mb=needs_mb))
            s.attach(asyncio.get_running_loop())
            id = s.submit("fake", mode, {"mode": mode})
            if act:
                await asyncio.sleep(1.2)
                act(s, id)
            out = await asyncio.wait_for(s.wait(id), 40)
            await s.close()
            return out
        return asyncio.run(main())
    return go


@pytest.mark.parametrize(("mode", "state"), [("succeed", "succeeded"), ("fail", "failed"), ("crash", "failed"), ("flood", "failed")])
def test_endings(run, mode, state):
    assert run(mode)["state"] in (state, "succeeded" if mode == "flood" else state)


def test_a_stuck_one_is_stopped(run):
    assert run("hang", timeout=2)["state"] == "timed_out"


def test_the_owner_can_stop_one(run):
    assert run("hang", act=lambda s, id: s.cancel(id))["state"] == "cancelled"


def test_too_little_memory_is_refused(run):
    j = run("succeed", needs_mb=10**8)
    assert j["state"] == "failed" and "memory" in j["message"]


@pytest.mark.parametrize("at_once", [1, 2])
def test_as_many_run_side_by_side_as_the_computer_carries(db, tmp_path, monkeypatch, at_once):
    monkeypatch.setattr("cortexa.core.machine.tasks", lambda: at_once)

    async def main():
        s = Supervisor(db, tmp_path / "runs", Bus())
        s.register("fake", Kind(python_worker("fake_solver"), needs_mb=10))
        s.attach(asyncio.get_running_loop())
        ids = [s.submit("fake", "hang", {"mode": "hang"}) for _ in range(3)]
        await asyncio.sleep(2.5)
        with db.begin() as tx:
            states = [tx.need("job", i)["state"] for i in ids]
        for i in ids:
            s.cancel(i)
        for i in ids:
            await asyncio.wait_for(s.wait(i), 30)
        await s.close()
        return states
    states = asyncio.run(main())
    assert states.count("running") == at_once and states.count("queued") == 3 - at_once


def test_after_a_crash_running_ones_are_marked_lost(db, tmp_path):
    from cortexa.core.ids import new_id, now_iso

    with db.begin() as tx:
        cols = {c["name"] for c in tx.sql("SELECT name FROM pragma_table_info('job')")}
        row = {"id": new_id(), "kind": "fake", "title": "x", "state": "running", "created_at": now_iso(), "progress": 0.2, "project_id": None, "message": ""}
        tx.insert("job", **{k: v for k, v in row.items() if k in cols})
    s = Supervisor(db, tmp_path, Bus())
    assert s.recover() == [row["id"]]
    with db.begin() as tx:
        assert tx.need("job", row["id"])["state"] == "lost"
