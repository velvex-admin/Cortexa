"""Break-ups in orbit (D-116). The fragments themselves are calculated again from these figures, always the same."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE cloud (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), craft TEXT NOT NULL, name TEXT NOT NULL, day REAL NOT NULL, kind TEXT NOT NULL CHECK (kind IN ('explosion','collision')),
  why TEXT NOT NULL, fixed TEXT NOT NULL, mass REAL NOT NULL, stage INTEGER NOT NULL, count REAL NOT NULL, created_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE TRIGGER cloud_no_delete BEFORE DELETE ON cloud BEGIN SELECT RAISE(ABORT, 'what happened in orbit cannot be deleted'); END")
    op.execute("CREATE TRIGGER cloud_no_update BEFORE UPDATE ON cloud BEGIN SELECT RAISE(ABORT, 'what happened in orbit cannot be rewritten'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
