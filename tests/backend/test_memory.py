"""No single piece of map may cost thousands of requests or gigabytes of memory (D8)."""

from __future__ import annotations

import io
import re
import struct

import numpy as np
import pytest
from PIL import Image

from cortexa.core.errors import Unavailable
from cortexa.data import catalogue, downloads, tiling
from cortexa.data.heights import MOST_PIECES, Heights
from cortexa.data.remote import Answer
from cortexa.data.tilecache import TileCache


class Counting:
    """A provider that answers every address with the same level ground, 100 m high."""

    def __init__(self) -> None:
        picture = Image.new("RGB", (256, 256), (128, 100, 0))
        out = io.BytesIO()
        picture.save(out, "PNG")
        self.piece, self.asked = out.getvalue(), 0

    def get(self, url, headers=None, **_):
        self.asked += 1
        return Answer(200, {}, self.piece)


def test_no_piece_near_the_poles_asks_for_a_flood(tmp_path):
    remote = Counting()
    heights = Heights(tmp_path, TileCache(tmp_path / "maps.db", 10**8), remote)
    entry = catalogue.entry("earth-terrarium")
    worst = 0
    for z in range(5, 14):
        rows = np.unique(np.linspace(2**z * 5.2 / 180, 2**z * 90 / 180, 14).astype(int))
        for y in rows:
            north, west, tall, wide = tiling.box(z, 0, int(y))
            step = tall / 64
            lat, lon = north - (np.arange(67) - 1) * step, west + (np.arange(67) - 1) * wide / 64
            remote.asked = 0
            h = heights._sample(entry, lat, lon, step)
            assert h.shape == (67, 67) and np.allclose(h, 100)
            worst = max(worst, remote.asked)
    assert 4 <= worst <= MOST_PIECES


def test_ice_sheets_keep_their_surface_where_the_fine_survey_is_too_dear(tmp_path):
    entry = catalogue.entry("earth-etopo-greenland")
    s = entry["source"]
    (tmp_path / "terrain").mkdir()
    np.save(tmp_path / "terrain" / "earth-etopo-greenland.npy", np.full((s["rows"], s["cols"]), 2500, "<f4"))
    heights = Heights(tmp_path, TileCache(tmp_path / "maps.db", 10**8), Counting())
    step = 180 / 2**5 / 64
    lat, lon = 82 - np.arange(67) * step, -85 + np.arange(67) * step * 4  # half west of the ice map, half on it
    h = heights._sample(catalogue.entry("earth-terrarium"), lat, lon, step)
    assert np.allclose(h[:, lon < -76], 100) and np.allclose(h[:, (lon > -74) & (lon < -11)], 2500)


def test_maps_along_a_way_are_fetched_beforehand_and_a_new_way_replaces_the_old():
    import threading

    from cortexa.data.ahead import MOST, Ahead

    got, hold, begun = [], threading.Event(), threading.Event()

    def fetch(body, p):
        begun.set()
        hold.wait(5)
        got.append((body, p))
        if p[1] == 3:
            raise OSError("the provider is away")

    a = Ahead(fetch)
    assert a.want("earth", [("c", 9, i, 1) for i in range(3000)]) == MOST
    assert begun.wait(5)
    a.want("mars", [("h", 3, 1, 1), ("c", 4, 1, 1)])
    hold.set()
    a._pool.shutdown(wait=True)
    assert sum(b == "earth" for b, _ in got) <= 4  # only what was already under way
    assert {p for b, p in got if b == "mars"} == {("h", 3, 1, 1), ("c", 4, 1, 1)}  # one failure does not stop the rest


def test_earths_heights_arrive_in_pieces_and_an_interruption_loses_none(tmp_path, monkeypatch):
    """The server's answer to one request for all rows takes minutes; hundred rows at a time show progress and can be taken up again."""
    entry = catalogue.entry("earth-etopo-greenland")
    s = entry["source"]
    asked, broken = [], {4}

    def fetch(url, target, **_):
        a, step, b = (int(x) for x in re.search(r"z\[(\d+):(\d+):(\d+)\]", url).groups())
        rows = np.arange(a, b + 1, step)
        asked.append(len(rows))
        if len(asked) in broken:
            raise Unavailable("The line was cut.")
        grid = np.repeat(rows[:, None], s["cols"], axis=1).astype(">f4")
        target.write_bytes(b"Dataset {}\nData:\n" + struct.pack(">II", grid.size, grid.size) + grid.tobytes())

    monkeypatch.setattr(downloads, "fetch", fetch)
    heights = Heights(tmp_path, TileCache(tmp_path / "maps.db", 10**8), Counting())
    heights.folder.mkdir(exist_ok=True)
    with pytest.raises(Unavailable):
        heights.install(entry)
    assert not heights.local_path(entry).exists()
    shares = []
    heights.install(entry, shares.append)
    grid = np.load(heights.local_path(entry))
    assert len(asked) == 9 and max(asked) == 100  # eight pieces, one of them twice
    assert grid.shape == (s["rows"], s["cols"]) and grid[0, 0] == 10438 and grid[-1, 0] == 8940  # north first
    assert shares[-1] == 1 and shares == sorted(shares) and not list(heights.folder.glob("*.raw*"))
