"""Expeditions to Mars (D-128)."""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE expedition (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, aim TEXT NOT NULL DEFAULT '', draft TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('active','archived')), created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE TRIGGER expedition_no_delete BEFORE DELETE ON expedition BEGIN SELECT RAISE(ABORT, 'expedition history cannot be deleted'); END")
    op.execute("CREATE TRIGGER expedition_identity BEFORE UPDATE OF id, project_id, created_at ON expedition BEGIN SELECT RAISE(ABORT, 'an expedition keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
