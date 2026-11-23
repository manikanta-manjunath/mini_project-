"""Comprehensive test suite for Battery Recovery Lab API endpoints."""

import pytest
from fastapi.testclient import TestClient


def test_root_endpoint(client: TestClient):
    """Test root endpoint returns service info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data
    assert "docs_url" in data
    assert data["docs_url"] == "/docs"


def test_health_endpoints(client: TestClient):
    """Health endpoints provide liveness without dependency details."""
    for path in ["/health", "/api/v1/health"]:
        response = client.get(path)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"]
        assert "database_connected" not in data


def test_list_models(client: TestClient):
    """Test retrieving list of registered models."""
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    models = response.json()
    assert isinstance(models, list)
    assert len(models) >= 4

    version_ids = [m["model_version"] for m in models]
    assert "krr-li-v1" in version_ids
    assert "rf-li-2026-11-15" in version_ids


def test_get_model_details(client: TestClient):
    """Test retrieving a single model manifest."""
    response = client.get("/api/v1/models/krr-li-v1")
    assert response.status_code == 200
    data = response.json()
    assert data["model_version"] == "krr-li-v1"
    assert data["metal"] == "Li"
    assert len(data["features"]) > 0


def test_get_nonexistent_model(client: TestClient):
    """Test 404 for unknown model version."""
    response = client.get("/api/v1/models/unknown-version-999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert "not found" in response.json()["error"]["message"].lower()


def test_predict_li_success(client: TestClient):
    """Test successful prediction for Lithium matching the backend.md example."""
    payload = {
        "metal": "Li",
        "model_version": "rf-li-2026-11-15",
        "inputs": {
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
            "h2o2_concentration_vol_pct": 0.0,
            "solid_to_liquid_ratio_g_L": 50.0,
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert "prediction_id" in data
    assert data["metal"] == "Li"
    assert data["model_version"] == "rf-li-2026-11-15"
    assert 0.0 <= data["predicted_recovery_pct"] <= 100.0
    assert isinstance(data["warnings"], list)


def test_predict_co_with_reductant(client: TestClient):
    """Test Cobalt prediction with hydrogen peroxide reductant."""
    payload = {
        "metal": "Co",
        "model_version": "krr-co-v1",
        "inputs": {
            "temperature_C": 75.0,
            "reaction_time_min": 90.0,
            "acid_concentration_mol_L": 2.5,
            "acid_name": "H2SO4",
            "h2o2_concentration_vol_pct": 3.0,
            "solid_to_liquid_ratio_g_L": 30.0,
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["metal"] == "Co"
    assert 0.0 <= data["predicted_recovery_pct"] <= 100.0


def test_predict_without_model_version(client: TestClient):
    """Test omitting model_version resolves the default model for that metal."""
    payload = {
        "metal": "Ni",
        "inputs": {
            "temperature_C": 60.0,
            "reaction_time_min": 45.0,
            "acid_concentration_mol_L": 1.5,
            "acid_name": "HCl",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["metal"] == "Ni"
    assert data["model_version"] == "krr-ni-v1"


def test_omitted_features_use_manifest_defaults(client: TestClient):
    """Omitted features with manifest defaults are filled by the shared validation path."""
    response = client.post("/api/v1/predictions", json={"metal": "Li", "inputs": {}})
    assert response.status_code == 201
    assert response.json()["warnings"]


def test_predict_invalid_numeric_type(client: TestClient):
    """Test 422 error when non-numeric value is passed to numeric field."""
    payload = {
        "metal": "Li",
        "inputs": {
            "temperature_C": "hot",
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422


def test_predict_negative_reaction_time(client: TestClient):
    """Test 422 error for negative reaction time."""
    payload = {
        "metal": "Li",
        "inputs": {
            "temperature_C": 80.0,
            "reaction_time_min": -30.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422


def test_predict_unsupported_feature_names(client: TestClient):
    """Test rejection of input fields not present in the selected model manifest."""
    payload = {
        "metal": "Li",
        "inputs": {
            "temperature_C": 80.0,
            "arbitrary_unallowed_field": 123.45,
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNKNOWN_FIELD"


def test_predict_wrong_metal_for_model(client: TestClient):
    """Test 422 error when model metal does not match requested metal."""
    payload = {
        "metal": "Co",  # requested Co
        "model_version": "rf-li-2026-11-15",  # model is for Li
        "inputs": {
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
        },
    }
    response = client.post("/api/v1/predictions", json=payload)
    assert response.status_code == 422


def test_prediction_history_and_retrieval(client: TestClient):
    """Test persistence into database and retrieval by ID and query list."""
    payload = {
        "metal": "Mn",
        "model_version": "krr-mn-v1",
        "inputs": {
            "temperature_C": 50.0,
            "reaction_time_min": 120.0,
            "acid_concentration_mol_L": 1.0,
            "acid_name": "HCl",
            "h2o2_concentration_vol_pct": 1.5,
            "solid_to_liquid_ratio_g_L": 40.0,
        },
    }
    post_res = client.post("/api/v1/predictions", json=payload)
    assert post_res.status_code == 201
    pred_id = post_res.json()["prediction_id"]

    # Fetch by ID
    get_res = client.get(f"/api/v1/predictions/{pred_id}")
    assert get_res.status_code == 200
    rec = get_res.json()
    assert rec["prediction_id"] == pred_id
    assert rec["metal"] == "Mn"
    assert rec["inputs"]["temperature_C"] == 50.0

    # Fetch in list
    list_res = client.get("/api/v1/predictions?metal=Mn")
    assert list_res.status_code == 200
    history = list_res.json()
    assert any(item["prediction_id"] == pred_id for item in history)


def test_static_site_mounted(client: TestClient):
    """Test that the frontend static site with the Prediction Lab is mounted and served at /site."""
    response = client.get("/site/")
    assert response.status_code == 200
    assert "Prediction Lab" in response.text
    assert "prediction-form" in response.text
    assert "result-meter-fill" in response.text

