"""Inquiries into flights that did not go as planned (D-113). `hidden` is what was wrong; it leaves the program only when it has been found or given up."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE inquiry (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), flight_id TEXT NOT NULL UNIQUE REFERENCES experiment(id), type TEXT NOT NULL, type_name TEXT NOT NULL,
  day REAL NOT NULL, grounds INTEGER NOT NULL, hidden TEXT NOT NULL, setup TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open','named','revealed','closed')),
  result TEXT NOT NULL DEFAULT '{}', updated_at TEXT NOT NULL, created_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE INDEX inquiry_type ON inquiry(type, state)")
    op.execute("CREATE TRIGGER inquiry_no_delete BEFORE DELETE ON inquiry BEGIN SELECT RAISE(ABORT, 'inquiry history cannot be deleted'); END")
    op.execute("CREATE TRIGGER inquiry_identity BEFORE UPDATE OF id, project_id, flight_id, type, type_name, day, grounds, hidden, setup, created_at ON inquiry BEGIN SELECT RAISE(ABORT, 'what happened cannot be rewritten'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
