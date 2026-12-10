---
title: "Frontend API Contract"
created: 2026-11-30
status: handoff
---

# Frontend API Contract

This is the backend contract for the battery recovery frontend. The machine-readable OpenAPI document is [`openapi.json`](./openapi.json).

## Base URLs

- API prefix: `/api/v1`
- Interactive documentation: `/docs`
- Local API: `http://127.0.0.1:8000`
- Static frontend prototype: `/site`

The API uses JSON for prediction responses. CSV uploads use multipart form data, and template downloads and history exports can return CSV. All timestamps are ISO-8601 strings.

## Authentication and controls

Prediction, history, and export routes accept `X-API-Key` when `API_KEY` is configured. Omit the header when API-key authentication is disabled in local development.

The middleware adds `X-Request-ID` to every response. Send `X-Request-ID` is optional; the server always replaces it with a generated UUID.

Rate limiting is configurable and per process:

- prediction: `RATE_LIMIT_REQUESTS`
- batch: `BATCH_RATE_LIMIT_REQUESTS`
- export: `EXPORT_RATE_LIMIT_REQUESTS`
- window: `RATE_LIMIT_WINDOW_SECONDS`

## Models

### `GET /api/v1/models`

Returns the public model catalog. Use a model's `metal`, `algorithm`, `features`, `limitations`, and `validation_summary` to build the form.

`features` contains:

- `name`
- `type`: `numeric` or `categorical`
- `unit`
- `required`
- `default`
- `min_value` / `max_value`
- `allowed_values`
- `description`

The response never exposes artifact paths or checksums.

### `GET /api/v1/models/{model_version}`

Returns one public model manifest. It returns `404 NOT_FOUND` for an unknown version.

## Predictions

### `POST /api/v1/predictions`

Illustrative request:

```json
{
  "metal": "Li",
  "model_version": "krr-li-v1",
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

Illustrative response:

```json
{
  "prediction_id": "server-generated-uuid",
  "metal": "Li",
  "predicted_recovery_pct": 82.4,
  "model_version": "krr-li-v1",
  "warnings": []
}
```

The prediction is an estimate clipped to `0.0-100.0`. It is not a laboratory result and has no confidence interval or extrapolation detection.

### `POST /api/v1/predictions/batch`

Illustrative request:

```json
{
  "metal": "Li",
  "model_version": "krr-li-v1",
  "items": [
    {
      "inputs": {
        "temperature_C": 80.0,
        "reaction_time_min": 60.0,
        "acid_concentration_mol_L": 2.0,
        "acid_name": "HCl"
      }
    }
  ]
}
```

The batch must contain 1-100 items. Every item is validated before inference or persistence. A validation failure saves no batch rows.

### `GET /api/v1/predictions/batch/csv-template`

Downloads `leaching-conditions-template.csv` with the column names required or accepted by the default Li, Co, Ni, and Mn models. Use [the column reference](../../../backend/README.md#predict-from-a-csv) for the bundled models' units and categories.

### `POST /api/v1/predictions/batch/csv`

Send a UTF-8 CSV as the `file` field of a `multipart/form-data` request. The first line is the header. Supply 1–100 leaching condition rows. Optional cells can be left blank to use model defaults.

```bash
curl -F 'file=@leaching-conditions.csv;type=text/csv' \
  http://127.0.0.1:8000/api/v1/predictions/batch/csv
```

A `201` response contains `model_versions` keyed by metal and `rows` in input order. Each row has its original `row_number` and a `predictions` map keyed by metal. Each prediction includes `predicted_recovery_pct`, `prediction_id`, and `warnings`. Row numbers count the header as line 1.

The upload shares the JSON batch rate limit. Validation failures save no records and include details such as `rows[3].temperature_C`. If a required model is unavailable, the request returns `503`.

## History

### `GET /api/v1/predictions`

Supported query parameters:

| Parameter | Type | Rule |
|---|---|---|
| `metal` | `Li`, `Co`, `Ni`, `Mn` | optional |
| `model_version` | string | optional |
| `date_from` | ISO-8601 datetime | inclusive |
| `date_to` | ISO-8601 datetime | inclusive |
| `limit` | integer | 1-500, default 50 |
| `offset` | integer | 0 or greater, default 0 |

The list is newest first.

### `GET /api/v1/predictions/{prediction_id}`

Returns one prediction record. Unknown UUIDs return `404 NOT_FOUND`.

### `GET /api/v1/predictions/export`

Supported query parameters are the same history filters plus:

| Parameter | Type | Rule |
|---|---|---|
| `format` | `csv` or `json` | default `csv` |
| `limit` | integer | 1-10,000, default 1,000 |

CSV responses include `Content-Disposition` and formula-injection protection. JSON export has the same prediction-record shape as history.

## System endpoints

- `GET /health` and `GET /api/v1/health`: liveness only; does not probe database or models.
- `GET /ready` and `GET /api/v1/ready`: `200` only when the database responds and at least one model pipeline is loaded.

## Status codes

| Status | Code | Meaning |
|---|---|---|
| `200` | success | Read/list operation succeeded |
| `201` | success | Prediction or batch created |
| `401` | `UNAUTHORIZED` | Required API key is missing or invalid |
| `404` | `NOT_FOUND` | Model or prediction record was not found |
| `413` | `REQUEST_TOO_LARGE` | The request exceeds the configured body size limit |
| `422` | `VALIDATION_ERROR` | Input, category, data type, batch size, or date range is invalid |
| `429` | `RATE_LIMITED` | The per-process request limit was reached |
| `500` | `INTERNAL_SERVER_ERROR` | Generic unexpected or persistence failure |
| `503` | `SERVICE_UNAVAILABLE` | No model is available or the service is not ready |

## Error envelope

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Validation failed: Temperature is outside the allowed range.",
    "details": [
      {
        "field": "temperature_C",
        "issue": "Allowed range is [20.0, 100.0] °C."
      }
    ]
  },
  "request_id": "server-generated-uuid"
}
```

For `404`, `503`, and unexpected `500` responses, use the same envelope and code but do not rely on internal diagnostic text.

## Unavailable-model behavior

- `GET /api/v1/models` may be empty or contain inactive entries.
- `POST /api/v1/predictions` and batch prediction return `503 SERVICE_UNAVAILABLE` when no pipeline is loaded.
- Unknown model versions return `404 NOT_FOUND`.
- Invalid model inputs return `422` and do not persist predictions.

The frontend should display a clear unavailable state, disable or hide submission when no suitable active model is known, and never expose the artifact path.

## Frontend assumptions

- The frontend fetches model requirements from the backend instead of hardcoding a universal feature list.
- Browser-side range checks improve usability but do not replace backend validation.
- API-key configuration, CORS origins, and deployment base URL remain deployment settings.
- Prediction history is a shared backend dataset; no user ownership/authentication model is implemented in this scope.
- The static prototype's default model list is a fallback only. The backend model catalog is authoritative at runtime.
- The frontend must escape all API/user-controlled values and must not render untrusted strings as HTML.

## Database handoff assumptions

- Successful predictions are persisted; rejected validation requests are not stored.
- `predictions` records contain the metal, model version, validated inputs, clipped estimate, warnings, status, and UTC creation time.
- Cloud deployment should use private PostgreSQL with TLS, least privilege, migrations, backups, and the documented 365-day retention purge.
- The frontend should not connect directly to PostgreSQL or receive database credentials.
