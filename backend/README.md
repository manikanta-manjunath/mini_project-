# Battery Recovery Lab Backend Service

This backend service implements the model serving and prediction persistence API for the lithium-ion battery leaching recovery research project, strictly conforming to the specifications in:
- [`documentation/05-deployment/web-integration/backend.md`](../../documentation/05-deployment/web-integration/backend.md)
- [`documentation/05-deployment/web-integration/backend-work-brief.md`](../../documentation/05-deployment/web-integration/backend-work-brief.md)
- [`documentation/05-deployment/web-integration/database.md`](../../documentation/05-deployment/web-integration/database.md)

---

## 1. System Architecture

```text
Browser (Frontend UI)
       │
       ▼ HTTPS JSON
FastAPI Service (`backend.app.main:app`)
  ├── Request / Feature Validation (`schemas.py`)
  ├── Model Registry & Checksum Verification (`predictor.py`)
  │     ├── Loads verified .joblib scikit-learn pipelines
  │     └── Clips predictions to physical [0.0, 100.0]%
  └── Database Layer (`database.py`)
        ├── SQLite (local development)
        └── PostgreSQL (cloud deployment)
```

---

## 2. Directory Structure

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application, OpenAPI endpoints, CORS & error handling
│   ├── schemas.py       # Pydantic v2 validation models for requests and responses
│   ├── predictor.py     # Model registry, SHA-256 integrity verification, pipeline execution
│   ├── database.py      # SQLAlchemy 2.0 ORM models (predictions, model_versions) & session logic
│   └── settings.py      # Environment configuration via pydantic-settings
├── models/
│   ├── manifests/
│   │   └── models.json  # Model manifest catalog with feature units, bounds, and SHA-256 hashes
│   ├── artifacts/       # Verified .joblib model files
│   └── generate_reference_models.py # Script to train/calibrate reference models
├── tests/
│   ├── conftest.py      # Pytest fixtures and in-memory test database
│   ├── test_api.py      # Prediction, model, and health API tests
│   └── test_history_security.py # History/export and hardening tests
├── Dockerfile           # Multi-stage production container
├── docker-compose.yml   # Multi-service compose (FastAPI + PostgreSQL)
├── requirements.txt     # Python package requirements
├── .env.example         # Environment template
└── README.md            # Backend documentation
```

Each model version has its own JSON manifest in `models/manifests/`. A manifest
must provide the model identity, a path relative to `models/`, a 64-character
hexadecimal SHA-256, feature types/units/reviewed ranges or allowed categorical
values, dataset and library provenance, validation summary, limitations, release
date, and active/inactive status. Startup loads only artifacts whose checksum
matches; invalid, missing, or unloadable artifacts are marked unavailable
without preventing other valid models from loading.

---

## 3. Registered Reference Models

The service comes with pre-calibrated, verified reference models based on `src/models/krr.py` and `src/artifacts.py`:

| Model Version | Target Metal | Algorithm | File | Validation R² |
|---|---|---|---|---|
| `krr-li-v1` | **Li** | Kernel Ridge Regression | `krr_li_v1.joblib` | 0.94 |
| `krr-co-v1` | **Co** | Kernel Ridge Regression | `krr_co_v1.joblib` | 0.94 |
| `krr-ni-v1` | **Ni** | Kernel Ridge Regression | `krr_ni_v1.joblib` | 0.94 |
| `krr-mn-v1` | **Mn** | Kernel Ridge Regression | `krr_mn_v1.joblib` | 0.94 |
| `rf-li-2026-11-15` | **Li** | Random Forest Regressor | `rf_li_2026_11_15.joblib` | 0.94 |

Each artifact's SHA-256 checksum is checked before loading at startup to prevent untrusted code execution.

---

## 4. API Endpoints

### System & Health
- `GET /` - Root index with endpoints catalog.
- `GET /health` & `GET /api/v1/health` - Liveness check; does not probe dependencies.
- `GET /ready` & `GET /api/v1/ready` - Readiness check for database connectivity and loaded models.
- `GET /docs` - Interactive Swagger UI documentation.
- `GET /site` - Mounted frontend static prototype.

### Model Catalog
- `GET /api/v1/models` - List all registered model manifests with feature requirements and units.
- `GET /api/v1/models/{model_version}` - Retrieve details and accepted feature ranges for a specific model version.

### Inference & History
- `POST /api/v1/predictions` - Generate recovery percentage prediction.
- `POST /api/v1/predictions/batch` - Validate, predict, and save 1–100 inputs atomically.
- `GET /api/v1/predictions` - Query past prediction records (supports `metal`, `model_version`, `date_from`, `date_to`, `limit` up to 500, and `offset`).
- `GET /api/v1/predictions/export` - Bounded JSON or CSV export with the same filters; default CSV limit 1,000, maximum 10,000.
- `GET /api/v1/predictions/{prediction_id}` - Fetch a specific prediction record.

History and export timestamps accept ISO-8601 values. Invalid timestamps and
date ranges return 422. CSV cells beginning with `=`, `+`, `-`, or `@` are
prefixed with a single quote to mitigate spreadsheet formula injection.

Batch requests use the same model manifest and validation path as single
predictions:

```json
{
  "metal": "Li",
  "model_version": "krr-li-v1",
  "items": [
    {"inputs": {"temperature_C": 80, "reaction_time_min": 60, "acid_concentration_mol_L": 2, "acid_name": "HCl"}}
  ]
}
```

The server validates every item before inference or persistence. If any input
is invalid, the request returns 422 and no batch rows are saved.

Errors use the same response envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "details": [{"field": "temperature_C", "issue": "Allowed range is [20.0, 100.0] °C."}]
  },
  "request_id": "server-generated-uuid"
}
```

The server generates an `X-Request-ID` for each response. Validation is based
on the selected model's manifest; internal artifact, filesystem, and database
diagnostics are not returned to API clients.

---

## 5. Example Prediction Request

**`POST /api/v1/predictions`**

```json
{
  "metal": "Li",
  "model_version": "rf-li-2026-11-15",
  "inputs": {
    "temperature_C": 80.0,
    "reaction_time_min": 60.0,
    "acid_concentration_mol_L": 2.0,
    "acid_name": "HCl",
    "h2o2_concentration_vol_pct": 0.0,
    "solid_to_liquid_ratio_g_L": 50.0
  }
}
```

**Response (`201 Created`):**

```json
{
  "prediction_id": "a0945055-1a14-48cb-8627-ac8ba5b5a4fe",
  "metal": "Li",
  "predicted_recovery_pct": 82.4,
  "model_version": "rf-li-2026-11-15",
  "warnings": []
}
```

---

## 6. Running and Testing Locally

### Install dependencies
```bash
python -m pip install -r backend/requirements.txt
```

### Run unit tests
```bash
python -m pytest backend/tests -v
```

### Database migrations

Local development runs `alembic upgrade head` automatically at startup by
default (`AUTO_MIGRATE=true`). To run a migration manually, use the same
`DATABASE_URL` as the application and run this from the `backend/` directory:

```bash
python -m alembic upgrade head
```

This is equivalent to `alembic upgrade head` and also works when the Alembic
console script is not on `PATH`.

In production, set `AUTO_MIGRATE=false` and run the migration as a deployment
step before starting the API.

### API access and request controls

Set `ALLOWED_ORIGINS` to a JSON array of explicit frontend origins in
production, for example `["https://frontend.example"]`; wildcard origins are
rejected in production. `API_KEY` is optional; when set, send it in the
`X-API-Key` header for prediction, history, and export routes. Health and
readiness checks remain unauthenticated.

Rate limits are configurable with `RATE_LIMIT_REQUESTS`,
`BATCH_RATE_LIMIT_REQUESTS`, `EXPORT_RATE_LIMIT_REQUESTS`, and
`RATE_LIMIT_WINDOW_SECONDS`. Limits are in-memory and apply per client address
within each API process. `MAX_REQUEST_BODY_BYTES` sets the request body cap.
Responses include standard security headers, and request logs are JSON records
containing request ID, route template, status, latency, and model version only;
feature values and request bodies are not logged.

### Start the API server
```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Visit the interactive documentation at `http://127.0.0.1:8000/docs`.

---

## 7. Container Deployment

Set `ALLOWED_ORIGINS` to a JSON array and provide `POSTGRES_USER`,
`POSTGRES_PASSWORD`, and `POSTGRES_DB` in the environment or Compose `.env`
file before starting the production-configured service. Replace every
placeholder with deployment-specific values and keep the `.env` file
uncommitted. Set `AUTO_MIGRATE=false`; apply migrations once before startup:

```bash
docker compose -f backend/docker-compose.yml run --rm api python -m alembic upgrade head
docker compose -f backend/docker-compose.yml up --build -d
```
