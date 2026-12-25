"""The finest surveys and photographs: read row by row, or from whole files, in every arrangement that the archives use (D-94)."""

import http.server
import math
import threading

import numpy as np
import pytest

from cortexa.core import machine
from cortexa.core.errors import CortexaError, Unavailable
from cortexa.data import catalogue, downloads, maps, rowfile, whole
from cortexa.data.heights import Heights
from cortexa.data.maps import PX, Maps
from cortexa.data.remote import Remote
from cortexa.data.tilecache import TileCache
from cortexa.data import tiling

R = 1737400.0


def ground(lat, lon):
    """A land that can be calculated: hills of 40 m, 0.02 degrees apart."""
    return 100 + 40 * np.sin(np.radians(lat * 18000)) * np.cos(np.radians(lon * 9000))


@pytest.fixture
def away(tmp_path):
    rowfile._rows.clear()  # rows are remembered by their address, and these tests use the same ones for different lands
    r = Remote(tmp_path / "whole")
    r.whole.mkdir()
    yield r
    r.close()


def flat_map(rows=900, cols=700, pixel=20.0, true=20.0, middle=180.0, lat=20.4, lon=30.5):
    wide = R * math.cos(math.radians(true))
    east = (lon - middle + 180) % 360 - 180
    return {"type": "rows", "url": "https://example.org/a/land.tif", "rows": rows, "cols": cols, "dtype": "<f4", "top": R * math.radians(lat), "left": wide * math.radians(east),
            "pixel": pixel, "radius": R, "true": true, "middle": middle, "none": -3e38}


def write(s, r, lat, lon, runs=None):
    data = ground(lat, lon).astype(s["dtype"])
    f = r.whole / s["url"].rsplit("/", 1)[1]
    if runs is None:
        s["skip"] = 321
        f.write_bytes(b"x" * 321 + data.tobytes())
        return
    order = np.concatenate([np.arange(a, b) for a, b in runs])  # some files hold their rows in this order
    f.write_bytes(b"x" * 100 + data[order].tobytes())
    at = {int(row): 100 + i * data.shape[1] * 4 for i, row in enumerate(order)}
    s["runs"] = [[a, at[a]] for a, _ in sorted(runs)]


@pytest.mark.parametrize("runs", [None, [(1, 880), (0, 1), (880, 900)]])
def test_a_flat_map_gives_the_height_of_the_very_place(away, runs):
    s = flat_map()
    lat = np.degrees((s["top"] - (np.arange(900) + 0.5) * 20) / R)[:, None]
    lon = (180 + np.degrees((s["left"] + (np.arange(700) + 0.5) * 20) / (R * math.cos(math.radians(20)))))[None, :]
    write(s, away, lat, lon, runs)
    a, b = np.linspace(20.21, 20.19, 40), np.linspace(30.69, 30.71, 50)  # as fine as the map itself
    got = rowfile.sample(away, s, a, b)
    assert np.abs(got - ground(a[:, None], b[None, :])).max() < 1.0
    south, west, north, east = rowfile.box(s)
    assert south < 20.0 < north and west < 30.6 < east and north == pytest.approx(20.4)
    beyond = rowfile.sample(away, s, np.linspace(20.45, 20.35, 11), b)
    assert np.isnan(beyond[:5]).all() and np.isfinite(beyond[6:]).all()
    assert rowfile.sample(away, s, np.linspace(24, 23, 5), b) is None
    assert whole.files({"source": s})[0][1] == (away.whole / "land.tif").stat().st_size


@pytest.mark.parametrize(("pole", "true"), [(-90, -90), (-90, -69.3), (90, 76.2)])
def test_a_map_drawn_round_a_pole(away, pole, true):
    side = math.copysign(1, pole)
    s = {"type": "rows", "url": "https://example.org/a/pole.tif", "rows": 800, "cols": 800, "dtype": "<f4", "pixel": 20.0, "radius": R, "pole": pole, "true": true, "middle": 32.0, "none": -3e38}
    scale = R * (1 + math.sin(math.radians(abs(true))))
    y0 = -side * scale * math.tan(math.radians(20 / 2))  # 20 degrees from the pole, on the middle meridian
    s |= {"left": -8000.0, "top": y0 + 8000.0}
    x, y = np.meshgrid(-8000 + (np.arange(800) + 0.5) * 20, y0 + 8000 - (np.arange(800) + 0.5) * 20)
    away_ = 2 * np.degrees(np.arctan(np.hypot(x, y) / scale))
    write(s, away, side * (90 - away_), 32 + np.degrees(np.arctan2(x, -side * y)))
    a, b = np.linspace(side * 70 + 0.01, side * 70 - 0.01, 30), np.linspace(31.97, 32.03, 30)
    assert np.nanmax(np.abs(rowfile.sample(away, s, a, b) - ground(a[:, None], b[None, :]))) < 1.0


def test_black_shadow_is_not_taken_for_a_missing_picture():
    a = np.full((200, 200), 120.0, "f4")
    r = np.hypot(*(np.mgrid[:200, :200] - 100))
    a = np.minimum(a, np.clip((r - 15) * 8, 0, 120))  # a crater with a dark middle
    a[:, 170:] = 0  # and the edge of the photograph
    out = rowfile._unseen(a, a <= 0)
    assert not out[100, 100] and out[:, 171:].all() and not out[:, :160].any()


def test_what_can_only_be_had_whole_counts_once_it_is_here(tmp_path, away):
    h = Heights(tmp_path, TileCache(tmp_path / "t.sqlite"), away)
    e = catalogue.entry("mars-hirise-erebus-montes")
    assert e["id"] not in {x["id"] for x in h.sources("mars")} and h.finest("mars", 39.86, -167.94) == 10
    (away.whole / e["source"]["url"].rsplit("/", 1)[1]).write_bytes(b"")
    assert h.finest("mars", 39.86, -167.94) == 17 and h.finest("mars", 0, 0) == 10
    assert h.max_level("mars", near=False) == 10  # elsewhere nothing changes


def test_every_survey_lies_at_its_place():
    """The place of the register for which a survey is there must lie inside it."""
    from cortexa.industry.register import register

    entries = [e for k in ("terrain", "imagery") for e in catalogue.of_kind(k) if e["source"]["type"] == "rows" and not e["source"].get("everywhere")]
    boxes = [(e["body"], rowfile.box(e["source"])) for e in entries]
    for place in ("apollo-11-site", "apollo-12-site", "apollo-14-site", "apollo-15-site", "apollo-16-site", "apollo-17-site", "chandrayaan-3-site", "slim-site", "blue-ghost-m1-site", "im-1-site", "im-2-site",
                  "change-3-site", "change-4-site", "change-5-site", "change-6-site", "perseverance-site", "curiosity-site", "insight-site", "zhurong-site", "phoenix-site", "spirit-site", "erebus-montes"):
        p = register().get(place)
        assert any(b == p["body"] and s <= p["lat"] <= n and (p["lon"] - w) % 360 <= (o - w) % 360 for b, (s, w, n, o) in boxes), place
    for e in entries:
        assert whole.files(e)[0][1] > 1e5
        if e["kind"] == "imagery":
            about = catalogue.entry(e["tones_from"]) if "tones_from" in e else e
            t = maps._tones()[about["id"]]
            assert all(len(t[k]) == t["rows"] * t["cols"] for k in ("values", "east", "north")) and catalogue.entry(about["relief"])["kind"] == "terrain"


def test_the_light_of_the_photograph_is_taken_out(tmp_path, away, monkeypatch):
    """Even ground, photographed under a low Sun: its hills are bright on one side and dark on the other. Without that light it is even again."""
    survey = flat_map(rows=1200, cols=1200, pixel=2.0, lat=20.02, lon=30.5)
    photo = {**survey, "url": "https://example.org/a/photo.tif", "dtype": "u1", "none": 0, "skip": 0}
    x, y = np.meshgrid(np.arange(1200) * 2.0, np.arange(1200) * 2.0)
    h = 12 * np.sin(x / 40) * np.cos(y / 55)
    survey["skip"] = 0
    (away.whole / "land.tif").write_bytes(h.astype("<f4").tobytes())
    down, right = np.gradient(h, 2.0)
    lit = (1 + 2.0 * right - 0.5 * -down) / np.sqrt(1 + right**2 + down**2)
    (away.whole / "photo.tif").write_bytes(np.clip(90 * lit, 1, 255).astype("u1").tobytes())
    e = {"id": "p", "body": "moon", "source": photo, "levels": [12, 16], "areas": [rowfile.box(photo)], "relief": "s", "detail_over": 5}
    monkeypatch.setattr(maps, "_tones", lambda: {"p": {"rows": 1, "cols": 2, "values": [90, 90], "east": [2.0, 2.0], "north": [-0.5, -0.5]}})
    monkeypatch.setattr(catalogue, "entry", lambda id: {"p": e, "s": {"source": survey}}[id])
    m = Maps(tmp_path, TileCache(tmp_path / "t.sqlite"), away)
    from PIL import Image

    monkeypatch.setattr(m, "_under", lambda *a: Image.new("RGB", (PX, PX), (100, 100, 100)))
    south, west, north, east = rowfile.box(photo)
    z = 14
    tx, ty = tiling.at(z, (south + north) / 2, (west + east) / 2)
    out = np.asarray(m._photograph(e, z, tx, ty), "f4")[..., 0]
    raw = rowfile.sample(away, photo, *(lambda b: (b[0] - (np.arange(PX) + 0.5) / PX * b[2], b[1] + (np.arange(PX) + 0.5) / PX * b[3]))(tiling.box(z, tx, ty)))
    seen = np.isfinite(raw)
    assert np.nanstd(raw / 90) > 0.25 and out[seen].std() / 100 < 0.05 and out[seen].mean() == pytest.approx(100, abs=3)


class _Server(http.server.BaseHTTPRequestHandler):
    body, tag, cut, asked = bytes(range(256)) * 9000, '"one"', 1, []

    def do_GET(self):  # noqa: N802
        a = int(self.headers["Range"].split("=")[1].split("-")[0])
        if self.headers.get("If-Range", self.tag) != self.tag:
            a = 0
            self.send_response(200)
        else:
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {a}-{len(self.body) - 1}/{len(self.body)}")
        type(self).asked.append(a)
        self.send_header("ETag", self.tag)
        self.send_header("Content-Length", str(len(self.body) - a))
        self.end_headers()
        if type(self).cut:  # the line breaks in the middle
            type(self).cut -= 1
            self.wfile.write(self.body[a:a + 1_300_000])
            return
        self.wfile.write(self.body[a:])

    def log_message(self, *a): ...


def test_a_large_file_goes_on_where_it_stopped(tmp_path):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url, f, stop = f"http://127.0.0.1:{server.server_port}/big.img", tmp_path / "big.img", threading.Event()
    try:
        assert downloads.large(url, f, len(_Server.body), stop, lambda _: None)
        assert f.read_bytes() == _Server.body and _Server.asked[0] == 0 and _Server.asked[1] > 0
        # begun with another edition: it starts afresh instead of joining two that do not belong together
        (tmp_path / "big.img.part").write_bytes(b"old" * 1000)
        (tmp_path / "big.img.note").write_text('"zero"')
        f.unlink()
        assert downloads.large(url, f, len(_Server.body), stop, lambda _: None) and f.read_bytes() == _Server.body
        stop.set()
        assert not downloads.large(url, tmp_path / "other.img", len(_Server.body), stop, lambda _: None)
    finally:
        server.shutdown()


def test_a_pack_is_refused_where_there_is_no_room_and_removed_only_on_demand(tmp_path, monkeypatch):
    told = []
    w = whole.Whole(tmp_path / "whole", lambda kind, **x: told.append(x))
    packs = {p["id"]: p for p in w.describe()}
    moon = packs["moon:The whole Moon, heights of 30 m"]
    assert len(packs) > 40 and moon["bytes"] == 144 * 15 * 30 * 1024**2 * 2 and all(p["state"] == "none" for p in packs.values())
    monkeypatch.setattr(downloads, "free", lambda _: 5 * 10**9)
    with pytest.raises(CortexaError, match="GB free"):
        w.start(moon["id"])
    near = "moon:Malapert massif"
    for url in w.packs()[near]["files"]:
        (tmp_path / "whole" / url.rsplit("/", 1)[1]).write_bytes(b"abc")
    assert {p["id"]: p["state"] for p in w.describe()}[near] == "here"
    assert w.remove(near) == 3 and {p["id"]: p["state"] for p in w.describe()}[near] == "none"


def test_a_file_cut_short_is_named(away):
    (away.whole / "x.img").write_bytes(b"12345")
    with pytest.raises(Unavailable, match="cut short"):
        away.ranges("https://example.org/x.img", [(3, 10)])


@pytest.mark.parametrize(("cores", "gb", "hands", "tasks"), [(2, 4, 1, 1), (4, 6.4, 3, 1), (8, 16, 7, 2), (16, 64, 15, 4), (64, 256, 63, 8), (16, 8, 5, 1)])
def test_a_stronger_computer_does_more_at_the_same_time(cores, gb, hands, tasks):
    assert (machine.hands(cores, gb), machine.tasks(cores, gb)) == (hands, tasks)


def test_more_room_is_taken_only_where_there_is_plenty():
    gb = 1024**3
    assert machine.room(4 * gb) == 2 * gb and machine.room(500 * gb) == 100 * gb and machine.room(4000 * gb) == 200 * gb
