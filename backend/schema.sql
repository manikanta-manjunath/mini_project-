-- Reference PostgreSQL DDL for Battery Recovery Lab Backend
-- Authoritative schema migrations are managed by Alembic:
--   python -m alembic upgrade head
-- See backend/alembic/versions/001_initial_schema.py and backend/DATABASE_OPERATIONS.md.

CREATE TABLE IF NOT EXISTS predictions (
    id VARCHAR(36) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    metal VARCHAR(10) NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    inputs_json TEXT NOT NULL,
    predicted_recovery_pct DOUBLE PRECISION NOT NULL,
    status VARCHAR(20) NOT NULL,
    warnings_json TEXT NOT NULL,
    PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_predictions_id ON predictions (id);
CREATE INDEX IF NOT EXISTS ix_predictions_created_at ON predictions (created_at);
CREATE INDEX IF NOT EXISTS ix_predictions_metal ON predictions (metal);
CREATE INDEX IF NOT EXISTS ix_predictions_model_version ON predictions (model_version);

CREATE TABLE IF NOT EXISTS model_versions (
    version_id VARCHAR(50) NOT NULL,
    metal VARCHAR(10) NOT NULL,
    algorithm VARCHAR(100) NOT NULL,
    artifact_path VARCHAR(255) NOT NULL,
    checksum_sha256 VARCHAR(64) NOT NULL,
    manifest_json TEXT NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (version_id)
);

CREATE INDEX IF NOT EXISTS ix_model_versions_version_id ON model_versions (version_id);
CREATE INDEX IF NOT EXISTS ix_model_versions_metal ON model_versions (metal);
