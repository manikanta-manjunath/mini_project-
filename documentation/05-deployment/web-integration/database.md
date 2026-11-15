---
title: Web Integration Database Guide
created: 2026-11-15
updated: 2026-11-15
tags: [database, postgresql, cloud]
sources: ["../../../src/artifacts.py", "../../../README.md", "../../00-project/Development and Deployment Roadmap.md"]
status: draft
---

# Database and Cloud Storage Guide

## Recommendation

Use managed PostgreSQL for prediction records in a cloud deployment. SQLite works for a local prototype. Store fitted `.joblib` model files in private object storage or with the backend release. The project currently writes model artifacts as files (`src/artifacts.py`, `src/models/krr.py`).

The browser must never connect directly to PostgreSQL. The browser calls the backend; only the backend holds database credentials and connects to the database.

## Minimal tables

### `predictions`

| Column | Type idea | Purpose |
|---|---|---|
| `id` | UUID primary key | Server-generated record ID |
| `created_at` | timestamp with time zone | Creation time in UTC |
| `metal` | text or checked enum | Target metal supported by the chosen artifact |
| `model_version` | text / foreign key | Immutable model release identifier |
| `inputs_json` | JSONB | Validated values; units specified by model manifest |
| `predicted_recovery_pct` | numeric | Estimate on the documented 0–100 scale |
| `status` | text | Success or controlled failure state, if failures are retained |

### `model_versions`

Store the immutable model version, target metal, artifact URI/checksum, feature names and units, training dataset identifier/hash, code/dependency versions, and validation summary. The model manifest should define the API's accepted inputs.

Keep prediction requests separate from measured experimental data. Do not treat predictions as measured labels or send them into model training automatically. Add user ownership/authentication fields before exposing saved history to users. Decide retention and deletion behavior before collecting personal or identifiable information.

## Backend connection

1. Create a managed PostgreSQL instance with a private network path from the backend service.
2. Create an application database and a least-privilege service account; do not use an administrator account in the app.
3. Store the connection string in the cloud secret manager and inject it into the backend as `DATABASE_URL`.
4. Use a migration tool to create/update tables; do not rely on manually editing production tables.
5. Configure encrypted connections/TLS and automated backups. Do not expose the database port publicly.
6. Persist only validated successful predictions unless there is a reviewed reason to retain failures.

Example placeholder:

```text
DATABASE_URL=postgresql+psycopg://app_user:REDACTED@private-host:5432/battery_app
```

Never commit a real connection string. Keep only a credential-free `.env.example` in the repository.

## Model artifact storage

Use a private cloud object-storage bucket with versioning and restricted service access, or bundle a reviewed artifact with the backend container. Record the artifact checksum and immutable version in the model manifest. The backend must select artifacts from its own configuration/registry, never from a user-supplied path or URL. See [the backend guide](backend.md) for loading and verification details.

## Cloud components at a glance

| Component | Stores/does | Access |
|---|---|---|
| Static frontend | HTML, CSS, JavaScript | Public over HTTPS, if app is public |
| FastAPI service | Validation and model inference | Public API or authenticated/private access |
| Managed PostgreSQL | Prediction metadata and results | Private backend connection only |
| Private object storage | Versioned model artifacts | Backend service identity only |
| Secret manager | Database and storage credentials | Backend runtime only |

Provider choice remains open. Use the cloud platform already available to the project and select its managed PostgreSQL, container/web service, object storage, and secret manager equivalents.
