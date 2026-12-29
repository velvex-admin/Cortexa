"""Talks of the owner with the second mind, and the pack that makes them possible (D-131)."""

from __future__ import annotations

import shutil
import threading
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from cortexa.astro.frozen import EARTH_DAY
from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.ids import new_id, now_iso
from cortexa.data import downloads
from cortexa.expedition import plan as expedition
from cortexa.expedition import travel, ways
from cortexa.industry.register import register
from cortexa.laboratory import machine
from cortexa.registry import events
from cortexa.registry.db import Database
from cortexa.talk import dialog, tools
from cortexa.talk.engine import Engine, memory_mb
from cortexa.talk.packs import NEEDS, PACKS, RUNNER, Pack

SPARE = 1_500_000_000  # bytes that stay free for everything else
LIMITS = ["The words come from a language model. It can misunderstand, and what it says without a figure of Cortexa may be wrong.", "It cannot write a figure itself: every one comes from the register, from a comparison or from a calculation, and says which. Sentences with a figure in words are struck out. What stands in grey rests on no figure of Cortexa.",
          "It changes nothing. A sheet or an invention is a proposal; you press the button.", "It runs on this computer alone. Nothing of what you say leaves it.", "Not approved by anyone and not certified."]


class Talks:
    def __init__(self, db: Database, folder: Path, log: Path, evidence: Callable[[], list[dict[str, Any]]], astro: Any, tell: Callable[[], None]) -> None:
        self.db, self.folder, self._evidence, self.astro, self._tell = db, folder, evidence, astro, tell
        self.runner = folder / f"runner-{RUNNER.version}"
        self.engine = Engine(self.runner, log)
        self._stop = threading.Event()
        self._fetching: threading.Thread | None = None
        self.now: dict[str, Any] | None = None
        self.problem = ""
        self._busy: dict[str, dict[str, Any]] = {}  # talks that are being answered
        self._one = threading.Lock()  # one answer at a time

    # -- the pack -------------------------------------------------------------------------------------------------------------------------
    def _file(self, p: Pack) -> Path:
        return self.folder / p.url.rsplit("/", 1)[1]

    def ready(self) -> Pack | None:
        """The best model that is here."""
        return next((p for p in reversed(PACKS.values()) if self._file(p).exists()), None) if self.runner.exists() else None

    def about(self) -> dict[str, Any]:
        self.folder.mkdir(parents=True, exist_ok=True)
        rows = []
        for p in PACKS.values():
            f = self._file(p)
            part = f.with_name(f.name + ".part")
            have = f.stat().st_size if f.exists() else part.stat().st_size if part.exists() else 0
            rows.append({"id": p.id, "name": p.name, "about": p.about, "bytes": p.bytes + (0 if self.runner.exists() else RUNNER.unpacked), "have": have, "needs_mb": p.needs_mb, "licence": p.licence, "landing": p.landing,
                         "state": "here" if f.exists() and self.runner.exists() else "fetching" if self.now and self.now["id"] == p.id else "part" if have else "none"})
        r = self.ready()
        return {"packs": rows, "ready": r.id if r else None, "now": self.now, "problem": self.problem, "free": downloads.free(self.folder), "memory_mb": memory_mb(), "able": self.able(), "limits": LIMITS}

    def fetch(self, id: str) -> None:
        p = PACKS.get(id)
        if not p:
            raise NotFound("There is no such language model.")
        if self._fetching and self._fetching.is_alive():
            raise CortexaError("A language model is being fetched already.", status=409)
        if not self.able():
            raise CortexaError("The processor of this computer is too old for a language model: it lacks the instructions for it (AVX2).")
        f = self._file(p)
        part = f.with_name(f.name + ".part")
        missing = 0 if f.exists() else p.bytes - (part.stat().st_size if part.exists() else 0)
        missing += 0 if self.runner.exists() else RUNNER.unpacked + RUNNER.bytes
        free = downloads.free(self.folder)
        if missing > free - SPARE:
            raise CortexaError(f"This takes {missing / 1e9:.1f} GB. The disk has {free / 1e9:.1f} GB free, of which {SPARE / 1e9:.1f} GB stay free for the rest. Make room, or move the world to an external drive under Settings.")
        self._stop, self.problem = threading.Event(), ""
        self.now = {"id": id, "done": 0, "bytes": p.bytes, "step": "The program that runs it" if not self.runner.exists() else "The language model"}
        self._fetching = threading.Thread(target=self._fetch, args=(p, f), daemon=True, name="talk")
        self._fetching.start()

    def _fetch(self, p: Pack, f: Path) -> None:
        try:
            if not self.runner.exists():
                self._install()
            if not f.exists() and not self._stop.is_set():
                assert self.now
                self.now["step"] = "The language model"

                def step(n: int) -> None:
                    if self.now:
                        self.now["done"] = n
                if downloads.large(p.url, f, p.bytes, self._stop, step):
                    self.now["step"] = "It is being checked"
                    if downloads.sha256(f) != p.sha256:
                        f.unlink()
                        raise CortexaError("The language model arrived damaged. Fetch it again.")
        except (CortexaError, OSError) as e:
            self.problem = e.message if isinstance(e, CortexaError) else str(e)
        finally:
            self.now = None
            self._tell()

    @staticmethod
    def able() -> bool:
        """Whether this processor has the instructions that the program needs."""
        try:
            flags = next(x for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("flags")).split()
        except (OSError, StopIteration):
            return False
        return set(NEEDS) <= set(flags)

    def _install(self) -> None:
        """Fetches the program, checks it, and unpacks it beside the models. It becomes no part of Cortexa's own installation."""
        wheel, half = self.folder / "runner.whl", self.folder / "runner.half"
        downloads.fetch(RUNNER.url, wheel, expected=RUNNER.sha256)
        shutil.rmtree(half, ignore_errors=True)
        with zipfile.ZipFile(wheel) as z:
            if any(n.startswith("/") or ".." in Path(n).parts for n in z.namelist()):
                raise CortexaError("The program that runs the language model has an unusual form. It was not unpacked.")
            z.extractall(half)
        half.rename(self.runner)
        wheel.unlink()

    def halt(self) -> None:
        self._stop.set()

    def remove(self, id: str) -> int:
        """Gives the room of one model back. The program that runs it goes with the last one."""
        p = PACKS.get(id)
        if not p:
            raise NotFound("There is no such language model.")
        if self._fetching and self._fetching.is_alive():
            raise CortexaError("Stop the fetching first.", status=409)
        self.engine.stop()
        room = downloads.forget(self._file(p))
        if not any(self._file(q).exists() for q in PACKS.values()):
            shutil.rmtree(self.runner, ignore_errors=True)
        return room

    def rest(self) -> None:
        self.engine.rest()

    def close(self) -> None:
        self._stop.set()
        self.engine.stop()

    # -- talks ---------------------------------------------------------------------------------------------------------------------------------
    def listing(self, project: str) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            return [{"id": r["id"], "title": r["title"], "machine_id": r["machine_id"], "updated_at": r["updated_at"], "turns": len(r["turns"])} for r in tx.rows("talk", order="updated_at", desc=True, project_id=project, state="active")]

    def begin(self, project: str, machine_id: str | None) -> str:
        with self.db.begin() as tx:
            tx.need("project", project)
            name = tx.need("machine", machine_id)["name"] if machine_id else ""
            now = now_iso()
            row = tx.insert("talk", id=new_id(), project_id=project, title=f"About {name}" if name else "New talk", machine_id=machine_id, turns=[], state="active", created_at=now, updated_at=now)
            events.record(tx, "talk.begun", project_id=project, subject_type="talk", subject_id=row["id"], name=row["title"])
        return str(row["id"])

    def full(self, id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            r = tx.need("talk", id)
            m = tx.need("machine", r["machine_id"]) if r["machine_id"] else None
        return {"id": id, "project_id": r["project_id"], "title": r["title"], "turns": r["turns"], "machine": {"id": m["id"], "name": m["name"]} if m else None, "busy": self._busy.get(id)}

    def put_away(self, id: str) -> None:
        with self.db.begin() as tx:
            tx.need("talk", id)
            tx.update("talk", id, state="archived", updated_at=now_iso())

    def _add(self, id: str, turn: dict[str, Any], title: str = "") -> None:
        with self.db.begin() as tx:
            r = tx.need("talk", id)
            tx.update("talk", id, turns=[*r["turns"], turn], updated_at=now_iso(), **({"title": title} if title and r["title"] == "New talk" else {}))

    def say(self, id: str, text: str) -> None:
        """Takes what the owner says; the answer is worked out beside and appears in the talk."""
        text = text.strip()[:4000]
        if not text:
            raise CortexaError("Say something first.")
        p = self.ready()
        if not p:
            raise CortexaError("No language model is here yet. Fetch one first.")
        if id in self._busy:
            raise CortexaError("It is still answering.", status=409)
        self._add(id, {"who": "owner", "text": text, "at": now_iso()}, " ".join(text.split())[:60])
        self._busy[id] = {"step": "It wakes up", "since": now_iso()}
        threading.Thread(target=self._answer, args=(id, text, p), daemon=True, name="answer").start()

    def _answer(self, id: str, text: str, p: Pack) -> None:
        def tell(step: str) -> None:
            self._busy[id]["step"] = step
        try:
            with self._one:
                self.engine.start(self._file(p), p.needs_mb)
                with self.db.begin() as tx:
                    r = tx.need("talk", id)
                    m = tx.need("machine", r["machine_id"]) if r["machine_id"] else None
                t = tools.Talk(text, register(), self._evidence, {"id": m["id"], "name": m["name"], "plan": m["draft"]} if m else None, self._ways)
                a = dialog.turn(self.engine, t, r["turns"], tell)
            turn = {"who": "mind", "at": now_iso(), "model": p.id, **a}
        except CortexaError as e:
            turn = {"who": "mind", "at": now_iso(), "text": e.message, "pieces": [{"text": e.message}], "failed": True, "facts": [], "offers": [], "did": [], "out": 0, "rests": True}
        except Exception as e:  # the owner must not wait for an answer that will never come
            text = f"Something in Cortexa failed while it was answering: {type(e).__name__}. Ask in another way."
            turn = {"who": "mind", "at": now_iso(), "text": text, "pieces": [{"text": text}], "failed": True, "facts": [], "offers": [], "did": [], "out": 0, "rests": True}
        finally:
            self._busy.pop(id, None)
        self._add(id, turn)
        self._tell()

    def _ways(self, more: dict[str, Any]) -> dict[str, Any]:
        v = expedition.begin("long")
        v |= {"cover": more["cover"]} | ({"drive": "nuclear", "isp": 900.0, "tanks": 35.0} if more["drive"] == "nuclear" else {})
        return ways.possible(v, travel.Skies(self.astro, self.astro.et(EARTH_DAY)))

    def take(self, id: str, turn: int, number: int) -> dict[str, Any]:
        """The plan of a proposed sheet, for a new machine."""
        with self.db.begin() as tx:
            r = tx.need("talk", id)
        try:
            o = r["turns"][turn]["offers"][number]
        except (IndexError, KeyError):
            raise CortexaError("There is no such proposal.") from None
        if o["kind"] != "sheet":
            raise CortexaError("That is no sheet.")
        return {"project_id": r["project_id"], "name": o["name"], "plan": machine.clean(o["plan"])}

    def about_machine(self, id: str, machine_id: str) -> None:
        with self.db.begin() as tx:
            tx.need("talk", id)
            tx.need("machine", machine_id)
            tx.update("talk", id, machine_id=machine_id, updated_at=now_iso())
