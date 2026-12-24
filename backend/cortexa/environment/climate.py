"""Everyday weather on Earth, from NASA POWER's twenty-year averages. Asked once per place, then kept."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortexa.core.files import write_whole
from cortexa.core.errors import Unavailable
from cortexa.data.remote import Missing, Remote

FIELDS = "T2M,T2M_MAX,T2M_MIN,WS10M,WS10M_MAX,PS,ALLSKY_SFC_SW_DWN,PRECTOTCORR"
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


class Climate:
    def __init__(self, datasets: Path, remote: Remote) -> None:
        self.folder, self.remote = datasets / "climate", remote

    def at(self, lat: float, lon: float) -> dict[str, Any]:
        la, lo = round(lat * 4) / 4, round(lon * 4) / 4
        f = self.folder / f"{la:+06.2f}{lo:+07.2f}.json"
        if f.exists():
            kept = json.loads(f.read_text())
            if "height" in kept or not self.remote.enabled:
                return kept
        url = ("https://power.larc.nasa.gov/api/temporal/climatology/point?community=RE&format=JSON"
               f"&parameters={FIELDS}&latitude={la}&longitude={lo}")
        try:
            answer = self.remote.get(url, seconds=25).json()
            data, field = answer["properties"]["parameter"], answer["geometry"]["coordinates"][2]
        except (Missing, KeyError, IndexError, ValueError) as e:
            raise Unavailable("There are no weather averages for this place.") from e
        except Unavailable:
            if f.exists():  # kept by an earlier version, without the average height of the field
                return json.loads(f.read_text())
            raise
        out = {k: {m: v for m, v in months.items() if v is not None and v > -900} for k, months in data.items()} | {"height": field}
        write_whole(f, json.dumps(out))
        return out
