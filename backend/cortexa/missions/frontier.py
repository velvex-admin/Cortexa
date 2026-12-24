"""What has not been done yet (D-74). Worked out from the records; nothing is locked and nothing is stored."""

from __future__ import annotations

from typing import Any

from cortexa.registry.db import Tx

Row = dict[str, Any]


def _own(e: Row) -> bool:
    return bool((e["metrics"].get("learned")) and e["kind"] == "launch")


def listing(tx: Tx, project_id: str | None = None) -> list[Row]:
    rows = [e for e in tx.rows("experiment", order="created_at") if not project_id or e["project_id"] == project_id]
    flown = [e for e in rows if e["kind"] == "launch" and e["verdict"] == "holds"]
    trips = [e for e in rows if e["kind"] == "journey" and e["verdict"] == "holds" and e["setup"].get("ship")]
    out: list[Row] = []

    def add(key: str, name: str, how: str, hit: list[Row], so_far: str = "", go: str = "test") -> None:
        first = hit[0] if hit else None
        out.append({"key": key, "name": name, "how": how, "done": bool(first), "at": first["created_at"] if first else None, "test_id": first["id"] if first else None,
                    "so_far": "" if first else so_far, "go": go})

    heaviest = max((e["setup"].get("payload_kg") or 0 for e in flown), default=0) / 1000
    best = f"So far {heaviest:,.0f} t" if heaviest else ""
    add("own", "Orbit with a rocket of your own", "Design it in the rocket works and launch it.", [e for e in flown if _own(e)], go="works")
    add("t25", "25 tonnes in one flight", "Enough for a large ship or a room to live in.", [e for e in flown if (e["setup"].get("payload_kg") or 0) >= 25e3], best, "works")
    add("t100", "100 tonnes in one flight", "None of the ready-made rockets does that at its standard size.", [e for e in flown if (e["setup"].get("payload_kg") or 0) >= 1e5], best, "works")
    add("t250", "250 tonnes in one flight", "More than any real rocket has lifted.", [e for e in flown if (e["setup"].get("payload_kg") or 0) >= 2.5e5], best, "works")
    add("hurt", "Lose an engine and still reach orbit", "Several engines on one stage can cover for each other.", [e for e in flown if (e["metrics"].get("mishap") or {}).get("kind") == "engine_out"], go="works")
    for b, name in (("moon", "the Moon"), ("mars", "Mars"), ("mercury", "Mercury"), ("europa", "Europa")):
        add(f"off-{b}", f"Take off from {name}", "Claim a place there and launch from it.",
            [e for e in flown if e["lock"]["site"]["body"] == b])
    for t, name, tons in (("moon", "the Moon", 20), ("mars", "Mars", 20), ("jupiter", "Jupiter", 5), ("saturn", "Saturn", 5), ("neptune", "Neptune", 1), ("pluto", "Pluto", 1)):
        hit = [e for e in trips if e["setup"]["target"] == t and (e["setup"]["ship"].get("payload_kg") or 0) >= tons * 1000]
        lighter = max(((e["setup"]["ship"].get("payload_kg") or 0) / 1000 for e in trips if e["setup"]["target"] == t), default=0)
        add(f"to-{t}", f"{tons} t into orbit around {name}", "Plan the journey with a ship that has enough speed for it.", hit, f"So far {lighter:,.1f} t" if lighter else "", "works" if tons <= 5 else "test")
    worlds: dict[str, Row] = {}
    for e in flown:
        worlds.setdefault(e["lock"]["site"]["body"], e)
    five = list(worlds.values())
    add("five", "Launches from five worlds", "Each world pulls differently.", five[4:5], f"So far {len(five)}" if five else "")
    return out
