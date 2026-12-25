"""Rockets of the register whose open parts the owner has filled (D-92). The register itself never changes."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE completion (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), entry TEXT NOT NULL, draft TEXT NOT NULL,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE (project_id, entry)) STRICT""")
    op.execute("""CREATE TABLE completion_version (
  id TEXT PRIMARY KEY, completion_id TEXT NOT NULL REFERENCES completion(id), number INTEGER NOT NULL, message TEXT NOT NULL DEFAULT '',
  choices TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE (completion_id, number)) STRICT""")
    op.execute("CREATE TRIGGER completion_version_no_update BEFORE UPDATE ON completion_version BEGIN SELECT RAISE(ABORT, 'a version of a completed rocket cannot be changed'); END")
    for t in ("completion", "completion_version"):
        op.execute(f"CREATE TRIGGER {t}_no_delete BEFORE DELETE ON {t} BEGIN SELECT RAISE(ABORT, '{t} history cannot be deleted'); END")
    op.execute("CREATE TRIGGER completion_identity BEFORE UPDATE OF id, project_id, entry, created_at ON completion BEGIN SELECT RAISE(ABORT, 'a completed rocket keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
