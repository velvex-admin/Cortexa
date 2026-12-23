"""Official place names on every mapped world (D-51), searchable and sorted by importance."""

from __future__ import annotations

import json
import math
import sqlite3
import threading
from pathlib import Path
from typing import Any

from cortexa.core.errors import NotFound
from cortexa.data import catalogue, downloads, shapes

EARTH_KINDS = {
    "range/mtn": "Mountain range", "peak": "Peak", "cape": "Cape", "pole": "Pole", "waterfall": "Waterfall",
    "island group": "Islands", "pen/cape": "Peninsula", "geoarea": "Region", "tundra": "Tundra", "ocean": "Ocean",
    "sea": "Sea", "bay": "Bay", "gulf": "Gulf", "strait": "Strait", "channel": "Channel", "sound": "Sound",
}
IAU_WORDS = {
    "Crater, craters": "Crater", "Satellite Feature": "Crater", "Mare, maria": "Sea of lava", "Mons, montes": "Mountain",
    "Vallis, valles": "Valley", "Planitia, planitiae": "Low plain", "Planum, plana": "High plain", "Rupes, rupēs": "Cliff",
    "Chasma, chasmata": "Canyon", "Landing site name": "Landing site", "Sinus, sinūs": "Bay of lava",
    "Lacus, lacūs": "Small lava plain", "Palus, paludes": "Small lava plain", "Oceanus, oceani": "Ocean of lava",
    "Tholus, tholi": "Dome", "Patera, paterae": "Volcanic basin", "Terra, terrae": "Highland", "Rima, rimae": "Fissure",
    "Dorsum, dorsa": "Ridge", "Catena, catenae": "Crater chain", "Fossa, fossae": "Trench", "Linea, lineae": "Line",
    "Regio, regiones": "Region", "Macula, maculae": "Dark spot", "Vastitas, vastitates": "Vast plain",
}


class Names:
    def __init__(self, datasets: Path) -> None:
        self.datasets = datasets
        self.path = datasets / "names" / "names.sqlite"
        self._local = threading.local()

    @property
    def exists(self) -> bool:
        return self.path.exists()

    # -- building -----------------------------------------------------------------
    def install(self, report: Any = lambda *_: None) -> None:
        if self.exists:
            return
        folder = self.path.parent
        folder.mkdir(parents=True, exist_ok=True)
        rows: list[tuple[Any, ...]] = []
        sources = catalogue.of_kind("names")
        for i, e in enumerate(sources):
            report(i / len(sources), e["title"])
            if "url" in e:
                f = folder / f"{e['id']}.zip"
                sha = downloads.fetch(e["url"], f)
                rows += self._earth(e, f) if e["body"] == "earth" else self._iau(e, f)
                f.unlink()
                catalogue.note_installed(self.datasets, e["id"], sha256=sha)
            else:
                rows += self._landmarks(e)
        part = self.path.with_suffix(".part")
        part.unlink(missing_ok=True)
        c = sqlite3.connect(part)
        c.execute("""CREATE TABLE place (id INTEGER PRIMARY KEY, body TEXT, name TEXT, kind TEXT, lat REAL, lon REAL,
                     size_km REAL, rank REAL, origin TEXT, region TEXT, link TEXT, source TEXT)""")
        c.executemany("INSERT INTO place (body,name,kind,lat,lon,size_km,rank,origin,region,link,source) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
        c.execute("CREATE INDEX place_where ON place(body, rank, lat, lon)")
        c.execute("CREATE VIRTUAL TABLE find USING fts5(name, region, kind, content='place', content_rowid='id', "
                  "tokenize='unicode61 remove_diacritics 2', prefix='2 3 4')")
        c.execute("INSERT INTO find(rowid, name, region, kind) SELECT id, name, region, kind FROM place")
        c.commit()
        c.execute("VACUUM")
        c.close()
        part.replace(self.path)

    @staticmethod
    def _iau(e: dict[str, Any], f: Path) -> list[tuple[Any, ...]]:
        out = []
        for r in shapes.attributes(f):
            if "Adopted" not in r.get("approval", "") or not r["name"]:
                continue
            size = float(r["diameter"] or 0)
            lon = (float(r["center_lon"]) + 180) % 360 - 180
            minor = r["type"] == "Satellite Feature"
            kind = IAU_WORDS.get(r["type"], r["type"].split(",")[0])
            # rank: smaller shows earlier; 0 is the largest feature of its world
            rank = 12 - math.log2(max(size, 0.2) + 1) + (3 if minor else 0)
            if kind == "Landing site":
                rank = 3
            out.append((e["body"], r["name"], kind, float(r["center_lat"]), lon, size, rank, r.get("origin", ""),
                        r.get("quad_name", ""), r.get("link", ""), e["id"]))
        return out

    @staticmethod
    def _earth(e: dict[str, Any], f: Path) -> list[tuple[Any, ...]]:
        rows, out = shapes.attributes(f), []
        geo = shapes.geometry(f)
        for r, g in zip(rows, geo, strict=True):
            wiki = r.get("wikidataid", "")
            link = f"https://www.wikidata.org/wiki/{wiki}" if wiki else ""
            if e["id"] == "names-earth-places":
                people = int(float(r["pop_max"] or 0))
                kind = "Capital city" if r["adm0cap"] == "1" else "City" if people > 100_000 else "Town" if people > 2000 else "Settlement"
                if "station" in r["featurecla"].lower():
                    kind = "Research station"
                rank = float(r["min_zoom"] or 8) + 1
                out.append(("earth", r["name"], kind, float(r["latitude"]), float(r["longitude"]), None, rank,
                            f"{people:,} people" if people > 0 else "", r["adm0name"], link, e["id"]))
                continue
            if not g or not r.get("name"):
                continue
            name = r["name"].title() if r["name"].isupper() else r["name"]
            if e["id"] == "names-earth-countries":
                lat, lon = float(r["label_y"]), float(r["label_x"])
                people = float(r["pop_est"] or 0)
                out.append(("earth", r.get("name_long") or name, "Country", lat, lon, None, float(r["min_label"] or 3) - 0.5,
                            f"{people / 1e6:.1f} million people" if people > 1e6 else "", r["continent"], link, e["id"]))
                continue
            lon, lat = shapes.label_point(g) if len(g[0]) > 1 else (float(g[0][0, 0]), float(g[0][0, 1]))
            cla = r["featurecla"].lower()
            kind = EARTH_KINDS.get(cla, r["featurecla"].capitalize())
            rank = float(r.get("min_label") or r.get("min_zoom") or 6)
            elevation = r.get("elevation", "")
            origin = f"{float(elevation):,.0f} m high" if elevation and float(elevation) > 0 else ""
            out.append(("earth", name, kind, lat, lon, None, rank, origin, r.get("region", ""), link, e["id"]))
        return out

    @staticmethod
    def _landmarks(e: dict[str, Any]) -> list[tuple[Any, ...]]:
        data = json.loads((catalogue.FOLDER / e["file"]).read_text())
        return [(p["body"], p["name"], p["kind"], p["lat"], p["lon"], None, p.get("rank", 3), p["note"], "", "", e["id"])
                for p in data["places"]]

    # -- using ----------------------------------------------------------------------
    def _c(self) -> sqlite3.Connection | None:
        c = getattr(self._local, "c", None)
        if c is None and self.exists:
            c = self._local.c = sqlite3.connect(f"file:{self.path}?mode=ro&immutable=1", uri=True)
            c.row_factory = sqlite3.Row
        return c

    def search(self, text: str, limit: int = 12, body: str | None = None) -> list[dict[str, Any]]:
        c = self._c()
        words = [w for w in "".join(ch if ch.isalnum() else " " for ch in text).split() if w]
        if c is None or not words:
            return []
        query = " ".join(f'"{w}"*' for w in words)
        rows = c.execute(
            """SELECT p.* FROM find JOIN place p ON p.id=find.rowid WHERE find MATCH ? AND (? IS NULL OR p.body=?)
               ORDER BY (lower(p.name)=lower(?)) DESC, (lower(p.name) LIKE lower(?)||'%') DESC, p.rank LIMIT ?""",
            (query, body, body, text.strip(), text.strip(), limit)).fetchall()
        return [dict(r) for r in rows]

    def within(self, body: str, south: float, west: float, north: float, east: float, rank: float,
               limit: int = 120) -> list[dict[str, Any]]:
        """The most important names inside a frame; `west` may be greater than `east` across 180°."""
        c = self._c()
        if c is None:
            return []
        across = "(lon>=? AND lon<=?)" if west <= east else "(lon>=? OR lon<=?)"
        rows = c.execute(f"SELECT * FROM place WHERE body=? AND rank<=? AND lat>=? AND lat<=? AND {across} "
                         "ORDER BY rank LIMIT ?", (body, rank, south, north, west, east, limit)).fetchall()
        return [dict(r) for r in rows]

    def sights(self, body: str | None = None, limit: int = 40) -> list[dict[str, Any]]:
        """Landing sites and other places chosen for Cortexa, then the largest named features."""
        c = self._c()
        if c is None:
            return []
        rows = c.execute("SELECT * FROM place WHERE source=? AND (? IS NULL OR body=?) ORDER BY body, rank, name LIMIT ?",
                         ("names-landmarks", body, body, limit)).fetchall()
        if body and len(rows) < 6:
            have = {r["name"] for r in rows}
            rows += [r for r in c.execute("SELECT * FROM place WHERE body=? ORDER BY rank LIMIT 14", (body,)) if r["name"] not in have]
        return [dict(r) for r in rows[:limit]]

    def nearest(self, body: str, lat: float, lon: float, radius_deg: float = 6) -> dict[str, Any] | None:
        """The name that best describes a spot: something it lies inside, else something close."""
        c = self._c()
        if c is None:
            return None
        wide = min(180.0, radius_deg / max(0.02, math.cos(math.radians(lat))))
        west, east = (lon - wide + 180) % 360 - 180, (lon + wide + 180) % 360 - 180
        best, score = None, math.inf
        for r in self.within(body, lat - radius_deg, west if wide < 180 else -180, lat + radius_deg,
                             east if wide < 180 else 180, 99, 4000):
            dlon = (r["lon"] - lon + 180) % 360 - 180
            d = math.hypot(r["lat"] - lat, dlon * math.cos(math.radians(lat)))
            s = d + r["rank"] * 0.04
            if s < score:
                best, score = {**r, "distance_deg": d}, s
        return best

    def get(self, id: int) -> dict[str, Any]:
        c = self._c()
        r = c.execute("SELECT * FROM place WHERE id=?", (id,)).fetchone() if c else None
        if r is None:
            raise NotFound("That place is not in the list of names.")
        return dict(r)

    def count(self) -> int:
        c = self._c()
        return c.execute("SELECT count(*) FROM place").fetchone()[0] if c else 0
