"""First schema. Append-only rules are enforced here, by the database itself (D-05, D-06)."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = """
CREATE TABLE project (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','paused','archived')),
  seeded INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;

CREATE TABLE blob (
  hash TEXT PRIMARY KEY, size INTEGER NOT NULL, media_type TEXT NOT NULL, created_at TEXT NOT NULL) STRICT;

CREATE TABLE asset (
  id TEXT PRIMARY KEY, project_id TEXT REFERENCES project(id), name TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('structure','vehicle','part','mesh')),
  origin TEXT NOT NULL CHECK (origin IN ('hangar','owner','import')),
  hangar_key TEXT, source TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL) STRICT;
CREATE UNIQUE INDEX asset_hangar_key ON asset(hangar_key) WHERE hangar_key IS NOT NULL;

CREATE TABLE asset_version (
  id TEXT PRIMARY KEY, asset_id TEXT NOT NULL REFERENCES asset(id), number INTEGER NOT NULL,
  parent_id TEXT REFERENCES asset_version(id), derived_from_id TEXT REFERENCES asset_version(id),
  message TEXT NOT NULL DEFAULT '',
  asset_class TEXT NOT NULL CHECK (asset_class IN ('parametric','exact','mesh')),
  recipe TEXT, properties TEXT NOT NULL, stamp TEXT NOT NULL, manifest_hash TEXT NOT NULL,
  created_at TEXT NOT NULL, UNIQUE (asset_id, number)) STRICT;

CREATE TABLE version_file (
  version_id TEXT NOT NULL REFERENCES asset_version(id), path TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('original','recipe','script','brep','display','properties')),
  blob_hash TEXT NOT NULL REFERENCES blob(hash), PRIMARY KEY (version_id, path)) STRICT;

CREATE TABLE version_label (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES asset_version(id),
  label TEXT NOT NULL, created_at TEXT NOT NULL) STRICT;

CREATE TABLE asset_draft (
  asset_id TEXT PRIMARY KEY REFERENCES asset(id), base_version_id TEXT REFERENCES asset_version(id),
  recipe TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;

CREATE TABLE site (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL,
  body TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL, elevation REAL,
  frame TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'held' CHECK (state IN ('held','released')),
  claimed_at TEXT NOT NULL, released_at TEXT) STRICT;

CREATE TABLE installation (
  id TEXT PRIMARY KEY, site_id TEXT NOT NULL REFERENCES site(id),
  version_id TEXT NOT NULL REFERENCES asset_version(id), name TEXT NOT NULL,
  east REAL NOT NULL, north REAL NOT NULL, heading REAL NOT NULL DEFAULT 0,
  lift REAL NOT NULL DEFAULT 0,
  slope REAL, state TEXT NOT NULL DEFAULT 'standing' CHECK (state IN ('standing','removed')),
  replaces_id TEXT REFERENCES installation(id),
  installed_at TEXT NOT NULL, removed_at TEXT) STRICT;

CREATE TABLE job (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, project_id TEXT REFERENCES project(id),
  state TEXT NOT NULL CHECK (state IN ('queued','starting','running','succeeded','failed','cancelled','timed_out','lost')),
  progress REAL NOT NULL DEFAULT 0, message TEXT NOT NULL DEFAULT '', pid INTEGER, exit_code INTEGER,
  experiment_id TEXT, created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT) STRICT;

CREATE TABLE experiment (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), kind TEXT NOT NULL,
  title TEXT NOT NULL, purpose TEXT NOT NULL DEFAULT '', site_id TEXT REFERENCES site(id),
  mission_id TEXT, lock TEXT NOT NULL, setup TEXT NOT NULL, execution TEXT NOT NULL,
  metrics TEXT NOT NULL, assessment TEXT NOT NULL,
  fidelity TEXT NOT NULL CHECK (fidelity IN ('L0','L1','L2')),
  evidence TEXT NOT NULL CHECK (evidence IN ('E0','E1','E2')),
  outcome TEXT NOT NULL, verdict TEXT NOT NULL CHECK (verdict IN ('holds','fails','no_answer')),
  parent_id TEXT REFERENCES experiment(id), created_at TEXT NOT NULL) STRICT;

CREATE TABLE experiment_file (
  experiment_id TEXT NOT NULL REFERENCES experiment(id), path TEXT NOT NULL,
  blob_hash TEXT NOT NULL REFERENCES blob(hash), PRIMARY KEY (experiment_id, path)) STRICT;

CREATE TABLE mission (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL,
  goal TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;

CREATE TABLE mission_node (
  id TEXT PRIMARY KEY, mission_id TEXT NOT NULL REFERENCES mission(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('site','vehicle','cargo','facility','goal')),
  name TEXT NOT NULL, site_id TEXT REFERENCES site(id), version_id TEXT REFERENCES asset_version(id),
  x REAL NOT NULL DEFAULT 0, y REAL NOT NULL DEFAULT 0) STRICT;

CREATE TABLE dependency (
  id TEXT PRIMARY KEY, mission_id TEXT NOT NULL REFERENCES mission(id) ON DELETE CASCADE,
  source_id TEXT NOT NULL REFERENCES mission_node(id) ON DELETE CASCADE,
  target_id TEXT NOT NULL REFERENCES mission_node(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('launches_from','transports','delivers_to','requires','supplies')),
  requirement TEXT, assumed INTEGER NOT NULL DEFAULT 1, evidence_id TEXT REFERENCES experiment(id)) STRICT;

CREATE TABLE mission_evaluation (
  id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, lock TEXT NOT NULL, statuses TEXT NOT NULL,
  created_at TEXT NOT NULL) STRICT;

CREATE TABLE workspace_state (
  project_id TEXT PRIMARY KEY REFERENCES project(id), state TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;

CREATE TABLE issue (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), title TEXT NOT NULL,
  subject TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
  created_at TEXT NOT NULL, resolved_at TEXT) STRICT;

CREATE TABLE note (
  id TEXT PRIMARY KEY, project_id TEXT REFERENCES project(id), text TEXT NOT NULL,
  subject_type TEXT, subject_id TEXT, revises_id TEXT REFERENCES note(id), created_at TEXT NOT NULL) STRICT;

CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;

CREATE TABLE event_log (
  seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, at TEXT NOT NULL, kind TEXT NOT NULL,
  project_id TEXT, subject_type TEXT, subject_id TEXT, payload TEXT NOT NULL,
  prev_hash TEXT NOT NULL, hash TEXT NOT NULL) STRICT;

CREATE INDEX site_project ON site(project_id);
CREATE INDEX installation_site ON installation(site_id);
CREATE INDEX version_asset ON asset_version(asset_id);
CREATE INDEX experiment_project ON experiment(project_id);
CREATE INDEX event_subject ON event_log(subject_type, subject_id);
"""

APPEND_ONLY = (
    "asset_version", "version_file", "version_label", "blob", "experiment", "experiment_file",
    "mission_evaluation", "event_log", "note",
)


def upgrade() -> None:
    for statement in TABLES.split(";"):
        if statement.strip():
            op.execute(statement)
    for t in APPEND_ONLY:
        op.execute(
            f"CREATE TRIGGER {t}_no_update BEFORE UPDATE ON {t} "
            f"BEGIN SELECT RAISE(ABORT, '{t} records cannot be changed'); END"
        )
        op.execute(
            f"CREATE TRIGGER {t}_no_delete BEFORE DELETE ON {t} "
            f"BEGIN SELECT RAISE(ABORT, '{t} records cannot be deleted'); END"
        )
    # an installed structure keeps the exact version it was installed with (A24)
    op.execute(
        "CREATE TRIGGER installation_pinned BEFORE UPDATE OF version_id, site_id, installed_at ON installation "
        "BEGIN SELECT RAISE(ABORT, 'an installed structure keeps its version'); END"
    )
    for t in ("installation", "site", "asset", "project"):
        op.execute(
            f"CREATE TRIGGER {t}_no_delete BEFORE DELETE ON {t} "
            f"BEGIN SELECT RAISE(ABORT, '{t} history cannot be deleted'); END"
        )
    op.execute(
        "CREATE TRIGGER asset_identity BEFORE UPDATE OF id, kind, origin, created_at ON asset "
        "BEGIN SELECT RAISE(ABORT, 'an asset keeps its identity'); END"
    )


def downgrade() -> None:
    raise RuntimeError("Cortexa never rewrites history; restore a backup instead")
