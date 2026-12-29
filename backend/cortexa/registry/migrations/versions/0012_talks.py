"""Talks with the second mind (D-131)."""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE talk (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), title TEXT NOT NULL, machine_id TEXT, turns TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('active','archived')), created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE TRIGGER talk_identity BEFORE UPDATE OF id, project_id, created_at ON talk BEGIN SELECT RAISE(ABORT, 'a talk keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
