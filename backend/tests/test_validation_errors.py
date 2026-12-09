"""Tests for Step 3: Hardened validation and consistent error handling.

Verifies:
- Standard error envelope: {"error": {"code": "...", "message": "...", "details": [...]}, "request_id": "..."}
- X-Request-ID middleware and header propagation
- Out-of-range values return 422 with allowed manifest bounds
- Unknown input field names return 422
- Missing required fields return 422
- Invalid data types return 422
- Disallowed categorical values return 422
- 404, 422, 503, and 500 status codes conform to the error structure
- Responses never leak stack traces, file paths, or credentials
"""

import logging
import uuid

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.predictor import model_registry
from backend.app.schemas import ModelManifestSchema


def test_request_id_middleware_and_header(client: TestClient):
    """Every response receives a generated UUID request ID."""
    res_gen = client.get("/")
    assert res_gen.status_code == 200
    assert "x-request-id" in res_gen.headers
    generated_id = res_gen.headers["x-request-id"]
    assert uuid.UUID(generated_id).version == 4

    supplied_id = "client-controlled-request-id"
    res_custom = client.get("/", headers={"X-Request-ID": supplied_id})
    assert res_custom.status_code == 200
    assert res_custom.headers.get("x-request-id") != supplied_id
    assert uuid.UUID(res_custom.headers["x-request-id"]).version == 4


def test_request_id_is_added_to_request_logs(client: TestClient, caplog):
    with caplog.at_level(logging.INFO):
        response = client.get("/")
    request_id = response.headers["x-request-id"]
    assert any(getattr(record, "request_id", None) == request_id for record in caplog.records)


def test_consistent_error_body_structure_404(client: TestClient):
    """404 error strictly returns the required Step 3 envelope with code and request_id."""
    response = client.get("/api/v1/models/non-existent-model-xyz")
    assert response.status_code == 404

    body = response.json()
    assert set(body) == {"error", "request_id"}
    assert "error" in body
    assert body["error"]["code"] == "NOT_FOUND"
    assert "message" in body["error"]
    assert isinstance(body["error"]["details"], list)
    assert uuid.UUID(body["request_id"]).version == 4
    assert response.headers.get("x-request-id") == body["request_id"]


def test_out_of_range_values_return_422_with_manifest_range(client: TestClient):
    """Out-of-range numeric values return 422 with field and allowed range from manifest."""
    # temperature_C in krr-li-v1 has range [20.0, 100.0]
    payload = {
        "metal": "Li",
        "model_version": "krr-li-v1",
        "inputs": {
            "temperature_C": 150.0,  # exceeds max 100.0
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422
    body = response.json()

    assert "error" in body
    assert body["error"]["code"] == "VALUE_OUT_OF_RANGE"
    assert "temperature_C" in body["error"]["message"]
    assert len(body["error"]["details"]) > 0
    assert body["error"]["details"][0]["field"] == "temperature_C"
    assert "100.0" in body["error"]["details"][0]["issue"]  # references manifest max_value
    assert "150" not in response.text


def test_unknown_field_names_return_422(client: TestClient):
    """Unknown field names return 422 identifying the unsupported field."""
    payload = {
        "metal": "Li",
        "model_version": "krr-li-v1",
        "inputs": {
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
            "unsupported_field_xyz": 42.0,
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422
    body = response.json()

    assert "error" in body
    assert body["error"]["code"] == "UNKNOWN_FIELD"
    assert "unsupported_field_xyz" in str(body["error"])


def test_invalid_categorical_value_returns_422(client: TestClient):
    """Categorical values outside allowed list return 422 with allowed choices."""
    payload = {
        "metal": "Li",
        "model_version": "krr-li-v1",
        "inputs": {
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "UnregisteredAcid123",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422
    body = response.json()

    assert "error" in body
    assert body["error"]["code"] == "INVALID_CATEGORICAL_VALUE"
    assert body["error"]["details"][0]["field"] == "acid_name"
    assert "HCl" in body["error"]["details"][0]["issue"]
    assert "UnregisteredAcid123" not in response.text


def test_invalid_type_returns_422(client: TestClient):
    """Non-numeric string in numeric field returns 422 with INVALID_TYPE."""
    payload = {
        "metal": "Li",
        "model_version": "krr-li-v1",
        "inputs": {
            "temperature_C": "extremely_hot",
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422
    body = response.json()

    assert "error" in body
    assert body["error"]["code"] == "INVALID_TYPE"
    assert body["error"]["details"][0]["field"] == "temperature_C"


def test_missing_required_field_returns_422():
    """A manifest-required field without a default is rejected."""
    manifest = ModelManifestSchema(
        model_version="test-required-v1",
        metal="Li",
        algorithm="Test",
        artifact_filename="artifacts/test.joblib",
        checksum_sha256="a" * 64,
        features=[
            {
                "name": "temperature_C",
                "type": "numeric",
                "unit": "°C",
                "required": True,
                "min_value": 20,
                "max_value": 100,
            }
        ],
        release_date="2026-11-23",
        status="active",
        training_dataset_id="test-dataset",
        library_versions={"python": "3.14"},
        validation_summary={"mae": 1.0},
        limitations="Test only.",
    )
    with pytest.raises(HTTPException) as exc_info:
        model_registry.validate_and_prepare_inputs(manifest, {})
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "MISSING_REQUIRED_FIELD"


def test_no_stack_trace_or_paths_leaked_on_500(monkeypatch, caplog):
    """Unexpected errors are generic in responses and logs."""
    from backend.app.main import app

    # Monkeypatch predict to raise an unexpected internal exception
    def broken_predict(*args, **kwargs):
        raise RuntimeError("Internal database connection failed at /var/secret/credentials.key: line 42")

    monkeypatch.setattr(model_registry, "predict", broken_predict)

    payload = {
        "metal": "Li",
        "model_version": "krr-li-v1",
        "inputs": {
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
        },
    }
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post("/api/v1/predictions", json=payload)
        assert response.status_code == 500
        body = response.json()

        assert set(body) == {"error", "request_id"}
        assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "request_id" in body

        raw_text = response.text
        assert "Traceback" not in raw_text
        assert "credentials.key" not in raw_text
        assert "/var/secret" not in raw_text
        assert ".py" not in raw_text
        assert "credentials.key" not in caplog.text
        assert "/var/secret" not in caplog.text


def test_unavailable_model_error_does_not_expose_load_details(client: TestClient, monkeypatch):
    """Model load diagnostics remain internal when the endpoint returns 503."""
    monkeypatch.delitem(model_registry.pipelines, "krr-li-v1")
    monkeypatch.setitem(model_registry.load_errors, "krr-li-v1", r"failed at C:\private\model.joblib")
    response = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "inputs": {"temperature_C": 80},
        },
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "private" not in response.text
    assert ".joblib" not in response.text


def test_persistence_failure_returns_generic_500(client: TestClient, monkeypatch):
    """A prediction is not reported as successful when its database write fails."""
    from backend.app import main

    def broken_save(*args, **kwargs):
        raise RuntimeError(r"database failed at C:\private\database.db")

    monkeypatch.setattr(main, "save_prediction", broken_save)
    response = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "inputs": {
                "temperature_C": 80,
                "reaction_time_min": 60,
                "acid_concentration_mol_L": 2,
                "acid_name": "HCl",
            },
        },
    )
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "private" not in response.text
    assert ".db" not in response.text
