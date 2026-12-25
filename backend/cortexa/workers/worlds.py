"""The worlds as a calculation in a process of its own sees them: only what is on this computer, never a connection."""

from __future__ import annotations

import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.data.cover import Cover
from cortexa.data.heights import Heights
from cortexa.data.remote import Remote
from cortexa.data.tilecache import TileCache
from cortexa.environment.climate import Climate
from cortexa.environment.provider import Environment
from cortexa.industry.register import register
from cortexa.operating import links, weather
from cortexa.workers.harness import Job


@contextmanager
def opened(job: Job) -> Iterator[tuple[Astronomy, Environment]]:
    """`datasets` and `horizons`: folders named in the inputs. The same inputs give the same answer with and without a connection."""
    data = Path(job.inputs["datasets"])
    astro, remote = Astronomy(data), Remote()
    remote.enabled = False
    try:
        with tempfile.TemporaryDirectory(dir=job.folder) as kept:
            horizons = Path(job.inputs["horizons"]) if job.inputs.get("horizons") else Path(kept) / "horizons"
            horizons.mkdir(parents=True, exist_ok=True)
            yield astro, Environment(astro, Heights(data, TileCache(Path(kept) / "tiles.sqlite", 10**8), remote), Cover(data), Climate(data, remote), horizons)
    finally:
        astro.close()


def conditions(astro: Astronomy, env: Environment, plan: dict[str, Any], w: weather.Weather | None = None) -> tuple[weather.Weather, links.Links]:
    """Light, air and ground through the time of an operation, and when stations on the Earth can hear it."""
    v = plan["values"]
    w = w or weather.of(env, v["body"], v["lat"], v["lon"], plan["days"], hour=v["hour"], storm=v.get("air") == "storm")
    horizon = env.horizons.at(v["body"], v["lat"], v["lon"]) if env.horizons.known(v["body"]) else links.LEVEL
    stations = {s: register().get(s) for s in links.NETWORKS[v["network"]][1]}
    return w, links.of(astro, v["body"], v["lat"], v["lon"], w.et, plan["days"] * w.day, stations, horizon=horizon)
