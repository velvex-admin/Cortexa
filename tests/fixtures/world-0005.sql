BEGIN TRANSACTION;
CREATE TABLE alembic_version (
	version_num VARCHAR(32) NOT NULL, 
	CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);
INSERT INTO "alembic_version" VALUES('0005');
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
CREATE TABLE completion (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), entry TEXT NOT NULL, draft TEXT NOT NULL,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE (project_id, entry)) STRICT;
CREATE TABLE completion_version (
  id TEXT PRIMARY KEY, completion_id TEXT NOT NULL REFERENCES completion(id), number INTEGER NOT NULL, message TEXT NOT NULL DEFAULT '',
  choices TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE (completion_id, number)) STRICT;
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
INSERT INTO "event_log" VALUES(1,'01a2ab3f-d9c7-7d98-b0d4-b8629e3ed8a7','2026-12-25T03:30:18.183889Z','project.created','01a2ab3f-d9c6-7358-8dd4-d95315974e65','project','01a2ab3f-d9c6-7358-8dd4-d95315974e65','{"name": "Old world", "seeded": false}','0000000000000000000000000000000000000000000000000000000000000000','6bb02cec430e8628cac109157ad9b72c0e1a96fb3e790cdc4edf0e4f31364329');
INSERT INTO "event_log" VALUES(2,'01a2ab3f-d9cb-7838-9157-0d0be524885d','2026-12-25T03:30:18.187540Z','site.claimed','01a2ab3f-d9c6-7358-8dd4-d95315974e65','site','01a2ab3f-d9ca-724c-b792-b02fc1c42eaa','{"name": "Harbour", "body": "moon", "body_name": "Moon", "latitude": 12.5, "longitude": -40.25, "seeded": false}','6bb02cec430e8628cac109157ad9b72c0e1a96fb3e790cdc4edf0e4f31364329','0389cd5ef1cc6ed0a8bb6f525f90652691fc5d42c5d6f3c97d47f965a032d831');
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
CREATE TABLE invention (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), kind TEXT NOT NULL, name TEXT NOT NULL,
  purpose TEXT NOT NULL DEFAULT '', draft TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','archived')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
CREATE TABLE invention_version (
  id TEXT PRIMARY KEY, invention_id TEXT NOT NULL REFERENCES invention(id), number INTEGER NOT NULL,
  parent_id TEXT REFERENCES invention_version(id), message TEXT NOT NULL DEFAULT '', name TEXT NOT NULL, purpose TEXT NOT NULL,
  choices TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE (invention_id, number)) STRICT;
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
CREATE TABLE operation (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, aim TEXT NOT NULL DEFAULT '',
  draft TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','archived')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
CREATE TABLE programme (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL, aim TEXT NOT NULL DEFAULT '',
  choices TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active','archived')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
CREATE TABLE programme_step (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), step TEXT NOT NULL,
  how TEXT NOT NULL CHECK (how IN ('flown','taken','reviewed')), flights TEXT NOT NULL, result TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, withdrawn_at TEXT, withdrawn_note TEXT NOT NULL DEFAULT '') STRICT;
CREATE TABLE project (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','paused','archived')),
  seeded INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL) STRICT;
INSERT INTO "project" VALUES('01a2ab3f-d9c6-7358-8dd4-d95315974e65','Old world','Kept so that later versions can prove they still open it','active',0,'2026-12-25T03:30:18.182165Z','2026-12-25T03:30:18.182165Z');
CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
CREATE TABLE site (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), name TEXT NOT NULL,
  body TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL, elevation REAL,
  frame TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'held' CHECK (state IN ('held','released')),
  claimed_at TEXT NOT NULL, released_at TEXT) STRICT;
INSERT INTO "site" VALUES('01a2ab3f-d9ca-724c-b792-b02fc1c42eaa','01a2ab3f-d9c6-7358-8dd4-d95315974e65','Harbour','moon',12.5,-40.25,-1200.0,'MOON_ME','held','2026-12-25T03:30:18.186161Z',NULL);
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
CREATE INDEX invention_project ON invention(project_id);
CREATE INDEX invention_version_of ON invention_version(invention_id);
CREATE TRIGGER invention_version_no_update BEFORE UPDATE ON invention_version BEGIN SELECT RAISE(ABORT, 'a version of an invention cannot be changed'); END;
CREATE TRIGGER invention_no_delete BEFORE DELETE ON invention BEGIN SELECT RAISE(ABORT, 'invention history cannot be deleted'); END;
CREATE TRIGGER invention_version_no_delete BEFORE DELETE ON invention_version BEGIN SELECT RAISE(ABORT, 'invention_version history cannot be deleted'); END;
CREATE TRIGGER invention_identity BEFORE UPDATE OF id, project_id, kind, created_at ON invention BEGIN SELECT RAISE(ABORT, 'an invention keeps its identity'); END;
CREATE INDEX programme_project ON programme(project_id);
CREATE UNIQUE INDEX programme_step_once ON programme_step(project_id, step) WHERE withdrawn_at IS NULL;
CREATE TRIGGER programme_no_delete BEFORE DELETE ON programme BEGIN SELECT RAISE(ABORT, 'programme history cannot be deleted'); END;
CREATE TRIGGER programme_step_no_delete BEFORE DELETE ON programme_step BEGIN SELECT RAISE(ABORT, 'programme_step history cannot be deleted'); END;
CREATE TRIGGER programme_step_fixed BEFORE UPDATE OF id, project_id, step, how, flights, result, note, created_at ON programme_step BEGIN SELECT RAISE(ABORT, 'a decision about a step cannot be rewritten'); END;
CREATE TRIGGER programme_step_withdrawn_once BEFORE UPDATE OF withdrawn_at, withdrawn_note ON programme_step WHEN OLD.withdrawn_at IS NOT NULL BEGIN SELECT RAISE(ABORT, 'this decision was withdrawn already'); END;
CREATE TRIGGER programme_identity BEFORE UPDATE OF id, project_id, created_at ON programme BEGIN SELECT RAISE(ABORT, 'a programme keeps its identity'); END;
CREATE INDEX operation_project ON operation(project_id);
CREATE TRIGGER operation_no_delete BEFORE DELETE ON operation BEGIN SELECT RAISE(ABORT, 'operation history cannot be deleted'); END;
CREATE TRIGGER operation_identity BEFORE UPDATE OF id, project_id, created_at ON operation BEGIN SELECT RAISE(ABORT, 'an operation keeps its identity'); END;
CREATE TRIGGER completion_version_no_update BEFORE UPDATE ON completion_version BEGIN SELECT RAISE(ABORT, 'a version of a completed rocket cannot be changed'); END;
CREATE TRIGGER completion_no_delete BEFORE DELETE ON completion BEGIN SELECT RAISE(ABORT, 'completion history cannot be deleted'); END;
CREATE TRIGGER completion_version_no_delete BEFORE DELETE ON completion_version BEGIN SELECT RAISE(ABORT, 'completion_version history cannot be deleted'); END;
CREATE TRIGGER completion_identity BEFORE UPDATE OF id, project_id, entry, created_at ON completion BEGIN SELECT RAISE(ABORT, 'a completed rocket keeps its identity'); END;
COMMIT;
