"""What the owner arranges for each satellite on the ground, and licences for whole systems (D-112)."""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE TABLE service (craft TEXT PRIMARY KEY, plan TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT")
    op.execute("""CREATE TABLE licence (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, purpose TEXT NOT NULL, satellites INTEGER NOT NULL CHECK (satellites > 0),
  day REAL NOT NULL, payload TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL) STRICT""")
    op.execute("CREATE TRIGGER licence_no_delete BEFORE DELETE ON licence BEGIN SELECT RAISE(ABORT, 'licence history cannot be deleted'); END")
    op.execute("CREATE TRIGGER licence_no_update BEFORE UPDATE ON licence BEGIN SELECT RAISE(ABORT, 'an application cannot be rewritten'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
