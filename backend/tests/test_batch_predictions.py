"""Batch prediction API and transaction tests."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from backend.app.database import Prediction, save_predictions_batch


def _prediction_payload():
    return {
        "temperature_C": 80.0,
        "reaction_time_min": 60.0,
        "acid_concentration_mol_L": 2.0,
        "acid_name": "HCl",
    }


def _stored_prediction(prediction_id):
    return {
        "prediction_id": prediction_id,
        "metal": "Li",
        "model_version": "krr-li-v1",
        "inputs": _prediction_payload(),
        "predicted_recovery_pct": 50.0,
    }


def test_batch_predictions_match_single_predictions(client: TestClient):
    inputs = _prediction_payload()
    single = client.post(
        "/api/v1/predictions",
        json={"metal": "Li", "model_version": "krr-li-v1", "inputs": inputs},
    )
    assert single.status_code == 201

    batch = client.post(
        "/api/v1/predictions/batch",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "items": [{"inputs": inputs}, {"inputs": inputs}],
        },
    )
    assert batch.status_code == 201
    result = batch.json()
    assert result["metal"] == "Li"
    assert result["model_version"] == "krr-li-v1"
    assert [item["predicted_recovery_pct"] for item in result["predictions"]] == [
        single.json()["predicted_recovery_pct"],
        single.json()["predicted_recovery_pct"],
    ]
    assert len({item["prediction_id"] for item in result["predictions"]}) == 2


def test_batch_validation_errors_save_nothing(client: TestClient, test_db):
    with test_db() as db:
        before = db.query(Prediction).count()

    response = client.post(
        "/api/v1/predictions/batch",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "items": [
                {"inputs": _prediction_payload()},
                {"inputs": {**_prediction_payload(), "temperature_C": 150.0}},
            ],
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "items[1].temperature_C"

    with test_db() as db:
        assert db.query(Prediction).count() == before


@pytest.mark.parametrize("items", [[], [{"inputs": _prediction_payload()}] * 101])
def test_batch_rejects_item_counts_outside_one_to_one_hundred(client: TestClient, test_db, items):
    with test_db() as db:
        before = db.query(Prediction).count()

    response = client.post(
        "/api/v1/predictions/batch",
        json={"metal": "Li", "model_version": "krr-li-v1", "items": items},
    )
    assert response.status_code == 422
    with test_db() as db:
        assert db.query(Prediction).count() == before


def test_batch_accepts_one_hundred_items(client: TestClient):
    response = client.post(
        "/api/v1/predictions/batch",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "items": [{"inputs": _prediction_payload()} for _ in range(100)],
        },
    )
    assert response.status_code == 201
    assert len(response.json()["predictions"]) == 100


def test_batch_database_failure_rolls_back_all_rows(test_db):
    duplicate_id = "batch-duplicate-id"
    records = [_stored_prediction(duplicate_id), _stored_prediction(duplicate_id)]
    with test_db() as db:
        with pytest.raises(IntegrityError):
            save_predictions_batch(db, records)
        assert db.query(Prediction).filter(Prediction.id == duplicate_id).count() == 0
