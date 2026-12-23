BEGIN TRANSACTION;
CREATE TABLE alembic_version (
	version_num VARCHAR(32) NOT NULL, 
	CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);
INSERT INTO "alembic_version" VALUES('0001');
CREATE TABLE asset (
  id TEXT PRIMARY KEY, project_id TEXT REFERENCES project(id), name TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('structure','vehicle','part','mesh')),
  origin TEXT NOT NULL CHECK (origin IN ('hangar','owner','import')),
  hangar_key TEXT, source TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL) STRICT;
CREATE TABLE asset_draft (
  asset_id TEXT PRIMARY KEY REFERENCES asset(id), base_version_id TEXT REFERENCES asset_version(id),
  recipe TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
CREATE TABLE asset_version (
  id TEXT PRIMARY KEY, asset_id TEXT NOT NULL REFERENCES asset(id), number INTEGER NOT NULL,
  parent_id TEXT REFERENCES asset_version(id), derived_from_id TEXT REFERENCES asset_version(id),
  message TEXT NOT NULL DEFAULT '',
  asset_class TEXT NOT NULL CHECK (asset_class IN ('parametric','exact','mesh')),
  recipe TEXT, properties TEXT NOT NULL, stamp TEXT NOT NULL, manifest_hash TEXT NOT NULL,
  created_at TEXT NOT NULL, UNIQUE (asset_id, number)) STRICT;
CREATE TABLE blob (
  hash TEXT PRIMARY KEY, size INTEGER NOT NULL, media_type TEXT NOT NULL, created_at TEXT NOT NULL) STRICT;
CREATE TABLE dependency (
  id TEXT PRIMARY KEY, mission_id TEXT NOT NULL REFERENCES mission(id) ON DELETE CASCADE,
  source_id TEXT NOT NULL REFERENCES mission_node(id) ON DELETE CASCADE,
  target_id TEXT NOT NULL REFERENCES mission_node(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('launches_from','transports','delivers_to','requires','supplies')),
  requirement TEXT, assumed INTEGER NOT NULL DEFAULT 1, evidence_id TEXT REFERENCES experiment(id)) STRICT;
CREATE TABLE event_log (
  seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, at TEXT NOT NULL, kind TEXT NOT NULL,
  project_id TEXT, subject_type TEXT, subject_id TEXT, payload TEXT NOT NULL,
  prev_hash TEXT NOT NULL, hash TEXT NOT NULL) STRICT;
INSERT INTO "event_log" VALUES(1,'01a2a089-4763-79b0-adfc-f6fa160e6fc9','2026-12-23T01:34:40.995636Z','project.created','01a2a089-4762-777c-950f-2294ad81640e','project','01a2a089-4762-777c-950f-2294ad81640e','{"name": "Old world", "seeded": false}','0000000000000000000000000000000000000000000000000000000000000000','8126b1b4af90401d5b80ec7af9eda3a116e5571133e4d1c45ce69f6b4e7b2cc8');
INSERT INTO "event_log" VALUES(2,'01a2a089-4766-79b8-b6f8-bb921355f43c','2026-12-23T01:34:40.998634Z','site.claimed','01a2a089-4762-777c-950f-2294ad81640e','site','01a2a089-4765-78d8-a435-3ab62ac04635','{"name": "Harbour", "body": "moon", "body_name": "Moon", "latitude": 12.5, "longitude": -40.25, "seeded": false}','8126b1b4af90401d5b80ec7af9eda3a116e5571133e4d1c45ce69f6b4e7b2cc8','c0344e6ef1c8d369cf9ef34bf3ad42cd157e6e3ca262a507f4a2a01f8e1997e3');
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
CREATE TABLE installation (
  id TEXT PRIMARY KEY, site_id TEXT NOT NULL REFERENCES site(id),
  version_id TEXT NOT NULL REFERENCES asset_version(id), name TEXT NOT NULL,
  east REAL NOT NULL, north REAL NOT NULL, heading REAL NOT NULL DEFAULT 0,
  lift REAL NOT NULL DEFAULT 0,
  slope REAL, state TEXT NOT NULL DEFAULT 'standing' CHECK (state IN ('standing','removed')),
  replaces_id TEXT REFERENCES installation(id),
  installed_at TEXT NOT NULL, removed_at TEXT) STRICT;
CREATE TABLE issue (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), title TEXT NOT NULL,
  subject TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
  created_at TEXT NOT NULL, resolved_at TEXT) STRICT;
CREATE TABLE job (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, project_id TEXT REFERENCES project(id),
  state TEXT NOT NULL CHECK (state IN ('queued','starting','running','succeeded','failed','cancelled','timed_out','lost')),
  progress REAL NOT NULL DEFAULT 0, message TEXT NOT NULL DEFAULT '', pid INTEGER, exit_code INTEGER,
  experiment_id TEXT, created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT) STRICT;
CREATE TABLE mission (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL,
  goal TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
CREATE TABLE mission_evaluation (
  id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, lock TEXT NOT NULL, statuses TEXT NOT NULL,
  created_at TEXT NOT NULL) STRICT;
CREATE TABLE mission_node (
  id TEXT PRIMARY KEY, mission_id TEXT NOT NULL REFERENCES mission(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('site','vehicle','cargo','facility','goal')),
  name TEXT NOT NULL, site_id TEXT REFERENCES site(id), version_id TEXT REFERENCES asset_version(id),
  x REAL NOT NULL DEFAULT 0, y REAL NOT NULL DEFAULT 0) STRICT;
CREATE TABLE note (
  id TEXT PRIMARY KEY, project_id TEXT REFERENCES project(id), text TEXT NOT NULL,
  subject_type TEXT, subject_id TEXT, revises_id TEXT REFERENCES note(id), created_at TEXT NOT NULL) STRICT;
CREATE TABLE project (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','paused','archived')),
  seeded INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
INSERT INTO "project" VALUES('01a2a089-4762-777c-950f-2294ad81640e','Old world','Kept so that later versions can prove they still open it','active',0,'2026-12-23T01:34:40.994438Z','2026-12-23T01:34:40.994438Z');
CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
CREATE TABLE site (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL,
  body TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL, elevation REAL,
  frame TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'held' CHECK (state IN ('held','released')),
  claimed_at TEXT NOT NULL, released_at TEXT) STRICT;
INSERT INTO "site" VALUES('01a2a089-4765-78d8-a435-3ab62ac04635','01a2a089-4762-777c-950f-2294ad81640e','Harbour','moon',12.5,-40.25,-1200.0,'MOON_ME','held','2026-12-23T01:34:40.997585Z',NULL);
CREATE TABLE version_file (
  version_id TEXT NOT NULL REFERENCES asset_version(id), path TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('original','recipe','script','brep','display','properties')),
  blob_hash TEXT NOT NULL REFERENCES blob(hash), PRIMARY KEY (version_id, path)) STRICT;
CREATE TABLE version_label (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES asset_version(id),
  label TEXT NOT NULL, created_at TEXT NOT NULL) STRICT;
CREATE TABLE workspace_state (
  project_id TEXT PRIMARY KEY REFERENCES project(id), state TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
CREATE UNIQUE INDEX asset_hangar_key ON asset(hangar_key) WHERE hangar_key IS NOT NULL;
CREATE INDEX site_project ON site(project_id);
CREATE INDEX installation_site ON installation(site_id);
CREATE INDEX version_asset ON asset_version(asset_id);
CREATE INDEX experiment_project ON experiment(project_id);
CREATE INDEX event_subject ON event_log(subject_type, subject_id);
CREATE TRIGGER asset_version_no_update BEFORE UPDATE ON asset_version BEGIN SELECT RAISE(ABORT, 'asset_version records cannot be changed'); END;
CREATE TRIGGER asset_version_no_delete BEFORE DELETE ON asset_version BEGIN SELECT RAISE(ABORT, 'asset_version records cannot be deleted'); END;
CREATE TRIGGER version_file_no_update BEFORE UPDATE ON version_file BEGIN SELECT RAISE(ABORT, 'version_file records cannot be changed'); END;
CREATE TRIGGER version_file_no_delete BEFORE DELETE ON version_file BEGIN SELECT RAISE(ABORT, 'version_file records cannot be deleted'); END;
CREATE TRIGGER version_label_no_update BEFORE UPDATE ON version_label BEGIN SELECT RAISE(ABORT, 'version_label records cannot be changed'); END;
CREATE TRIGGER version_label_no_delete BEFORE DELETE ON version_label BEGIN SELECT RAISE(ABORT, 'version_label records cannot be deleted'); END;
CREATE TRIGGER blob_no_update BEFORE UPDATE ON blob BEGIN SELECT RAISE(ABORT, 'blob records cannot be changed'); END;
CREATE TRIGGER blob_no_delete BEFORE DELETE ON blob BEGIN SELECT RAISE(ABORT, 'blob records cannot be deleted'); END;
CREATE TRIGGER experiment_no_update BEFORE UPDATE ON experiment BEGIN SELECT RAISE(ABORT, 'experiment records cannot be changed'); END;
CREATE TRIGGER experiment_no_delete BEFORE DELETE ON experiment BEGIN SELECT RAISE(ABORT, 'experiment records cannot be deleted'); END;
CREATE TRIGGER experiment_file_no_update BEFORE UPDATE ON experiment_file BEGIN SELECT RAISE(ABORT, 'experiment_file records cannot be changed'); END;
CREATE TRIGGER experiment_file_no_delete BEFORE DELETE ON experiment_file BEGIN SELECT RAISE(ABORT, 'experiment_file records cannot be deleted'); END;
CREATE TRIGGER mission_evaluation_no_update BEFORE UPDATE ON mission_evaluation BEGIN SELECT RAISE(ABORT, 'mission_evaluation records cannot be changed'); END;
CREATE TRIGGER mission_evaluation_no_delete BEFORE DELETE ON mission_evaluation BEGIN SELECT RAISE(ABORT, 'mission_evaluation records cannot be deleted'); END;
CREATE TRIGGER event_log_no_update BEFORE UPDATE ON event_log BEGIN SELECT RAISE(ABORT, 'event_log records cannot be changed'); END;
CREATE TRIGGER event_log_no_delete BEFORE DELETE ON event_log BEGIN SELECT RAISE(ABORT, 'event_log records cannot be deleted'); END;
CREATE TRIGGER note_no_update BEFORE UPDATE ON note BEGIN SELECT RAISE(ABORT, 'note records cannot be changed'); END;
CREATE TRIGGER note_no_delete BEFORE DELETE ON note BEGIN SELECT RAISE(ABORT, 'note records cannot be deleted'); END;
CREATE TRIGGER installation_pinned BEFORE UPDATE OF version_id, site_id, installed_at ON installation BEGIN SELECT RAISE(ABORT, 'an installed structure keeps its version'); END;
CREATE TRIGGER installation_no_delete BEFORE DELETE ON installation BEGIN SELECT RAISE(ABORT, 'installation history cannot be deleted'); END;
CREATE TRIGGER site_no_delete BEFORE DELETE ON site BEGIN SELECT RAISE(ABORT, 'site history cannot be deleted'); END;
CREATE TRIGGER asset_no_delete BEFORE DELETE ON asset BEGIN SELECT RAISE(ABORT, 'asset history cannot be deleted'); END;
CREATE TRIGGER project_no_delete BEFORE DELETE ON project BEGIN SELECT RAISE(ABORT, 'project history cannot be deleted'); END;
CREATE TRIGGER asset_identity BEFORE UPDATE OF id, kind, origin, created_at ON asset BEGIN SELECT RAISE(ABORT, 'an asset keeps its identity'); END;
COMMIT;
