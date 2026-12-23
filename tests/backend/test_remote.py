"""Providers that stall, drip, fail or disappear must never freeze the game (A26)."""

from __future__ import annotations

import http.server
import threading
import time

import pytest

from cortexa.core.errors import Unavailable
from cortexa.data.alone import Alone
from cortexa.data.remote import Missing, Remote


class Handler(http.server.BaseHTTPRequestHandler):
    seen: dict[str, int] = {}

    def do_GET(self):
        n = self.seen[self.path] = self.seen.get(self.path, 0) + 1
        try:
            if self.path == "/silent":
                time.sleep(8)
            elif self.path == "/drip":
                self.send_response(200)
                self.send_header("content-length", "1000")
                self.end_headers()
                for _ in range(80):
                    self.wfile.write(b"x")
                    self.wfile.flush()
                    time.sleep(0.1)
            elif self.path == "/gone":
                self.send_error(404)
            elif self.path == "/moody" and n < 3:
                self.send_error(503)
            else:
                body = b"here it is"
                self.send_response(200)
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        except OSError:
            pass

    def log_message(self, *a):
        pass


@pytest.fixture
def host():
    Handler.seen = {}
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


@pytest.fixture
def remote(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    r = Remote()
    yield r
    r.close()


@pytest.mark.parametrize("path", ["/silent", "/drip"])
def test_a_slow_provider_is_given_up_in_time(remote, host, path):
    t = time.monotonic()
    with pytest.raises(Unavailable):
        remote.get(host + path, seconds=1.5)
    assert time.monotonic() - t < 2.6


def test_a_moody_provider_is_asked_again_and_a_missing_piece_is_not(remote, host):
    assert remote.get(host + "/moody").content == b"here it is"
    with pytest.raises(Missing):
        remote.get(host + "/gone")
    assert Handler.seen["/gone"] == 1


def test_a_struggling_provider_is_left_alone_for_a_while(remote, host):
    for _ in range(6):
        with pytest.raises(Unavailable):
            remote.get(host + "/silent", seconds=0.6)
    t = time.monotonic()
    with pytest.raises(Unavailable):
        remote.get(host + "/fine")
    assert time.monotonic() - t < 0.05
    remote._resting.clear()
    assert remote.get(host + "/fine").content == b"here it is"


def test_waiting_for_the_same_thing_has_an_end():
    alone, done = Alone(0.3), []

    def hold():
        with alone("a"):
            time.sleep(1)
            done.append(1)

    t = threading.Thread(target=hold)
    t.start()
    time.sleep(0.05)
    with alone("b"):
        pass
    with pytest.raises(Unavailable), alone("a"):
        pass
    t.join()
    with alone("a"):
        pass
    assert done and not alone._held


def test_a_hiccup_leaves_no_hole_in_the_map(tmp_path, monkeypatch):
    """The coarse layer could not be reached for a moment; afterwards the fine tile must appear."""
    from PIL import Image

    from cortexa.data.maps import Maps
    from cortexa.data.tilecache import TileCache

    r = Remote()
    m = Maps(tmp_path / "d", TileCache(tmp_path / "t.sqlite"), r)
    down = {"yes": True}
    fine = Image.effect_noise((256, 256), 40).convert("RGB")

    def source(e, z, x, y):
        if "ctx" not in e["id"] and down["yes"]:
            raise Unavailable("503")
        return fine

    monkeypatch.setattr(m, "_source", source)
    monkeypatch.setattr(m, "_window", lambda e, z, x, y: source(e, z, x, y))
    with pytest.raises(Unavailable):
        m.tile("mars", "color", 9, 400, 200)
    down["yes"] = False
    got = m.tile("mars", "color", 9, 400, 200)
    assert got and got[0][:2] == b"\xff\xd8"
    r.close()


def test_a_piece_from_another_edition_is_not_continued(tmp_path, host):
    from cortexa.data import downloads

    (tmp_path / "f.part").write_bytes(b"an older edition")
    downloads.fetch(host + "/fine", tmp_path / "f")
    assert (tmp_path / "f").read_bytes() == b"here it is"


def test_a_full_disk_leaves_no_half_file(tmp_path):
    from cortexa.core.files import write_whole

    def half(f):
        f.write(b"half")
        raise OSError(28, "No space left on device")

    with pytest.raises(OSError):
        write_whole(tmp_path / "grid.npy", half)
    assert not list(tmp_path.iterdir())
