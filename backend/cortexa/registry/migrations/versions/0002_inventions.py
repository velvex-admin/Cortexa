"""Inventions of the owner and their versions (D-81). Evidence about them is kept as experiments."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABLES = """
CREATE TABLE invention (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), kind TEXT NOT NULL, name TEXT NOT NULL,
  purpose TEXT NOT NULL DEFAULT '', draft TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','archived')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;

CREATE TABLE invention_version (
  id TEXT PRIMARY KEY, invention_id TEXT NOT NULL REFERENCES invention(id), number INTEGER NOT NULL,
  parent_id TEXT REFERENCES invention_version(id), message TEXT NOT NULL DEFAULT '', name TEXT NOT NULL, purpose TEXT NOT NULL,
  choices TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE (invention_id, number)) STRICT;

CREATE INDEX invention_project ON invention(project_id);
CREATE INDEX invention_version_of ON invention_version(invention_id);
"""


def upgrade() -> None:
    for statement in TABLES.split(";"):
        if statement.strip():
            op.execute(statement)
    op.execute("CREATE TRIGGER invention_version_no_update BEFORE UPDATE ON invention_version "
               "BEGIN SELECT RAISE(ABORT, 'a version of an invention cannot be changed'); END")
    for t in ("invention", "invention_version"):
        op.execute(f"CREATE TRIGGER {t}_no_delete BEFORE DELETE ON {t} BEGIN SELECT RAISE(ABORT, '{t} history cannot be deleted'); END")
    op.execute("CREATE TRIGGER invention_identity BEFORE UPDATE OF id, project_id, kind, created_at ON invention "
               "BEGIN SELECT RAISE(ABORT, 'an invention keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
