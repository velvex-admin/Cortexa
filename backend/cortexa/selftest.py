"""A short examination of this installation, in plain words (T5: run on the owner's own machine)."""

from __future__ import annotations

import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from cortexa import __version__
from cortexa.core.settings import default_data_root


def run() -> int:
    from cortexa.api import app as web
    from cortexa.astro import kernels
    from cortexa.astro.bodies import BODIES
    from cortexa.astro.service import Astronomy
    from cortexa.core.settings import Paths
    from cortexa.geometry import recipe
    from cortexa.geometry.client import GeometryClient
    from cortexa.registry import backup, projects
    from cortexa.registry.db import Database
    from cortexa.simulation import stress, verify

    data = default_data_root()
    bad = 0

    def check(name: str, work: Callable[[], str]) -> None:
        nonlocal bad
        t = time.monotonic()
        try:
            said = work()
            print(f"  ok      {name}: {said} ({time.monotonic() - t:.1f} s)")
        except Exception as e:
            bad += 1
            print(f"  FAILED  {name}: {type(e).__name__}: {e}")

    def interface() -> str:
        assert (web.WEB / "index.html").exists(), "the interface files are missing"
        return "the interface is here"

    def shapes() -> str:
        with tempfile.TemporaryDirectory() as t:
            k = GeometryClient(Path(t))
            r = {**recipe.blank(), "features": [{"id": "a", "type": "box", "op": "add", "size": {"length": 2, "width": 3, "height": 4}, "at": [0, 0, 0],
                                                 "turn": [0, 0, 0], "look": "white", "repeat": None}]}
            answer, _ = k.call("build", recipe=r, preview=True, timeout=90)
            k.close()
            assert abs(answer["properties"]["volume_m3"] - 24) < 1e-9
            return "a 2 × 3 × 4 block measures 24 cubic metres"

    def flights() -> str:
        results = verify.run()
        assert all(r["ok"] for r in results), ", ".join(r["name"] for r in results if not r["ok"])
        return f"{len(results)} textbook examples reproduced"

    def worlds() -> str:
        missing = kernels.missing_core(data / "datasets")
        assert not missing, "not downloaded yet: " + ", ".join(missing)
        a = Astronomy(data / "datasets")
        try:
            for b in BODIES.values():
                if b.parent:
                    for t in np.linspace(3e8, 1.5e9, 9):
                        r = float(np.linalg.norm(a.state(b.id, float(t), b.parent)[:3]))
                        assert 0.4 * b.orbit < r < 1.7 * b.orbit, f"{b.name} is out of place"
        finally:
            a.close()
        return f"{len(BODIES)} worlds are where they should be"

    def copies() -> str:
        with tempfile.TemporaryDirectory() as t:
            p = Paths(Path(t) / "w")
            p.create()
            db = Database(p.db)
            with db.begin() as tx:
                projects.create(tx, "Trial", "")
            out = backup.drill(db, p)
            db.close()
            assert out["ok"], out.get("reason")
        return "a copy was made, opened and compared"

    def solver() -> str:
        assert stress.SOLVER.exists(), "missing"
        return "ready"

    def proving() -> str:
        from cortexa.proving.judges import JUDGES, trust

        found = [c for id in JUDGES for c in trust(id)]
        wrong = [c["name"] for c in found if not c["agrees"]]
        assert not wrong, "not reproduced: " + "; ".join(wrong)
        return f"{len(found)} published cases are reproduced"

    def operating() -> str:
        from cortexa.environment.martian import MarsClimate
        from cortexa.operating import reference

        a = Astronomy(data / "datasets")
        try:
            found = reference.cases(a, MarsClimate())
        finally:
            a.close()
        wrong = [c.name for c in found if not c.agrees]
        assert not wrong, "not reproduced: " + "; ".join(wrong)
        return f"{len(found)} published cases are reproduced"

    def repeating() -> str:
        """A result goes into a file for others and comes out of it the same."""
        import json

        from cortexa.evidence import dossier, repeat
        from cortexa.proving import sealed, trials
        from cortexa.proving.judges import judge
        from cortexa.proving.surroundings import steady

        j = judge("plant")
        values = j.KIND.clean(j.KIND.begin())
        cases = [sealed.seal(trials.Case("Steady air of Mars", steady("Mars", gas="co2", pressure=700.0, air=220.0, ground=220.0, gravity=3.72), values))]
        result = json.loads(json.dumps(trials.run(j, [sealed.unseal(c) for c in cases]), default=float))
        record = {"id": "1", "kind": "proving", "what": "plant", "title": "Self-test", "created_at": "2026-12-31", "program": __version__, "verdict": "holds", "summary": "", "metrics": {"cases": result["cases"]}, "sealed": cases}
        body = dossier.pack({"format": repeat.FORMAT, "program": __version__, "title": "Self-test", "about": {"line": ""}, "records": [record], "values": [], "comparisons": [], "trust": [], "standard": "", "limits": [], "assumptions": []})
        found = repeat.everything(repeat.unpack(body))[0]["again"]
        assert found and found["same"], found
        return f"{found['compared']} figures calculated again from a file"

    def searching() -> str:
        """The search finds published best answers, in several processes at once."""
        from cortexa.search import reference
        from cortexa.search.hands import together

        works = (reference.vessel, reference.spring, reference.himmelblau)
        assert together(works, lambda w, _: w(), lambda _: None) == [w() for w in works], "several processes do not give the same answer as one"
        reference.trusted()
        return f"{len(works)} published best answers are found"

    def room() -> str:
        free = shutil.disk_usage(data).free / 1e9
        assert free > 1, f"only {free:.1f} GB free"
        return f"{free:.1f} GB free"

    print("Checking Cortexa:")
    for name, work in (("Interface", interface), ("Shapes", shapes), ("Flights", flights), ("Worlds", worlds), ("Safety copies", copies),
                       ("Stress solver", solver), ("Proving ground", proving), ("Operations", operating), ("Repeating", repeating), ("Search", searching), ("Disk", room)):
        check(name, work)
    print("Everything works." if not bad else f"{bad} of 11 checks did not pass.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run())
