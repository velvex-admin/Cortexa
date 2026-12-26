"""Days beside the fixed date, single things with a serial number, and work that takes days (D-107).

The real things of 31 December 2026 stand in the register; `thing` holds only those that came into being afterwards. What happens to either
is written into `thing_event`. The state of a thing is worked out from these, never stored, so a flight set aside takes its traces with it.
"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE thing (
  id TEXT PRIMARY KEY, project_id TEXT REFERENCES project(id), kind TEXT NOT NULL, type TEXT NOT NULL, serial TEXT NOT NULL, name TEXT NOT NULL,
  day REAL NOT NULL, flight_id TEXT REFERENCES experiment(id), payload TEXT NOT NULL DEFAULT '{}', built TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL,
  UNIQUE (type, serial)) STRICT""")
    op.execute("""CREATE TABLE thing_event (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, thing_id TEXT NOT NULL, day REAL NOT NULL, kind TEXT NOT NULL, flight_id TEXT REFERENCES experiment(id),
  work_id TEXT, payload TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE INDEX thing_event_thing ON thing_event(thing_id, day)")
    op.execute("""CREATE TABLE work (
  id TEXT PRIMARY KEY, project_id TEXT REFERENCES project(id), kind TEXT NOT NULL, title TEXT NOT NULL, first REAL NOT NULL, last REAL NOT NULL CHECK (last >= first),
  things TEXT NOT NULL, flight_id TEXT REFERENCES experiment(id), payload TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL, withdrawn_at TEXT) STRICT""")
    op.execute("CREATE INDEX work_last ON work(last)")
    for t in ("thing", "thing_event", "work"):
        op.execute(f"CREATE TRIGGER {t}_no_delete BEFORE DELETE ON {t} BEGIN SELECT RAISE(ABORT, '{t} history cannot be deleted'); END")
    op.execute("CREATE TRIGGER thing_event_no_update BEFORE UPDATE ON thing_event BEGIN SELECT RAISE(ABORT, 'what happened to a thing cannot be rewritten'); END")
    op.execute("CREATE TRIGGER thing_identity BEFORE UPDATE OF id, project_id, kind, type, serial, day, flight_id, payload, built, created_at ON thing BEGIN SELECT RAISE(ABORT, 'a thing keeps its identity'); END")
    op.execute("CREATE TRIGGER work_identity BEFORE UPDATE OF id, project_id, kind, title, first, last, things, flight_id, payload, created_at ON work BEGIN SELECT RAISE(ABORT, 'work that was begun cannot be rewritten'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
