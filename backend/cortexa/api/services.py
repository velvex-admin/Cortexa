"""Everything the running program is made of, created once and handed to the routes."""

from __future__ import annotations

import asyncio
import contextlib
import ctypes
import hashlib
import hmac
import os
import secrets
import shutil
import sqlite3
import sys
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cortexa import __version__, seeds
from cortexa.api.drives import Drives
from cortexa.astro import kernels
from cortexa.astro.service import Astronomy
from cortexa.completing.service import Completing
from cortexa.core import machine
from cortexa.core.bus import Bus
from cortexa.core.errors import CortexaError
from cortexa.core.ids import now_iso
from cortexa.core.settings import Paths
from cortexa.data import catalogue, upkeep
from cortexa.data.ahead import Ahead
from cortexa.data.cover import Cover
from cortexa.data.skins import Skins
from cortexa.data.heights import Heights
from cortexa.data.maps import Maps
from cortexa.data.names import Names
from cortexa.data.remote import Remote
from cortexa.data.tilecache import TileCache
from cortexa.data.whole import Whole
from cortexa.environment.climate import Climate
from cortexa.environment.provider import Environment
from cortexa.evidence.service import Evidence
from cortexa.fleet.yard import Yard
from cortexa.ground.service import Service
from cortexa.industry.register import register
from cortexa.expedition.service import Expeditions
from cortexa.laboratory.service import Laboratory
from cortexa.mind.service import Mind
from cortexa.operating.drives import Traverses
from cortexa.operating.service import Operations
from cortexa.proving.trials import Trials as Proving
from cortexa.geometry.client import GeometryClient
from cortexa.geometry.designs import Designs
from cortexa.registry import backup, kept, projects
from cortexa.registry.db import Database
from cortexa.registry.store import BlobStore
from cortexa.simulation.fleet import Fleet
from cortexa.simulation.skies import Skies
from cortexa.simulation.flights import Flights
from cortexa.search.service import Searches
from cortexa.simulation.jobs import ACTIVE, Supervisor
from cortexa.simulation.reach import Reach
from cortexa.simulation.stress import StressTests
from cortexa.simulation.trials import Trials
from cortexa.talk.service import Talks
from cortexa.using.service import Using

TICK = float(os.environ.get("CORTEXA_TICK", 30))  # seconds between looks at what can be given back
SHAPES_IDLE = 240.0
LEAVE_AFTER = 15 * 60.0  # no window open, nothing running: make room for the owner's other work


class Services:
    def __init__(self, root: Path) -> None:
        self.paths = Paths(root)
        self.paths.refuse_unsafe_location()
        self.paths.create()
        self.bus = Bus()
        before = self._guard_before_migration() if self.paths.db.exists() else None
        self.db = Database(self.paths.db)
        if before:
            self._look_for_losses(*before)
        config = self.paths.load_config()
        self.store = BlobStore(self.paths.blobs, lambda: [f for f in (self.paths.backups / "latest", self.backup_target()) if f.exists()])
        self.remote = Remote(self.paths.datasets / "whole")
        self.remote.enabled = config.get("online", True)
        self.cache = TileCache(self.paths.cache_index, int(config.get("cache_cap") or machine.room(shutil.disk_usage(root).free)))
        d = self.paths.datasets
        self.astro = Astronomy(d)
        self.maps, self.heights = Maps(d, self.cache, self.remote), Heights(d, self.cache, self.remote)
        self.ahead = Ahead(self.piece)
        self.surveys = Whole(d / "whole", self.bus.publish)
        self.names, self.cover, self.skins = Names(d), Cover(d), Skins(d)
        self.climate = Climate(d, self.remote)
        self.environment = Environment(self.astro, self.heights, self.cover, self.climate, self.paths.horizons)
        self.kernel = GeometryClient(self.paths.logs)
        self.designs = Designs(self.db, self.store, self.kernel)
        self.jobs = Supervisor(self.db, self.paths.runs, self.bus)
        self.fleet, self.yard = Fleet(self.db), Yard(self.db)
        self.skies = Skies(self.db, self.fleet)
        self.service = Service(self.yard)
        self.flights = Flights(self.db, self.store, self.jobs, self.astro, self.environment, self.fleet, self.yard, d)
        self.stress = StressTests(self.db, self.store, self.jobs)
        self.trials, self.reach = Trials(self.db, self.store), Reach(self.astro)
        self.completing = Completing(self.db, self.jobs, self.trials, d, self.paths.horizons)
        self.proving = Proving(self.environment, {k: e for k, e in register().entries.items() if e.get("type") == "test_facility"})
        self.operations = Operations(self.db, self.store, self.jobs, self.environment, d, self.paths.horizons)
        self.traverses = Traverses(self.db, self.store, self.environment, self.flights)
        self.searches = Searches(self.db, self.jobs, d, self.paths.horizons)
        self.evidence = Evidence(self.db, self.store, self.jobs, self.proving, self.operations, d, self.paths.horizons, self.searches.cases)
        self.using, self.laboratory = Using(self.db, self.yard, self.proving), Laboratory(self.db)
        self.expeditions = Expeditions(self.db, self.jobs, self.environment, d, self.paths.horizons)
        self.mind = Mind(self.db, self.jobs, d, self.paths.horizons)
        self.talks = Talks(self.db, d / "models", self.paths.root / "talk.log", lambda: self._comparisons(), self.astro, lambda: self.bus.publish("changed", what="talks"))
        self.jobs.recover()  # only now: what was cut off is filed as an attempt that was lost
        self.setup = Setup(self)
        self.drives = Drives(self)
        self.notice: str | None = config.get("closing_problem")  # told to the owner once, at the next start
        self.wants_restart = False
        self.stopping = False
        self.stop_server: Callable[[], None] = lambda: None
        self.started_at = now_iso()
        self.launch_key = os.environ.get("CORTEXA_KEY") or secrets.token_urlsafe(24)
        self._secret = self._device_secret()

    def _comparisons(self) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            return self.evidence.cases(tx)

    # -- who may talk to this server (D-45) -----------------------------------------
    def _device_secret(self) -> bytes:
        f = self.paths.root / "device.key"
        if not f.exists():
            f.write_bytes(secrets.token_bytes(32))
            f.chmod(0o600)
        return f.read_bytes()

    @property
    def cookie(self) -> str:
        return hmac.new(self._secret, b"cortexa-window", hashlib.sha256).hexdigest()

    def allowed(self, cookie: str | None) -> bool:
        return bool(cookie) and hmac.compare_digest(cookie, self.cookie)

    # -- life ----------------------------------------------------------------------------
    def _guard_before_migration(self) -> tuple[str, Path] | None:
        """A new program version never touches the database without a copy being taken first."""
        config = self.paths.load_config()
        if config.get("program") not in (None, __version__):
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
            target = self.paths.backups / f"before-{__version__}-{stamp}.sqlite"
            src, dst = sqlite3.connect(self.paths.db), sqlite3.connect(target)
            src.backup(dst)
            src.close()
            dst.close()
            return str(config.get("program")), target
        return None

    def _look_for_losses(self, version: str, copy: Path) -> None:
        """After an update every single thing made before is looked for, and the owner is told what came of it (D-132)."""
        try:
            found = kept.compare(copy, self.paths.db)
        except (OSError, sqlite3.Error) as e:
            found = {"ok": False, "lost": {}, "checked": 0, "sites": 0, "problem": str(e)}
        with self.db.begin() as tx:
            projects.set_setting(tx, "update_check", {**found, "before": version, "now": __version__, "at": now_iso(), "copy": copy.name, "told": False})

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self.bus.attach(loop)
        self.jobs.attach(loop)
        self.paths.save_config(program=__version__)
        threading.Thread(target=self._after_start, daemon=True).start()
        self._watch = loop.create_task(self.look_after())
        if os.environ.get("CORTEXA_SEEDS", "1") == "1":
            with self.db.begin() as tx:
                seeds.begin(tx)

    async def look_after(self) -> None:
        """Keep this computer free for other things: return memory that is not needed, and leave when nobody is here."""
        away, was_here = 0.0, False
        while not self.stopping:
            await asyncio.sleep(TICK)
            await asyncio.to_thread(self.kernel.rest, SHAPES_IDLE)
            await asyncio.to_thread(self.talks.rest)
            with contextlib.suppress(OSError, AttributeError):
                ctypes.CDLL("libc.so.6").malloc_trim(0)
            busy = self.bus.audience or self.setup.running or self.jobs.busy or self.surveys.now
            away = 0.0 if busy else away + TICK
            if busy:
                was_here = was_here or self.bus.audience > 0
            elif was_here and away >= 2 * TICK:  # the last window was closed about a minute ago: save now, not at the very end
                was_here = False
                await asyncio.to_thread(self.closing_backup)
            if away >= float(os.environ.get("CORTEXA_LEAVE_AFTER", LEAVE_AFTER)):
                self.stop_server()
                return

    def _after_start(self) -> None:
        with self.db.begin() as tx:
            known = projects.get_setting(tx, "verification", {})
        old = known.get("program") != __version__ or not known.get("flight_cases") or not known.get("place_cases") or not known.get("mars_cases")
        if old and os.environ.get("CORTEXA_COMPARE", "1") == "1" and not kernels.missing_core(self.paths.datasets):
            self.flights.compare()

    def restart(self) -> None:
        self.wants_restart = True
        self.bus.publish("restart")
        threading.Timer(0.6, self.stop_server).start()

    def piece(self, body: str, p: tuple[str, int, int, int]) -> tuple[bytes, str] | None:
        """One piece of map: `c` the ground by day, `n` its lights by night, `h` its heights."""
        role, z, x, y = p
        return self.heights.tile(body, z, x, y) if role == "h" else self.maps.tile(body, {"c": "color", "n": "night"}[role], z, x, y)

    async def stop(self) -> None:
        self.stopping = True
        self.surveys.stop()
        self.ahead.close()
        self._watch.cancel()
        await self.jobs.close()
        self.kernel.close()
        await asyncio.to_thread(self.talks.close)
        if not self.wants_restart:
            await asyncio.to_thread(self.closing_backup)
        self.astro.close()
        self.cache.close()
        self.remote.close()
        self.db.close()

    # -- copies ------------------------------------------------------------------------------
    def backup_target(self) -> Path:
        chosen = self.paths.load_config().get("backup_dir")
        return Path(chosen) if chosen else self.paths.backups / "latest"

    def back_up(self, target: Path | None = None) -> dict[str, Any]:
        target = target or self.backup_target()
        if target.parent != self.paths.backups and not target.parent.exists():
            raise CortexaError("That folder is not there. Is the drive plugged in and shared with Linux?")
        last = {"n": -1}

        def tell(f: float) -> None:
            if int(f * 20) != last["n"]:
                last["n"] = int(f * 20)
                self.bus.publish("backup", progress=f)

        m = backup.save(self.db, self.paths.blobs, target, progress=tell)
        with self.db.begin() as tx:
            projects.set_setting(tx, "last_backup", {"at": m["saved_at"], "target": str(target), "files": m["files"], "bytes": m["bytes"]})
        self.bus.publish("backup", progress=1.0, done=True, at=m["saved_at"])
        return m

    def closing_backup(self) -> None:
        """When the owner leaves, the world is copied beside itself, and to the drive if it is in use."""
        problems = []
        drive = self.paths.load_config().get("drive_world")
        try:
            backup.save(self.db, self.paths.blobs, self.paths.backups / "latest")
        except (OSError, CortexaError, RuntimeError) as e:
            problems.append(f"The safety copy on this computer could not be made: {getattr(e, 'message', e)}")
        if drive and Path(drive).parent.exists():
            try:
                how = backup.relation(self.db, Path(drive))
                if how in ("none", "device_newer"):
                    backup.save(self.db, self.paths.blobs, Path(drive))
                elif how != "same":
                    problems.append("The world on the drive has moved on separately, so it was not replaced. Choose under Settings, Portable drive.")
            except (OSError, CortexaError, RuntimeError, sqlite3.Error) as e:
                problems.append(f"Your world could not be saved to the drive: {getattr(e, 'message', e)}")
        self.paths.save_config(closing_problem=" ".join(problems) or None)

    # -- upkeep --------------------------------------------------------------------------------
    def leftovers(self) -> dict[str, list[Path]]:
        """Files nothing uses any more, by what they were."""
        with self.db.begin() as tx:
            going = {j["id"] for j in tx.rows("job", state=list(ACTIVE))}
        return {
            "Maps and positions of earlier versions": upkeep.leftovers(self.paths.datasets, self.maps, self.heights),
            f"Copies of your world from before older updates (the newest {upkeep.KEPT_COPIES} stay)": upkeep.old_copies(self.paths.backups),
            f"Working files of flights and tests older than {upkeep.KEPT_DAYS} days (their results stay)": upkeep.old_workings(self.paths.runs, going),
        }

    def clear_leftovers(self) -> int:
        """At the owner's word only."""
        freed = 0
        for files in self.leftovers().values():
            for f in files:
                inside = [x for x in f.rglob("*") if x.is_file()] if f.is_dir() else [f]
                freed += sum(x.stat().st_size for x in inside)
                shutil.rmtree(f) if f.is_dir() else f.unlink()
        return freed

    def examine_data(self) -> dict[str, Any]:
        out = upkeep.examine(self.paths.datasets) | {"at": now_iso()}
        with self.db.begin() as tx:
            projects.set_setting(tx, "data_check", out)
        if out["damaged"]:
            self.maps.forget()
            self.heights.forget()
            self.setup.start()
        return out

    _program: int | None = None

    def _program_size(self, env: Path, size: Callable[[Path], int]) -> int:
        if self._program is None:  # it does not change while running
            self._program = size(env)
        return self._program

    # -- space ----------------------------------------------------------------------------------
    def storage(self) -> dict[str, Any]:
        def size(p: Path) -> int:
            return sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink()) if p.exists() else 0

        d = self.paths.datasets
        disk = shutil.disk_usage(self.paths.root)
        env = Path(sys.prefix)
        return {
            "parts": [
                {"id": "creations", "name": "Your world and designs", "bytes": size(self.paths.db.parent) - size(self.paths.cache_index) + size(self.paths.blobs)},
                {"id": "runs", "name": "Flight and test workings", "bytes": size(self.paths.runs)},
                {"id": "maps", "name": "Maps of the worlds", "bytes": size(d / "maps") + size(d / "terrain") + size(d / "clouds")},
                {"id": "skins", "name": "Real materials", "bytes": size(d / "skins")},
                {"id": "positions", "name": "Positions and names", "bytes": size(d / "kernels") + size(d / "names") + size(d / "cover") + size(d / "climate")},
                {"id": "cache", "name": "Close-up pictures (kept while there is room)", "bytes": int(self.cache.stats()["bytes"]), "cap": self.cache.cap},
                {"id": "surveys", "name": "Large surveys fetched whole", "bytes": size(d / "whole")},
                {"id": "backups", "name": "Safety copies on this computer", "bytes": size(self.paths.backups)},
                {"id": "program", "name": "The program", "bytes": self._program_size(env, size)},
            ],
            "disk_free": disk.free, "disk_total": disk.total,
        }


class Setup:
    """The first download of maps, positions and names, with progress and resume."""

    def __init__(self, s: Services) -> None:
        self.s = s
        self.running = False
        self.error = ""
        self.progress: dict[str, Any] = {"share": 0.0, "text": ""}
        self._lock = threading.Lock()

    def steps(self) -> list[dict[str, Any]]:
        d = self.s.paths.datasets
        terrain = [e for e in catalogue.of_kind("terrain") if e.get("local")]
        maps = self.s.maps.base_layers()
        return [
            {"id": "positions", "name": "Positions of the worlds", "ready": not kernels.missing_core(d), "weight": 240},
            {"id": "cover", "name": "Coastlines and ice", "ready": self.s.cover.ready, "weight": 10},
            {"id": "maps", "name": "Global maps", "ready": all(self.s.maps.pack(e["id"]).exists for e in maps), "weight": 120},
            {"id": "terrain", "name": "Mountains and valleys", "ready": all(self.s.heights.local_path(e).exists() for e in terrain), "weight": 130},
            {"id": "names", "name": "Place names", "ready": self.s.names.exists, "weight": 40},
            {"id": "skins", "name": "Real materials", "ready": self.s.skins.ready, "weight": 260},
        ]

    def state(self) -> dict[str, Any]:
        steps = self.steps()
        return {"steps": steps, "ready": all(x["ready"] for x in steps), "playable": steps[0]["ready"] and self.s.maps.pack("earth-blue-marble").exists,
                "running": self.running, "error": self.error, **self.progress}

    def start(self) -> None:
        with self._lock:
            if self.running:
                return
            self.running, self.error = True, ""
        threading.Thread(target=self._run, daemon=True).start()

    def run_blocking(self, tell: Any = None) -> None:
        self._tell = tell
        self.running, self.error = True, ""
        self._run()
        if self.error:
            raise CortexaError(self.error)

    _tell: Any = None

    def _run(self) -> None:
        d = self.s.paths.datasets
        steps = self.steps()
        total = sum(x["weight"] for x in steps if not x["ready"]) or 1
        done = 0.0

        def report(share: float, text: str, weight: float) -> None:
            value = min(0.999, (done + share * weight) / total)
            if value - self.progress["share"] > 0.004 or text != self.progress["text"]:
                self.progress = {"share": value, "text": text}
                self.s.bus.publish("setup", **self.progress)
                if self._tell:
                    self._tell(value, text)

        self.progress = {"share": 0.0, "text": "Starting"}
        failures: list[str] = []
        try:
            for x in steps:
                if x["ready"]:
                    continue
                w = x["weight"]
                try:
                    match x["id"]:
                        case "positions":
                            kernels.install(d, report=lambda f, t, w=w: report(f, t, w))
                            self.s.astro.reload()
                        case "maps":
                            self._many(self.s.maps.base_layers(), lambda e, f: self.s.maps.install(e, f),
                                       lambda f, t, w=w: report(f, t, w), first="earth-blue-marble")
                        case "terrain":
                            self._many([e for e in catalogue.of_kind("terrain") if e.get("local")],
                                       lambda e, f: self.s.heights.install(e, f), lambda f, t, w=w: report(f, t, w))
                        case "names":
                            self.s.names.install(lambda f, t, w=w: report(f, t, w))
                        case "skins":
                            self.s.skins.install(lambda f, t, w=w: report(f, t, w))
                            self.s.bus.publish("skins")
                        case "cover":
                            self.s.cover.install(lambda f, t, w=w: report(f, t, w))
                except Exception as e:  # one part failing, for whatever reason, must not keep the others away
                    failures.append(f"{x['name']}: {getattr(e, 'message', e)}")
                done += w
            self.error = "; ".join(failures)
        finally:
            self.running = False
            self.progress = {"share": 1.0 if not failures else done / total, "text": "" if not failures else "Some parts are still missing"}
            self.s.bus.publish("setup", **self.progress, done=True, error=self.error)

    @staticmethod
    def _many(entries: list[dict[str, Any]], work: Any, report: Any, first: str = "") -> None:
        """Several downloads side by side; one failing does not stop the others."""
        from concurrent.futures import ThreadPoolExecutor

        shares = dict.fromkeys((e["id"] for e in entries), 0.0)
        entries = sorted(entries, key=lambda e: e["id"] != first)
        problems: list[str] = []
        going: dict[str, str] = {}  # what is under way, so that the message never names something finished

        def tell() -> None:
            waiting = [t for i, t in list(going.items()) if shares[i] == 0]
            moving = [t for i, t in list(going.items()) if shares[i] > 0]
            report(sum(shares.values()) / len(shares), (moving or waiting or [""])[-1])

        def one(e: dict[str, Any]) -> None:
            going[e["id"]] = e["title"]
            tell()

            def step(f: float) -> None:
                going[e["id"]] = e["title"]
                shares[e["id"]] = f
                tell()
            try:
                work(e, step)
                shares[e["id"]] = 1.0
            except Exception as x:
                problems.append(f"{e['title']} ({getattr(x, 'message', x)})")
            finally:
                going.pop(e["id"], None)
                tell()

        if first:
            one(entries.pop(0))
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(one, entries))
        if problems:
            raise CortexaError(", ".join(problems))
