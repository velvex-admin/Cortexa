"""Plans of operations that the owner runs day by day (D-89). Their results are experiments like all others."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE operation (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, aim TEXT NOT NULL DEFAULT '',
  draft TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','archived')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE INDEX operation_project ON operation(project_id)")
    op.execute("CREATE TRIGGER operation_no_delete BEFORE DELETE ON operation BEGIN SELECT RAISE(ABORT, 'operation history cannot be deleted'); END")
    op.execute("CREATE TRIGGER operation_identity BEFORE UPDATE OF id, project_id, created_at ON operation BEGIN SELECT RAISE(ABORT, 'an operation keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
