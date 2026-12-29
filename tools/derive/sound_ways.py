"""Makes backend/cortexa/flight/ways.npz: how the air of every launch site and wind carries sound, by the calculation in `flight/waves.py`.

    PYTHONPATH=backend python tools/derive/sound_ways.py        # about ten minutes on four cores
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cortexa.environment import atmosphere
from cortexa.flight import hearing, waves, wind


def one(task: tuple[str, int, float, float, float]) -> tuple[str, int, np.ndarray]:
    """Key, place in the table, bearing, metres (0: all distances of the table), tone."""
    key, i, bearing, metres, hz = task
    if key == "artemis":
        n = hearing.night()["air"]
        air = [np.interp(hearing.Z, n["z"], n[k]) for k in ("warm", "east", "north")]
    else:
        w = None if key == "still" else wind.kept(key)
        air = [np.array([atmosphere.earth(float(z)).temperature for z in hearing.Z]), *(w.at(hearing.Z) if w else (np.zeros(len(hearing.Z)),) * 2)]
    c = hearing.toward(bearing, *air)
    if metres:
        return key, i, waves.carried(c, hearing.Z, hz, (metres,), hearing.NIGHT_HIGH)[0]
    return key, i, waves.carried(c, hearing.Z, hz, tuple(1000 * k for k in hearing.KM[1:]), hearing.HIGH)


def main() -> None:
    tasks = []
    stations = hearing.stations()
    for t, hz in enumerate(waves.TONES):
        tasks += [("artemis", t * len(stations) + i, s["bearing"], s["m"], hz) for i, s in enumerate(stations)]
        for key in ("still", *wind.keys()):
            tasks += [(key, t * 8 + i, b if key != "still" else 0.0, 0.0, hz) for i, b in enumerate(hearing.DIRS) if key != "still" or i == 0]
    parts: dict[str, dict[int, np.ndarray]] = {}
    with ProcessPoolExecutor(4) as pool:
        for n, (key, i, table) in enumerate(pool.map(one, tasks, chunksize=4)):
            parts.setdefault(key, {})[i] = table
            if n % 200 == 0:
                print(n, "of", len(tasks), flush=True)
    out = {}
    for key, rows in parts.items():
        if key == "still":
            rows = {t * 8 + d: rows[t * 8] for t in range(len(waves.TONES)) for d in range(8)}
        whole = np.array([rows[i] for i in sorted(rows)])
        out[key] = np.round(whole.reshape(len(waves.TONES), -1, *whole.shape[1:]) * 2).astype(np.int8)
    np.savez_compressed(waves.FILE, **out)
    print(waves.FILE, waves.FILE.stat().st_size, file=sys.stderr)


if __name__ == "__main__":
    main()
