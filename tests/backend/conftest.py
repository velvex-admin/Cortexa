"""Shared pieces. Tests that need real maps and positions use the folder named in CORTEXA_TEST_DATA."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
os.environ["CORTEXA_SEEDS"] = "0"
os.environ["CORTEXA_COMPARE"] = "0"
os.environ["CORTEXA_BUILT"] = "0"  # rockets come out as drawn, unless a test asks for the others
DATA = Path(os.environ.get("CORTEXA_TEST_DATA", Path.home() / "CortexaData")) / "datasets"
needs_data = pytest.mark.skipif(not (DATA / "kernels" / "de442s.bsp").exists(), reason="no downloaded data")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    r = tmp_path / "world"
    r.mkdir()
    if DATA.exists():
        (r / "datasets").mkdir()
        for f in DATA.iterdir():
            (r / "datasets" / f.name).symlink_to(f)
    return r


@pytest.fixture
def db(tmp_path: Path):
    from cortexa.registry.db import Database

    d = Database(tmp_path / "t.sqlite")
    yield d
    d.close()


@pytest.fixture
def store(tmp_path: Path):
    from cortexa.registry.store import BlobStore

    return BlobStore(tmp_path / "blobs")


@pytest.fixture
def project(db):
    from cortexa.registry import projects

    with db.begin() as tx:
        return projects.create(tx, "Test", "")


@pytest.fixture(scope="session")
def shared(tmp_path_factory):
    """One set of services for the tests that only read."""
    if not (DATA / "kernels" / "de442s.bsp").exists():
        pytest.skip("no downloaded data")
    from cortexa.api.services import Services

    r = tmp_path_factory.mktemp("shared")
    (r / "datasets").mkdir()
    for f in DATA.iterdir():
        (r / "datasets" / f.name).symlink_to(f)
    s = Services(r)
    s.remote.enabled = False
    yield s
    s.kernel.close()
    s.astro.close()
    s.db.close()


@pytest.fixture
def client(root: Path):
    from cortexa.api.app import create_app
    from fastapi.testclient import TestClient

    app = create_app(root, 8777)
    with TestClient(app, base_url="http://localhost:8777") as c:
        c.get(f"/?key={app.state.services.launch_key}", follow_redirects=False)
        c.services = app.state.services
        yield c
