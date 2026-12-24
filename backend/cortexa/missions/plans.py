"""Plans drawn on the mission board of version 2.1 and before (D-36). The board has been replaced by programmes (D-87); what was drawn can still be read."""

from __future__ import annotations

from typing import Any

from cortexa.registry.db import Tx


def drawn(tx: Tx, id: str) -> dict[str, Any]:
    return {**tx.need("mission", id), "nodes": tx.rows("mission_node", mission_id=id), "links": tx.rows("dependency", mission_id=id)}
