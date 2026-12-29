"""Machines from the laboratory of principles (D-126)."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE machine (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, aim TEXT NOT NULL DEFAULT '', draft TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('active','archived')), created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE TRIGGER machine_no_delete BEFORE DELETE ON machine BEGIN SELECT RAISE(ABORT, 'machine history cannot be deleted'); END")
    op.execute("CREATE TRIGGER machine_identity BEFORE UPDATE OF id, project_id, created_at ON machine BEGIN SELECT RAISE(ABORT, 'a machine keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
