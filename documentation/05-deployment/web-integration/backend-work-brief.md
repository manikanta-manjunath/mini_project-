---
title: Backend Work Brief
created: 2026-11-15
updated: 2026-11-15
tags: [backend, api, model-integration, implementation-brief]
sources: ["../../../README.md", "../../../src/predict.py", "../../../src/models/krr.py", "../../../src/artifacts.py"]
status: draft
---

# Backend Work Brief

## Purpose

Build the API that accepts frontend requests, runs the selected battery recovery model, and returns predictions. Coordinate the request and response format with the frontend and database owners.

## Scope and recommended stack

- Python with FastAPI for HTTP endpoints.
- Pydantic schemas for request and response validation.
- Existing Python/scikit-learn pipeline artifacts for inference.
- A database adapter supplied/configured with the database work (see [database work brief](database-work-brief.md)).
- Environment-based configuration for model location and database connection.

Do not put model inference or credentials in browser code. The current CLI inference loads a trusted `.joblib` pipeline, checks expected feature columns, predicts, and clips predictions to 0–100 (`src/predict.py`, `src/models/krr.py`).

## Proposed file layout

```text
web/backend/
  app/
    main.py          # FastAPI app and routes
    schemas.py       # Pydantic request/response schemas
    predictor.py    # trusted model registry and inference adapter
    settings.py     # environment configuration
    database.py     # database integration supplied with DB owner
  requirements.txt
  .env.example
```

Agree on a final shared repository layout with the group before implementation; this is a proposed structure.

## API contract to implement

Start with:

`POST /api/v1/predictions`

Example request:

```json
{
  "metal": "Li",
  "model_version": "selected-version",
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
  "model_version": "selected-version",
  "warnings": []
}
```

Examples are illustrative and are not observed model results. Coordinate final field names and error format with frontend and database owners before freezing the schema.

## Implementation steps

1. Agree on endpoint path, JSON schema, and error format with frontend and database owners.
2. Define a reviewed model manifest for each model version: target metal, exact input columns, types, units, artifact location/checksum, and release metadata.
3. Configure model versions server-side. Never accept an artifact path or URL from the request.
4. Load only trusted, immutable `.joblib` artifacts and verify their checksum at startup. Loading untrusted Python serialized artifacts can execute code.
5. Validate metal, model version, required fields, types, units, and reviewed ranges. Never invent numeric bounds; derive them from training coverage and domain review.
6. Build a one-row pandas DataFrame using the artifact's exact expected feature names, call the fitted pipeline, and return the prediction in the documented 0–100 percent scale.
7. Persist successful request/result metadata through the database interface after database owner agreement.
8. Return clear errors: `422` for invalid input, `404` for unknown model version, `503` if no model is configured/available, and a generic `500` for unexpected failures. Do not expose stack traces, secrets, paths, or raw database errors.
9. Add health/status endpoints that do not reveal secrets; report whether a model is configured without exposing its filesystem location.
10. Compare API outputs with the local `python -m src.predict` path using the same model and inputs before handoff.

## Model-specific cautions

The model feature allowlist includes numeric inputs such as `temperature_C`, `reaction_time_min`, `acid_concentration_mol_L`, `h2o2_concentration_vol_pct`, `solid_to_liquid_ratio_g_L`, and categorical inputs such as `battery_chemistry`, `leachant_category`, and `acid_name` (`src/models/krr.py`). A particular artifact may need only a subset and may have its own units. Follow its manifest, not a hardcoded universal form.

The README describes several artifacts as exploratory. The model owner must review an artifact and document its validation before anyone labels it production-ready (`README.md`). The current helper does not estimate uncertainty or detect extrapolation, so the API must not return confidence intervals or claim to detect out-of-domain inputs.

## Configuration and security

Read configuration from environment variables or the deployment platform's secret manager. Commit `.env.example` with placeholders. Keep `.env`, database passwords, storage keys, and private artifacts out of source control. Use HTTPS, restrict service permissions, keep the database and model storage private, and pin Python and library versions compatible with the artifact.

## Backend deliverables

- Runnable FastAPI application and dependency list.
- API request/response schema shared with the frontend owner.
- Model manifest format and documented configuration instructions.
- Database integration contract agreed with database owner.
- Example request and response with clearly illustrative values.
- Setup and run instructions, plus a record of unresolved integration assumptions.

## Backend owner handoff checklist

- Tell frontend owner the URL, endpoint, JSON schemas, status codes, and unavailable-model behavior.
- Tell database owner what fields are written and when, including model version and failure handling.
- Confirm the selected artifact path/version and required model dependencies with the model owner.
