"""Scanned materials: pinned, packed right, and never shown as the real place (D-67)."""

from __future__ import annotations

import io
import json

import numpy as np
import pytest
from cortexa.core.errors import NotFound
from cortexa.data import skins
from PIL import Image


def jpg(a):
    b = io.BytesIO()
    Image.fromarray(a.astype("u1")).save(b, "JPEG", quality=98, subsampling=0)
    return b.getvalue()


def test_every_material_is_free_and_pinned():
    seen = set()
    for e in skins.Skins.wanted():
        assert e["id"] not in seen and e["licence"].startswith("CC0") and e["metres"] > 0
        seen.add(e["id"])
        for x in [e["archive"]] if e.get("archive") else e["files"].values():
            assert x["url"].startswith("https://") and len(x["sha256"]) == 64


def test_packing_keeps_colour_slope_and_roughness(tmp_path):
    flat = np.ones((2048, 2048, 3), "u1")
    raw = {"color": jpg(flat * [200, 120, 60]), "normal": jpg(flat * [160, 100, 230]), "rough": jpg(flat[..., 0] * 80)}
    skins.pack(raw, tmp_path, grey=False, metres=2.0)
    about = json.loads((tmp_path / "about.json").read_text())
    assert np.allclose(about["mean"], skins.linear(np.array([200, 120, 60]) / 255), atol=0.01) and about["metres"] == 2.0
    for size in skins.SIZES:
        n = np.asarray(Image.open(tmp_path / f"n-{size}.jpg"))
        assert n.shape == (size, size, 3) and np.allclose(n[5, 5], [160, 100, 80], atol=3)


def test_an_unfinished_download_is_not_taken_for_a_material(tmp_path):
    s = skins.Skins(tmp_path)
    (tmp_path / "skins" / "skin-paint.new").mkdir(parents=True)
    assert not s.ready and s.listing() == {}
    with pytest.raises(NotFound):
        s.picture("paint", "c", 1024)
