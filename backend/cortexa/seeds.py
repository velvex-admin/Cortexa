"""The start of the world of December 2026 (D-77, D-79).

There is one world, with one project of the owner's in it. What the owner made with version 1 belonged to a game with other
worlds and invented rockets: it is put away, never deleted, and can be brought back under Settings, Projects.
"""

from __future__ import annotations

from cortexa.registry import projects
from cortexa.registry.db import Tx

MARK = "world_2026"
NAME = "World of December 2026"
ABOUT = "Earth, the Moon and Mars on 31 December 2026."


def begin(tx: Tx) -> bool:
    """Make the new world once. True when something from version 1 was put away."""
    if projects.get_setting(tx, MARK):
        return False
    old = [p for p in projects.listing(tx) if p["status"] != "archived"]
    for p in old:
        projects.change(tx, p["id"], status="archived")
    new = projects.create(tx, NAME, ABOUT, seeded=True)
    projects.set_setting(tx, "active_project", new["id"])
    projects.set_setting(tx, MARK, {"project": new["id"], "put_away": len(old)})
    projects.set_setting(tx, "preferences", {**projects.get_setting(tx, "preferences", {}), "welcomed": False})
    return bool(old)
