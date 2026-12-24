"""Pictures put together from several sources: aerial photographs, map servers, strips taken in passing."""

from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image

from cortexa.data import catalogue, tiling
from cortexa.data.maps import Maps
from cortexa.data.remote import Missing
from cortexa.data.tilecache import TileCache


class Answer:
    def __init__(self, content):
        self.content = content


class Web:
    """Plain coloured tiles instead of the internet; remembers what was asked."""

    enabled = True

    def __init__(self, paint):
        self.paint, self.asked = paint, []

    def get(self, url, **_):
        self.asked.append(url)
        c = self.paint(url)
        if c is None:
            raise Missing(url)
        b = io.BytesIO()
        Image.fromarray(np.full((256, 256, 3), c, "u1")).save(b, "PNG")
        return Answer(b.getvalue())


def layers(body):
    return [e for e in catalogue.of_kind("imagery") if e["body"] == body and e["role"] == "color"]


def test_boxes_meet_where_they_touch():
    z, x, y = 14, *tiling.at(14, 28.6, -80.6)
    assert tiling.meets(z, x, y, [28, -81, 29, -80]) and not tiling.meets(z, x, y, [30, -81, 31, -80])


def test_every_close_picture_says_where_and_from_whom():
    near = [e for b in ("earth", "europa") for e in layers(b) if e["source"]["type"] in ("mercator", "pieces")]
    assert len(near) == 7
    for e in near:
        assert e["attribution"] and e["licence"] and e["landing"].startswith("https://")
        for a in Maps._areas(e):
            s, w, n, east = a["box"]
            assert -90 <= s < n <= 90 and w < east and e["levels"][0] <= a["level"]


def test_an_aerial_photograph_takes_the_colour_of_the_satellite_picture(tmp_path):
    us = next(e for e in layers("earth") if e["id"] == "earth-aerial-us")
    host = us["source"]["url"].split("/")[2]
    web = Web(lambda url: (200, 40, 40) if host in url else (60, 90, 70))
    m = Maps(tmp_path, TileCache(tmp_path / "c.sqlite"), web)
    z = us["levels"][0]
    got = m.tile("earth", "color", z, *tiling.at(z, 28.6, -80.6))
    assert got and got[1] == "earth-aerial-us"
    c = np.asarray(Image.open(io.BytesIO(got[0])).convert("RGB"), float).reshape(-1, 3).mean(0)
    assert abs(c - (60, 90, 70)).max() < abs(c - (200, 40, 40)).max()
    assert any(host in u for u in web.asked)


def test_a_map_server_is_asked_for_exactly_one_tile(tmp_path):
    e = next(x for x in layers("callisto") if x["id"] == "callisto-fine")
    web = Web(lambda url: (90, 80, 70))
    m = Maps(tmp_path, TileCache(tmp_path / "c.sqlite"), web)
    im = m._source(e, 4, 3, 5)
    assert im is not None and im.size == (256, 256)
    box = [float(v) for v in web.asked[-1].split("BBOX=")[1].split("&")[0].split(",")]
    assert box == pytest.approx([-180 + 3 * 11.25, 90 - 6 * 11.25, -180 + 4 * 11.25, 90 - 5 * 11.25])
