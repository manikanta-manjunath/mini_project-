# Backend Build Steps (Agent Instructions)

> **To the coding agent:** Read this entire file first. Then work through the steps **one at a time, in order**, starting with Step 1.
> After finishing each step you must:
> 1. Run `pytest backend/tests -q` and show the pass/fail summary.
> 2. List every file created or changed.
> 3. List any assumptions or unresolved questions.
> 4. **STOP and wait for me to say "proceed to Step N"** before starting the next step.
>
> Do not skip ahead, merge steps, or touch `src/` unless a step explicitly says so.

Project reference docs (follow them throughout):
- `documentation/05-deployment/web-integration/backend.md`
- `documentation/05-deployment/web-integration/backend-work-brief.md`
- `documentation/05-deployment/web-integration/database-work-brief.md`

---

## Standing Rules (apply to ALL steps)

- Never accept a filesystem path or artifact URL from a request.
- Never invent numeric input bounds; use only reviewed ranges from model manifests.
- No confidence intervals and no out-of-domain detection claims (the model code does not support them).
- Errors: `422` invalid input, `404` unknown model version, `503` no model available, generic `500` otherwise. Never expose stack traces, paths, credentials, or raw DB errors.
- Logs must never contain raw user input values.
- Keep existing endpoints backward compatible and existing tests passing.
- Reuse one validation/prediction code path everywhere; no duplicated logic.
- If a test fails, fix the code without weakening the test, then re-run.

---

## Step 1: Audit (no code changes)

```text
Audit backend/ without changing anything. Report: (1) every endpoint and its request/response schema, (2) how models are loaded and where ranges/validation come from, (3) DB tables and how sessions are managed, (4) settings and env vars, (5) test coverage gaps, (6) security gaps versus the standing rules (CORS, error leaks, logging, checksum verification). Give me a prioritized fix list. Do not modify files.
```

## Step 2: Model manifests and registry

```text
Implement a manifest-driven model registry.
- One manifest per model version (JSON/YAML in backend/models/manifests/): model_version, target metal, artifact filename (relative to the models dir only), SHA-256, exact feature names, types, units, reviewed input ranges, training dataset id, library versions, validation summary, limitations, release date, status (active/inactive).
- At startup: load manifests, verify each artifact's SHA-256, load only verified artifacts once, upsert into model_versions (idempotent, mark missing ones inactive, never delete rows).
- A mismatched or missing artifact is not served; log a generic error and continue with the others. If none load, return 503 from prediction routes.
- GET /api/v1/models returns version, metal, status, features, units, ranges, release date. Never return paths, URIs or checksums' file locations.
- Add tests for checksum mismatch, missing artifact, idempotent restart.
```

## Step 3: Validation and error handling

```text
Harden validation and errors.
- Build validation from the manifest (required fields, types, units, ranges, allowed categorical values). Unknown field names return 422.
- Use one consistent error body for all errors: {"error": {"code": "...", "message": "...", "details": [{"field": "...", "issue": "..."}]}, "request_id": "..."}.
- Add a request-ID middleware (generate a UUID, return it in an X-Request-ID header, include it in logs).
- Add global exception handlers so unexpected errors return the generic 500 body only.
- Out-of-range values: 422 with the field and the allowed range from the manifest.
- Add tests for each error code and confirm no response contains stack traces or paths.
```

## Step 4: Single and batch prediction

```text
Finalize prediction endpoints on the shared validation/prediction path.
- POST /api/v1/predictions: keep the current response shape.
- POST /api/v1/predictions/batch: body {metal, model_version, items:[{inputs:{...}}]}, 1-100 items, else 422. Validate ALL items first; any failure returns 422 with item index + field and saves nothing. Predict all, then save all rows in ONE transaction. Response lists {prediction_id, predicted_recovery_pct, warnings} in input order, with metal and model_version once at top level.
- Clip outputs to 0-100 using the project's own helper.
- Tests: batch equals single for identical inputs, all-or-nothing rollback, 100/101 item limits.
```

## Step 5: Migrations (Alembic)

```text
Add Alembic (backend/alembic/, alembic.ini) driven by the same DATABASE_URL setting.
- Initial migration matching the current schema, working on SQLite and PostgreSQL.
- Add useful indexes (predictions by created_at, metal, model_version).
- AUTO_MIGRATE env flag: run "upgrade head" on startup when true (default true locally, documented false in production). Document the manual command: alembic upgrade head.
- Test: run migrations on a fresh temp SQLite DB and assert tables and indexes exist. Remove any hand-rolled migration code.
```

## Step 6: History and export

```text
Add prediction history endpoints.
- GET /api/v1/predictions: filters (metal, model_version, date_from, date_to), pagination (limit default 50, max 500, offset or cursor), newest first.
- GET /api/v1/predictions/{prediction_id}: 404 if not found.
- GET /api/v1/predictions/export: format=csv|json (default csv), same filters, limit default 1000, max 10000, streamed or bounded query. Content-Disposition filename includes the date. CSV columns: prediction_id, timestamp, metal, model_version, predicted_recovery_pct, then input fields. Protect against CSV formula injection (prefix cells starting with = + - @ with a single quote).
- Declare /export BEFORE /{prediction_id} so it is not shadowed.
- Invalid format or date returns 422. Add tests, including the injection case and route order.
```

## Step 7: Security and operations

```text
Add production hardening.
- CORS: only origins from settings (ALLOWED_ORIGINS), no wildcard in production.
- Optional API key via header X-API-Key (env API_KEY; if unset, auth is disabled for local dev). Apply to prediction, history and export routes, not /health.
- Rate limiting (e.g. slowapi) with configurable limits; stricter on batch and export.
- Request body size limit and security headers.
- Structured JSON logging with request_id, route, status, latency, model_version, but never input values.
- GET /health (liveness) and GET /ready (DB reachable and at least one model loaded) without revealing secrets or paths.
- Tests for CORS, auth on/off, rate-limit response (429), and the health/readiness checks.
```

> Note: if this is only a college demo, the API key and rate limiting parts are optional. Everything else is worth keeping.

## Step 8: Parity and test suite

```text
Create backend/tests/test_parity.py and fill test gaps.
- For Li, Co, Ni, Mn: compare API output with src.models.krr / src.predict using the same artifact and inputs, tolerance 0.01 percentage points, with no hardcoded expected values.
- Several rows per metal: typical (HCl, 80 C, 60 min, 2.0 mol/L) and edges of the manifest ranges.
- Edge cases: clipping to 0-100, missing field 422, unknown categorical 422 (not 500), unknown model_version 404, batch equals single.
- Skip a metal with a clear message if its artifact is absent.
- Add a coverage report (pytest-cov) and report the percentage per module. Aim for 85%+ on app/.
```

## Step 9: Docker, PostgreSQL and CI

```text
Make deployment reproducible.
- Dockerfile: slim Python base, pinned dependencies, non-root user, healthcheck on /health, no secrets baked in.
- docker-compose.yml: api + PostgreSQL with a named volume, DB not exposed publicly, env from .env.
- Verify migrations run cleanly on PostgreSQL, and re-run the test suite against PostgreSQL as well as SQLite.
- Add a GitHub Actions workflow: install, lint (ruff), type check if configured, pytest with coverage.
- Update .env.example (placeholders only) and README (run, migrate, test, docker, example curls labeled illustrative).
```

## Step 10: Frontend handoff

```text
Prepare the handoff. Improve OpenAPI descriptions and examples for every endpoint (illustrative values only) and export openapi.json to documentation/05-deployment/web-integration/. Write a short API-contract.md for the frontend owner listing URLs, request/response schemas, status codes, the error format, and unavailable-model behavior. List unresolved assumptions for the frontend and database owners.
```

---

## Final checklist (after Step 10)

- [ ] `pytest backend/tests -q` passes on SQLite and PostgreSQL
- [ ] No secrets committed; `.env.example` has placeholders only
- [ ] `src/` unchanged unless explicitly approved
- [ ] `openapi.json` and `API-contract.md` shared with the frontend owner
- [ ] Parity tests confirm API output matches `src/predict.py` for Li, Co, Ni, Mn
