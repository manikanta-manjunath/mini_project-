# Database Operations, Migrations, Backup/Restore, Retention & Ownership Runbook

This document completes Steps 8 and 9 of the [Database and Cloud Storage Work Brief](../documentation/05-deployment/web-integration/database-work-brief.md) and supplements [backend/README.md](README.md).

---

## 1. Environment & Connection Configuration

### Supported Engines
- **Local Development (single-user prototype):** SQLite (`sqlite:///./battery_recovery.db`)
- **Shared / Cloud Deployment:** Managed PostgreSQL 16+ (`postgresql+psycopg://<user>:<password>@<private-host>:5432/<db_name>?sslmode=require`)

### Driver & `.env` Hygiene
- `backend/requirements.txt` installs `psycopg[binary]>=3.1.18`. Use the `postgresql+psycopg://` SQLAlchemy URL scheme unless `psycopg2-binary` is explicitly installed in the target runtime.
- Store credentials only in untracked local `.env` files or the cloud secret manager. Commit only placeholder templates in [`.env.example`](.env.example).
- Never use a PostgreSQL superuser (`postgres`) for the application runtime. Provision a least-privilege application role:

```sql
-- Run once as a PostgreSQL administrator on the target database
CREATE ROLE app_user WITH LOGIN PASSWORD '<STRONG_RANDOM_PASSWORD>';
CREATE DATABASE battery_recovery OWNER app_user;
-- Or, if schema is owned by a separate migration role:
GRANT CONNECT ON DATABASE battery_recovery TO app_user;
GRANT USAGE ON SCHEMA public TO app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE predictions, model_versions TO app_user;
GRANT SELECT ON TABLE alembic_version TO app_user;
```

- In managed cloud PostgreSQL deployments:
  - Disable public database network access (private VPC/subnet path from backend only).
  - Enforce TLS (`sslmode=require` or `sslmode=verify-full` with CA cert).
  - Enable automated daily backups and point-in-time recovery (PITR).

---

## 2. Schema & Migration Workflow

The authoritative schema is managed by Alembic (`backend/alembic/`). Reference PostgreSQL DDL is also provided in [`schema.sql`](schema.sql).

### Tables
- **`predictions`**: Stores validated, successful model inference records (`id`, `created_at`, `metal`, `model_version`, `inputs_json`, `predicted_recovery_pct`, `status`, `warnings_json`).
- **`model_versions`**: Stores synced model registry metadata (`version_id`, `metal`, `algorithm`, `artifact_path`, `checksum_sha256`, `manifest_json`, `is_active`, `created_at`).
- **`alembic_version`**: Tracks applied migration revision (`001_initial_schema`).

### Failure Persistence Policy (Step 7)
- Only validated `SUCCESS` predictions are inserted into `predictions`.
- Rejected requests (`422` validation errors, `404` unknown model, `503` unavailable model) are **not** stored in the database; request telemetry is written as structured JSON logs without input values or secrets.
- `predictions` records are kept strictly separate from measured laboratory/literature datasets (`data/`) and must never be fed into model training automatically.

### Running Migrations
Always run migrations with `DATABASE_URL` pointing to the target database from `backend/`:

```bash
# Check current revision
python -m alembic current

# Preview SQL without applying (offline mode)
python -m alembic upgrade head --sql

# Apply all pending migrations
python -m alembic upgrade head
```

- **Local dev:** `AUTO_MIGRATE=true` runs `alembic upgrade head` automatically at API startup.
- **Production / Staging:** Set `AUTO_MIGRATE=false` and run `python -m alembic upgrade head` as an explicit pre-start deployment step (see [`docker-compose.yml`](docker-compose.yml) and [`README.md`](README.md)).
- **Migration Rollback:** Prefer forward-fix migrations in production. If a pre-release rollback is required, snapshot the database first and run `python -m alembic downgrade -1` (note that `001_initial_schema` downgrade drops `model_versions` and `predictions`).

---

## 3. Connection & CRUD Verification (Step 8)

Run the automated test suite and the standalone DB CRUD verification script before deployment or after credential/environment changes.

### Automated Unit & CRUD Test Suite
```bash
# From mini_proj/ (or with PYTHONPATH=.. from backend/)
python -m pytest backend/tests -v
```

To run the live PostgreSQL CRUD integration test inside `pytest`:
```bash
# Pass credentials only via ephemeral environment variables; never commit them
$env:TEST_POSTGRES_URL="postgresql+psycopg://app_user:<PASSWORD>@localhost:5432/battery_recovery"
python -m pytest backend/tests/test_database_crud.py -v
```

### Standalone Database & CRUD Verification Script
Verify raw connectivity (`SELECT 1`), Alembic migration state, health/readiness endpoints, single & batch prediction creation, read-by-ID, filtered list, CSV/JSON export, non-persistence of `422` invalid requests, and cleanup of synthetic verification rows:

```bash
# Against configured .env / DATABASE_URL
python -m backend.scripts.verify_db_crud

# Against an explicit temporary SQLite database
python -m backend.scripts.verify_db_crud --database-url sqlite:///./verify_crud.db
```

---

## 4. Backup & Restore Procedure (Step 9)

### PostgreSQL Backup
For cloud deployments, enable the provider's automated daily snapshots + WAL/PITR archiving. For manual pre-migration or on-demand logical backups:

```bash
# Custom compressed archive format (recommended for pg_restore)
pg_dump --format=custom --no-owner --no-privileges \
  --file="battery_recovery_$(date -u +%Y%m%dT%H%M%SZ).dump" \
  "postgresql://app_user:<PASSWORD>@<HOST>:5432/battery_recovery?sslmode=require"
```

### PostgreSQL Restore Procedure
1. **Halt API writes:** Scale the backend service down to 0 replicas (or put it in maintenance mode) so no new predictions write during restore.
2. **Verify backup artifact:** Confirm backup file integrity/checksum (`pg_restore --list <backup>.dump`).
3. **Restore to a clean or staging database first:**
   ```bash
   createdb -h <HOST> -U <ADMIN_USER> battery_recovery_restore
   pg_restore --no-owner --no-privileges --clean --if-exists \
     -h <HOST> -U <ADMIN_USER> -d battery_recovery_restore <backup>.dump
   ```
   *(For managed cloud PITR, trigger a point-in-time restore to a new instance and swap `DATABASE_URL` via secret manager.)*
4. **Verify schema & row counts:**
   ```bash
   DATABASE_URL="postgresql+psycopg://app_user:<PASSWORD>@<HOST>:5432/battery_recovery_restore" \
     python -m alembic current
   DATABASE_URL="postgresql+psycopg://app_user:<PASSWORD>@<HOST>:5432/battery_recovery_restore" \
     python -m backend.scripts.verify_db_crud --skip-migrate
   ```
5. **Cut over & verify readiness:** Update the backend `DATABASE_URL` secret if restoring to a new instance, start the API, and confirm `GET /ready` returns `200` (`"database_connected": true, "models_loaded": true`).

### SQLite Local Backup & Restore
```bash
# Safe online backup
sqlite3 battery_recovery.db ".backup 'battery_recovery_backup.db'"

# Restore (stop uvicorn first)
cp battery_recovery_backup.db battery_recovery.db
```

---

## 5. Retention & Deletion Policy (Step 9)

| Table | Retention Period | Deletion / Lifecycle Policy |
|---|---|---|
| `predictions` | **365 days** | Prediction records older than 365 days are purged via scheduled maintenance or manual cleanup below. |
| `model_versions` | **Permanent** | Rows are **never deleted** (`sync_model_versions` sets `is_active = false` when retired/unverified) so historical predictions retain model provenance. |

### Manual Purge Procedure (`predictions` > 365 days)
Run during low-traffic windows after verifying a recent backup exists:

```sql
-- 1. Preview count of records eligible for deletion
SELECT COUNT(*) AS expired_predictions
FROM predictions
WHERE created_at < NOW() - INTERVAL '365 days';

-- 2. Delete expired records in a transaction
BEGIN;
DELETE FROM predictions
WHERE created_at < NOW() - INTERVAL '365 days';
COMMIT;

-- 3. Reclaim space and update planner statistics
VACUUM (ANALYZE) predictions;
```

> **Privacy Note:** `predictions` currently stores only leaching operating parameters and model outputs (no user PII). Before adding user accounts or identifiable metadata, update this policy to define per-user ownership and user-requested deletion workflows.

---

## 6. Responsible Owners & Handoff Matrix (Step 9)

| Role | Primary Responsibilities | Assigned Owner |
|---|---|---|
| **Database Owner / Backend Maintainer** | Schema & Alembic migrations, least-privilege DB roles, `DATABASE_URL` secret management, backup/restore drills, 365-day retention purge, `/ready` monitoring | *Team Database Owner / Backend Maintainer (fill in named contact)* |
| **Model Owner** | Reviewed model manifests, `.joblib` SHA-256 checksums, feature ranges/units, validation evidence, and model retirement (`status: inactive`) | *Team Model Owner (fill in named contact)* |
| **Frontend Owner** | UI form alignment with `GET /api/v1/models`, error display, no direct DB or storage credentials in browser code | *Team Frontend Owner (fill in named contact)* |
