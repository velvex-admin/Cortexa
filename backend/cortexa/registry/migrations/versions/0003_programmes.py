"""Steps of the real programmes that the owner has carried out, and the owner's own programmes (D-87)."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TABLES = """
CREATE TABLE programme (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, aim TEXT NOT NULL DEFAULT '',
  choices TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','archived')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;

CREATE TABLE programme_step (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), step TEXT NOT NULL,
  how TEXT NOT NULL CHECK (how IN ('flown','taken','reviewed')), flights TEXT NOT NULL, result TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, withdrawn_at TEXT, withdrawn_note TEXT NOT NULL DEFAULT '') STRICT;

CREATE INDEX programme_project ON programme(project_id);
CREATE UNIQUE INDEX programme_step_once ON programme_step(project_id, step) WHERE withdrawn_at IS NULL;
"""


def upgrade() -> None:
    for statement in TABLES.split(";"):
        if statement.strip():
            op.execute(statement)
    for t in ("programme", "programme_step"):
        op.execute(f"CREATE TRIGGER {t}_no_delete BEFORE DELETE ON {t} BEGIN SELECT RAISE(ABORT, '{t} history cannot be deleted'); END")
    op.execute("CREATE TRIGGER programme_step_fixed BEFORE UPDATE OF id, project_id, step, how, flights, result, note, created_at ON programme_step "
               "BEGIN SELECT RAISE(ABORT, 'a decision about a step cannot be rewritten'); END")
    op.execute("CREATE TRIGGER programme_step_withdrawn_once BEFORE UPDATE OF withdrawn_at, withdrawn_note ON programme_step WHEN OLD.withdrawn_at IS NOT NULL "
               "BEGIN SELECT RAISE(ABORT, 'this decision was withdrawn already'); END")
    op.execute("CREATE TRIGGER programme_identity BEFORE UPDATE OF id, project_id, created_at ON programme BEGIN SELECT RAISE(ABORT, 'a programme keeps its identity'); END")


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
