---
title: Database and Cloud Storage Work Brief
created: 2026-11-15
updated: 2026-11-15
tags: [database, cloud, implementation-brief]
sources: ["../../../README.md", "../../../src/artifacts.py", "../../../src/models/krr.py"]
status: draft
---

# Database and Cloud Storage Work Brief

## Purpose

Set up storage for prediction records and define how the backend accesses model artifacts. Agree on the schema and connection interface with the backend owner. Store prediction records and model release metadata in PostgreSQL. Keep fitted model binaries as files in private object storage or in a backend release. Current model export writes `.joblib` files (`src/artifacts.py`, `src/models/krr.py`).

## Scope and recommended choices

- Use PostgreSQL for a shared/cloud deployment.
- SQLite may be used for a local single-user prototype if the backend owner agrees.
- Use private object storage for versioned model artifacts when artifacts are not packaged with the backend.
- Backend-only connectivity: the browser must never connect directly to PostgreSQL or object storage.

Cloud provider choice is open. Select services available to the group: managed PostgreSQL, private object storage, and a secret manager.

## Proposed schema

### `predictions`

| Column | Suggested type | Meaning |
|---|---|---|
| `id` | UUID primary key | Server-generated prediction ID |
| `created_at` | timestamp with time zone | UTC creation time |
| `metal` | text or constrained enum | Target metal returned by selected artifact |
| `model_version` | text / foreign key | Immutable model release identifier |
| `inputs_json` | JSONB | Validated prediction inputs; feature units defined by manifest |
| `predicted_recovery_pct` | numeric | Prediction on the 0–100 percentage scale |
| `status` | constrained text | Success or controlled failure, if failures are retained |

### `model_versions`

| Column | Suggested type | Meaning |
|---|---|---|
| `model_version` | text primary key | Immutable release name |
| `metal` | text | Target metal |
| `artifact_uri` | text | Private object URI or release-relative path |
| `sha256` | text | Artifact integrity check |
| `feature_manifest` | JSONB | Feature names, data types, units, reviewed ranges |
| `training_data_id` | text | Dataset identifier/hash and source family |
| `runtime_versions` | JSONB | Python and dependency versions |
| `validation_summary` | JSONB/text | Reviewed performance, limits, and release evidence |
| `created_at` | timestamp with time zone | Release time |

Review these proposed fields with the backend owner and supervisor before creating migrations. Store prediction inputs separately from measured experimental data. Do not use user predictions as training labels.

## Implementation steps

1. Agree with backend owner whether local development uses SQLite or PostgreSQL and how the connection is configured.
2. Confirm schema fields and retention needs with the team before creating migrations.
3. Create tables with migrations; do not rely on manual production edits.
4. Create an application database identity with only required privileges. Avoid administrator credentials in the app.
5. Configure the backend to obtain its connection string from environment/secret manager (for example `DATABASE_URL`).
6. Set up managed database private networking, TLS connections, and automated backups for cloud use.
7. Decide whether failed requests should be stored. Default to storing only successful predictions unless the team documents a reason to retain failure details.
8. Test backend connection and CRUD flow in the team's chosen environment; never put production credentials in source control.
9. Document restore procedure, migrations, retention/deletion policy, and responsible owner.

## Model artifact storage

If you use object storage, create a private bucket or container with versioning. Let the backend service read artifacts and restrict writes to the model release process. Record each artifact's URI and checksum in its manifest or table. Configure the backend to load reviewed artifacts from fixed locations. Do not let the browser or API request choose a storage path.

If the selected artifact is packaged into the backend container for a small demo, document the immutable model version and checksum in the release manifest instead of setting up a bucket.

## Secrets and privacy

- Keep database and object-storage credentials in the cloud secret manager or local untracked `.env` file.
- Commit only `.env.example` with placeholders.
- Do not expose the database port publicly.
- Store only data required for prediction history and audit. Decide retention and deletion behavior before collecting user-identifiable data.
- If users can view saved history, coordinate authentication and per-user ownership with the backend owner before implementation.

## Database/cloud deliverables

- Selected local/cloud database plan and connection instructions.
- Version-controlled schema migrations.
- Table/field descriptions and retention/backup notes.
- Least-privilege service credentials configured outside source control.
- Private model artifact storage plan or documented bundled-artifact plan.
- Backend connection handoff: connection variable name, schema/table names, insert behavior, and migration command.

## Coordination points

- **Backend owner:** Agree on `DATABASE_URL`, ORM/driver, migrations, prediction fields, and transaction behavior.
- **Frontend owner:** No database integration is needed in the frontend; the browser calls the backend only.
- **Model owner:** Confirm artifact version, checksum, target metal, feature manifest, training dataset identity, and validation summary.
