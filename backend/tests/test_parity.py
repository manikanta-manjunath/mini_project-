"""API parity checks against the project's saved-model prediction helper."""

import sys

import pytest
from fastapi.testclient import TestClient

from backend.app.predictor import model_registry


MODEL_VERSIONS = {
    "Li": "krr-li-v1",
    "Co": "krr-co-v1",
    "Ni": "krr-ni-v1",
    "Mn": "krr-mn-v1",
}


def _project_predictor():
    try:
        from src.models.krr import predict_krr
    except ImportError as exc:
        if sys.platform == "win32" and "Application Control policy has blocked" in str(exc):
            pytest.skip("Windows Application Control blocked a scikit-learn extension DLL.")
        raise
    return predict_krr


def _input_cases(manifest):
    features = manifest.features
    typical = {
        feature.name: feature.default
        if feature.default is not None
        else feature.allowed_values[0]
        for feature in features
    }
    typical.update({
        "temperature_C": 80.0,
        "reaction_time_min": 60.0,
        "acid_concentration_mol_L": 2.0,
        "h2o2_concentration_vol_pct": 0.0,
        "solid_to_liquid_ratio_g_L": 50.0,
        "acid_name": "HCl",
        "battery_chemistry": "NMC",
    })
    lower = {
        feature.name: feature.min_value
        if feature.type == "numeric"
        else feature.default or feature.allowed_values[0]
        for feature in features
    }
    upper = {
        feature.name: feature.max_value
        if feature.type == "numeric"
        else feature.default or feature.allowed_values[0]
        for feature in features
    }
    return [typical, lower, upper]


@pytest.mark.parametrize(("metal", "model_version"), MODEL_VERSIONS.items())
def test_api_and_batch_match_project_predictions(
    client: TestClient,
    metal: str,
    model_version: str,
):
    manifest = model_registry.manifests.get(model_version)
    if manifest is None or model_version not in model_registry.pipelines:
        pytest.skip(f"Reference artifact for {model_version} is unavailable.")

    predict_krr = _project_predictor()
    pipeline = model_registry.pipelines[model_version]
    cases = _input_cases(manifest)
    expected_values = []
    single_values = []

    for inputs in cases:
        frame, _ = model_registry.validate_and_prepare_inputs(manifest, inputs)
        expected = float(predict_krr(pipeline, frame)[0])
        expected_values.append(expected)

        response = client.post(
            "/api/v1/predictions",
            json={"metal": metal, "model_version": model_version, "inputs": inputs},
        )
        assert response.status_code == 201
        actual = response.json()["predicted_recovery_pct"]
        assert abs(actual - expected) <= 0.01
        single_values.append(actual)

    batch = client.post(
        "/api/v1/predictions/batch",
        json={
            "metal": metal,
            "model_version": model_version,
            "items": [{"inputs": inputs} for inputs in cases],
        },
    )
    assert batch.status_code == 201
    batch_values = [item["predicted_recovery_pct"] for item in batch.json()["predictions"]]
    assert batch_values == single_values
    assert all(abs(actual - expected) <= 0.01
               for actual, expected in zip(batch_values, expected_values))


def test_prediction_api_rejects_unknown_model_version(client: TestClient):
    response = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": "unknown-version",
            "inputs": {"temperature_C": 80.0},
        },
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_prediction_api_rejects_omitted_required_field(client: TestClient, monkeypatch):
    model_version = "krr-li-v1"
    manifest = model_registry.manifests[model_version]
    features = [
        feature.model_copy(update={"default": None})
        if feature.name == "temperature_C"
        else feature
        for feature in manifest.features
    ]
    monkeypatch.setitem(
        model_registry.manifests,
        model_version,
        manifest.model_copy(update={"features": features}),
    )

    response = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": model_version,
            "inputs": {
                "reaction_time_min": 60.0,
                "acid_concentration_mol_L": 2.0,
                "acid_name": "HCl",
            },
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "temperature_C"


@pytest.mark.parametrize(("raw_value", "expected"), [(-5.0, 0.0), (105.0, 100.0)])
def test_prediction_api_clips_to_recovery_domain(
    client: TestClient,
    monkeypatch,
    raw_value: float,
    expected: float,
):
    class ConstantPipeline:
        def predict(self, frame):
            return [raw_value] * len(frame)

    monkeypatch.setitem(model_registry.pipelines, "krr-li-v1", ConstantPipeline())
    response = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "inputs": {
                "temperature_C": 80.0,
                "reaction_time_min": 60.0,
                "acid_concentration_mol_L": 2.0,
                "acid_name": "HCl",
            },
        },
    )
    assert response.status_code == 201
    assert response.json()["predicted_recovery_pct"] == expected
