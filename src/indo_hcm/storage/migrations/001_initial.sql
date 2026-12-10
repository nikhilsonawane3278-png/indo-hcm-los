-- Indo-HCM LOS Calculator: initial schema (Architecture doc, Section 7).
-- The database stores user work only. The manual's values stay in refdata/ (version-controlled).

CREATE TABLE schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT NOT NULL
);

CREATE TABLE projects (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    location    TEXT NOT NULL DEFAULT '',
    client      TEXT NOT NULL DEFAULT '',
    notes       TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL
);

CREATE TABLE policies (
    id          INTEGER PRIMARY KEY,
    facility    TEXT NOT NULL,
    name        TEXT NOT NULL,
    policy_json TEXT NOT NULL,
    is_default  INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    created_at  TEXT NOT NULL,
    UNIQUE (facility, name)
);

CREATE TABLE analyses (
    id              INTEGER PRIMARY KEY,
    project_id      INTEGER REFERENCES projects(id) ON DELETE SET NULL,
    facility        TEXT NOT NULL,
    sub_type        TEXT NOT NULL DEFAULT '',
    title           TEXT NOT NULL,
    inputs_json     TEXT NOT NULL,
    outputs_json    TEXT NOT NULL,
    los             TEXT,
    primary_measure TEXT,
    primary_value   REAL,
    policy_id       INTEGER REFERENCES policies(id) ON DELETE SET NULL,
    policy_json     TEXT NOT NULL,
    engine_version  TEXT NOT NULL,
    data_version    TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('ok', 'warning', 'error')),
    created_at      TEXT NOT NULL,
    parent_id       INTEGER REFERENCES analyses(id) ON DELETE SET NULL
);

CREATE TABLE calculation_steps (
    id              INTEGER PRIMARY KEY,
    analysis_id     INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    seq             INTEGER NOT NULL,
    step_id         TEXT NOT NULL,
    title           TEXT NOT NULL,
    scope           TEXT NOT NULL,
    equation_id     TEXT NOT NULL,
    equation_latex  TEXT NOT NULL,
    inputs_json     TEXT NOT NULL,
    substituted     TEXT NOT NULL,
    result_json     TEXT NOT NULL,
    result_unit     TEXT NOT NULL,
    source_ref      TEXT NOT NULL,
    refdata_ids     TEXT NOT NULL,
    settings_json   TEXT NOT NULL,
    note            TEXT NOT NULL,
    erratum_ids     TEXT NOT NULL,
    is_final        INTEGER NOT NULL CHECK (is_final IN (0, 1)),
    UNIQUE (analysis_id, seq)
);

CREATE TABLE analysis_warnings (
    id          INTEGER PRIMARY KEY,
    analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    level       TEXT NOT NULL CHECK (level IN ('info', 'warning', 'error')),
    code        TEXT NOT NULL,
    message     TEXT NOT NULL,
    scope       TEXT NOT NULL DEFAULT '',
    field       TEXT NOT NULL DEFAULT '',
    source_ref  TEXT NOT NULL DEFAULT '',
    erratum_ids TEXT NOT NULL DEFAULT ''
);

CREATE TABLE field_datasets (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    kind        TEXT NOT NULL CHECK (kind IN ('crosswalk_delay', 'travel_time')),
    filename    TEXT NOT NULL,
    columns_json TEXT NOT NULL,
    rows_json   TEXT NOT NULL,
    row_count   INTEGER NOT NULL,
    uploaded_at TEXT NOT NULL
);

CREATE TABLE analysis_datasets (
    analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    dataset_id  INTEGER NOT NULL REFERENCES field_datasets(id) ON DELETE CASCADE,
    PRIMARY KEY (analysis_id, dataset_id)
);

CREATE TABLE report_exports (
    id          INTEGER PRIMARY KEY,
    analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    format      TEXT NOT NULL CHECK (format IN ('pdf', 'xlsx')),
    file_path   TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE INDEX ix_analyses_listing ON analyses(project_id, facility, created_at);
CREATE INDEX ix_steps_analysis ON calculation_steps(analysis_id, seq);
CREATE INDEX ix_warnings_analysis ON analysis_warnings(analysis_id);
