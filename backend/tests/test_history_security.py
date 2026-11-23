import csv
import io
import json
import logging
import uuid

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import main
from backend.app.database import Prediction, get_db
from backend.app.predictor import model_registry
from backend.app.settings import Settings, settings


def insert_export_record(test_db, prediction_id="export-test-record"):
    db = test_db()
    try:
        db.add(
            Prediction(
                id=prediction_id,
                metal="Li",
                model_version="export-test",
                inputs_json=json.dumps({"=SUM(1,1)": "=1+1", "temperature_C": 80}),
                predicted_recovery_pct=80.0,
                warnings_json="[]",
            )
        )
        db.commit()
    finally:
        db.close()
    return prediction_id


def test_history_filters_and_pagination(client: TestClient, test_db):
    prediction_id = insert_export_record(test_db)
    response = client.get(
        "/api/v1/predictions",
        params={
            "metal": "Li",
            "model_version": "export-test",
            "date_from": "2000-01-01T00:00:00Z",
            "date_to": "2100-01-01T00:00:00Z",
            "limit": 1,
        },
    )
    assert response.status_code == 200
    records = response.json()
    assert len(records) == 1
    assert records[0]["prediction_id"] == prediction_id

    assert client.get("/api/v1/predictions?limit=501").status_code == 422
    assert client.get(
        "/api/v1/predictions?date_from=2025-01-02T00:00:00Z&date_to=2025-01-01T00:00:00Z"
    ).status_code == 422
    assert client.get("/api/v1/predictions?date_from=not-a-date").status_code == 422


def test_export_json_csv_and_formula_injection(client: TestClient, test_db):
    insert_export_record(test_db, "export-injection-record")

    csv_response = client.get(
        "/api/v1/predictions/export",
        params={"model_version": "export-test"},
    )
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]
    assert "predictions-" in csv_response.headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(csv_response.text)))
    assert rows[0][5] == "'=SUM(1,1)"
    assert rows[1][5] == "'=1+1"

    json_response = client.get(
        "/api/v1/predictions/export",
        params={"model_version": "export-test", "format": "json"},
    )
    assert json_response.status_code == 200
    assert json_response.headers["content-disposition"].endswith('.json"')
    assert json_response.json()[0]["prediction_id"] == "export-injection-record"


def test_export_validation_and_route_order(client: TestClient):
    assert client.get("/api/v1/predictions/export?format=xml").status_code == 422
    assert client.get("/api/v1/predictions/export?limit=10001").status_code == 422
    paths = [getattr(route, "path", "") for route in main.app.routes]
    assert paths.index("/api/v1/predictions/export") < paths.index(
        "/api/v1/predictions/{prediction_id}"
    )


def test_api_key_is_optional_and_bypassed_for_health(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "api_key", "test-secret")
    main.rate_limit_buckets.clear()
    payload = {
        "metal": "Li",
        "inputs": {
            "temperature_C": 80,
            "reaction_time_min": 60,
            "acid_concentration_mol_L": 2,
            "acid_name": "HCl",
        },
    }

    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/predictions").status_code == 401
    assert client.get("/api/v1/predictions/export").status_code == 401
    assert client.post("/api/v1/predictions", json=payload).status_code == 401
    assert client.get(
        "/api/v1/predictions",
        headers={"X-API-Key": "test-secret"},
    ).status_code == 200
    assert client.post(
        "/api/v1/predictions",
        json=payload,
        headers={"X-API-Key": "test-secret"},
    ).status_code == 201


def test_rate_limits_are_configurable_by_endpoint(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_requests", 1)
    monkeypatch.setattr(settings, "batch_rate_limit_requests", 1)
    monkeypatch.setattr(settings, "export_rate_limit_requests", 1)
    monkeypatch.setattr(settings, "api_key", None)
    main.rate_limit_buckets.clear()

    assert client.get("/api/v1/predictions").status_code == 200
    limited_history = client.get("/api/v1/predictions")
    assert limited_history.status_code == 429
    assert limited_history.json()["error"]["code"] == "RATE_LIMITED"

    main.rate_limit_buckets.clear()
    assert client.get("/api/v1/predictions/export").status_code == 200
    assert client.get("/api/v1/predictions/export").status_code == 429

    main.rate_limit_buckets.clear()
    item = {
        "temperature_C": 80,
        "reaction_time_min": 60,
        "acid_concentration_mol_L": 2,
        "acid_name": "HCl",
    }
    batch_payload = {"metal": "Li", "items": [{"inputs": item}]}
    assert client.post("/api/v1/predictions/batch", json=batch_payload).status_code == 201
    assert client.post("/api/v1/predictions/batch", json=batch_payload).status_code == 429


def test_request_body_limit_security_headers_and_json_log(client: TestClient, monkeypatch, caplog):
    monkeypatch.setattr(settings, "max_request_body_bytes", 32)
    oversized = client.post("/api/v1/predictions", json={"payload": "x" * 100})
    assert oversized.status_code == 413
    assert oversized.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    assert uuid.UUID(oversized.headers["x-request-id"]).version == 4
    assert oversized.headers["x-content-type-options"] == "nosniff"
    assert oversized.headers["x-frame-options"] == "DENY"

    monkeypatch.setattr(settings, "max_request_body_bytes", 1_048_576)
    with caplog.at_level(logging.INFO):
        response = client.get("/")
    request_id = response.headers["x-request-id"]
    log_entry = next(
        entry
        for record in caplog.records
        if record.getMessage().startswith('{"event": "request_completed"')
        for entry in [json.loads(record.getMessage())]
        if entry["request_id"] == request_id
    )
    assert {"route", "status", "latency_ms", "model_version"} <= set(log_entry)
    assert "inputs" not in log_entry


def test_cors_preflight_and_production_wildcard_rejection(client: TestClient):
    response = client.options(
        "/api/v1/predictions",
        headers={
            "Origin": "https://frontend.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://frontend.example"

    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="production", allowed_origins=["*"])


def test_readiness_checks_database_and_models(client: TestClient, monkeypatch):
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["database_connected"] is True
    assert ready.json()["models_loaded"] is True

    monkeypatch.setattr(model_registry, "pipelines", {})
    not_ready = client.get("/ready")
    assert not_ready.status_code == 503
    assert not_ready.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_readiness_fails_safely_when_database_is_unavailable(client: TestClient):
    class UnavailableDatabase:
        def execute(self, statement):
            raise RuntimeError("private database connection detail")

    def unavailable_db():
        yield UnavailableDatabase()

    previous_override = main.app.dependency_overrides[get_db]
    main.app.dependency_overrides[get_db] = unavailable_db
    try:
        response = client.get("/ready")
    finally:
        main.app.dependency_overrides[get_db] = previous_override

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "private" not in response.text
