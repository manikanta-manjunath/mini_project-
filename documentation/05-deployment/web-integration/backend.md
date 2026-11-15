---
title: Web Integration Backend Guide
created: 2026-11-15
updated: 2026-11-15
tags: [backend, fastapi, api, model-serving]
sources: ["../../../src/predict.py", "../../../src/models/krr.py", "../../../src/artifacts.py", "../../00-project/Development and Deployment Roadmap.md"]
status: draft
---

# Backend Guide

## Recommended stack

Use Python with FastAPI. The model pipelines and preprocessing use Python and scikit-learn, and the project saves them as `.joblib` files (`src/predict.py`, `src/models/krr.py`, `src/artifacts.py`). The API can load the fitted preprocessing and estimator together in the same runtime.

Suggested files:

```text
web/app/
  main.py       # FastAPI app and routes
  schemas.py    # request and response validation
  predictor.py  # artifact loading and inference adapter
  database.py   # database session setup
  settings.py   # environment-based configuration
web/Dockerfile
web/.env.example
```

## Endpoint contract

Implement `POST /api/v1/predictions`. Example request:

```json
{
  "metal": "Li",
  "model_version": "rf-li-2026-11-15",
  "inputs": {
    "temperature_C": 80,
    "reaction_time_min": 60,
    "acid_concentration_mol_L": 2.0,
    "acid_name": "HCl"
  }
}
```

Example response:

```json
{
  "prediction_id": "server-generated-id",
  "metal": "Li",
  "predicted_recovery_pct": 82.4,
  "model_version": "rf-li-2026-11-15",
  "warnings": []
}
```

Examples are illustrative; the estimate is not a project result. Return `422` for invalid or missing inputs and `404` for an unavailable model version. Return a generic error for unexpected failures; do not expose stack traces, paths, credentials, or database errors.

## Validation and prediction flow

1. Resolve model version from a server-side registry or fixed configuration. Never accept a filesystem path or artifact URL from the request.
2. Validate metal, required field names, data types, units, and approved ranges against a reviewed model manifest.
3. Build a one-row pandas DataFrame with exactly the artifact's expected feature columns.
4. Call the trusted fitted pipeline. Use the project's prediction helper where it applies; `predict_krr` clips output to 0–100 (`src/models/krr.py`).
5. Persist successful inputs, output, timestamp, and model version using the database layer described in [the database guide](database.md).
6. Return a JSON response with the prediction ID, estimate, model version, and any meaningful warning.

The model feature allowlist includes numeric inputs like `temperature_C`, `reaction_time_min`, and `acid_concentration_mol_L`, and categorical inputs such as `battery_chemistry`, `leachant_category`, and `acid_name` (`src/models/krr.py`). The exact required fields depend on the specific artifact. Numeric range rules must come from documented training coverage and domain review.

Load artifacts once during service startup where practical. Verify a checksum and manifest before serving. Only load trusted artifacts: Python object deserialization via `joblib` can execute code when loading an untrusted file. Pin the Python and library versions used to produce the artifact and keep released artifacts immutable.

## Artifact manifest

Keep a versioned manifest alongside each artifact with at least:

- immutable model version and target metal;
- artifact URI and SHA-256 checksum;
- exact feature names, types, units, and reviewed input ranges;
- training dataset identifier/hash and source family;
- Python and dependency versions;
- validation summary, limitations, and release date.

Do not imply that one artifact serves every metal or data source. Current project documentation describes candidates and exploratory evaluation, not approval of a production artifact (`../../../README.md`, `../../00-project/Development and Deployment Roadmap.md`).

## Cloud configuration and deployment

Deploy FastAPI as a container or managed Python web service. Attach a managed PostgreSQL database and grant the service private access to the model artifact bucket or mount. Use TLS/HTTPS and a secret manager for credentials. Keep the database private and use a least-privilege database account.

Example environment variable names (placeholders only):

```text
DATABASE_URL=postgresql+psycopg://...
MODEL_VERSION=rf-li-2026-11-15
MODEL_ARTIFACT_URI=s3://private-bucket/path/model.joblib
MODEL_SHA256=...
```

Never commit `.env` or secrets; commit only a placeholder `.env.example`. Do not expose storage or database credentials to the frontend.

## Release and operations

Before release, compare API predictions with `python -m src.predict` for the same artifact and input rows, as specified by the deployment roadmap. Document health checks, logs that avoid leaking sensitive input, database backups, model update/rollback steps, and artifact access. Select a model with reviewed validation evidence before making it available to users.
