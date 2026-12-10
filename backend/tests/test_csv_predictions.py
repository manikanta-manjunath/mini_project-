"""CSV upload, inference and persistence through the public API."""

import csv
import io

import pytest
from fastapi.testclient import TestClient

from backend.app.database import Prediction
from backend.app.predictor import model_registry
from backend.app.settings import settings

UPLOAD_URL = "/api/v1/predictions/batch/csv"
TEMPLATE_URL = f"{UPLOAD_URL}-template"
REQUIRED_HEADER = "temperature_C,reaction_time_min,acid_concentration_mol_L,acid_name"
VALID_ROW = '80,60,2,"HCl"'


def upload_csv(client: TestClient, content: str | bytes, **kwargs):
    return client.post(UPLOAD_URL, files={"file": ("conditions.csv", content, "text/csv")}, **kwargs)


def test_csv_template_and_upload_match_json_predictions(client, test_db):
    template = client.get(TEMPLATE_URL)
    assert template.status_code == 200
    assert template.headers["content-type"].startswith("text/csv")
    assert "leaching-conditions-template.csv" in template.headers["content-disposition"]
    columns, = csv.reader(io.StringIO(template.text))
    assert columns == [f.name for f in model_registry.manifests["krr-li-v1"].features]

    inputs = [
        dict(zip(columns, [80, 60, 2.0, 0, 50, "HCl", "NMC"])),
        dict(zip(columns, [70, 45, 1.5, 2, 30, "H2SO4", "NMC"])),
    ]
    csv_content = (
        "\ufeff" + template.text + '80,60,2,0,50,"HCl",NMC\r\n\r\n70,45,1.5,2,30,H2SO4,NMC\r\n'
    )
    with test_db() as db:
        before = db.query(Prediction).count()

    response = upload_csv(client, csv_content.encode("utf-8"))
    assert response.status_code == 201, response.text
    batch = response.json()
    assert batch["model_versions"] == {
        "Li": "krr-li-v1", "Co": "krr-co-v1", "Ni": "krr-ni-v1", "Mn": "krr-mn-v1",
    }
    assert [row["row_number"] for row in batch["rows"]] == [2, 4]
    with test_db() as db:
        assert db.query(Prediction).count() == before + 8

    for metal in batch["model_versions"]:
        expected = client.post(
            "/api/v1/predictions/batch",
            json={"metal": metal, "items": [{"inputs": row} for row in inputs]},
        )
        assert expected.status_code == 201, expected.text
        for row, known in zip(batch["rows"], expected.json()["predictions"]):
            result = row["predictions"][metal]
            assert result["predicted_recovery_pct"] == known["predicted_recovery_pct"]
            assert result["prediction_id"] != known["prediction_id"]


@pytest.mark.parametrize(
    ("csv_content", "field"),
    [
        (b"\xff\xfe", "file"),
        ("", "file"),
        (REQUIRED_HEADER + "\n", "file"),
        (REQUIRED_HEADER + ",unexpected\n" + VALID_ROW + ",1\n", "unexpected"),
        (REQUIRED_HEADER + ",acid_name\n" + VALID_ROW + ",HCl\n", "acid_name"),
        ("temperature_C,acid_name\n80,HCl\n", "reaction_time_min"),
        (REQUIRED_HEADER + "\n" + VALID_ROW + '\n80,60,2,"HCl\n', "rows[3]"),
        (REQUIRED_HEADER + "\n" + VALID_ROW + "\n80,60,2\n", "rows[3]"),
        (REQUIRED_HEADER + "\n" + VALID_ROW + "\n,60,2,HCl\n", "rows[3].temperature_C"),
        (REQUIRED_HEADER + "\n" + VALID_ROW + "\n150,60,2,HCl\n", "rows[3].temperature_C"),
        (REQUIRED_HEADER + "\n" + VALID_ROW + "\nNaN,60,2,HCl\n", "rows[3].temperature_C"),
        (REQUIRED_HEADER + "\n" + VALID_ROW + "\n80,60,2,unknown\n", "rows[3].acid_name"),
        (REQUIRED_HEADER + "\n" + (VALID_ROW + "\n") * 101, "file"),
    ],
)
def test_invalid_csv_saves_nothing(client, test_db, csv_content, field):
    with test_db() as db:
        before = db.query(Prediction).count()

    response = upload_csv(client, csv_content)
    assert response.status_code == 422, response.text
    assert response.json()["error"]["details"][0]["field"] == field
    with test_db() as db:
        assert db.query(Prediction).count() == before


def test_csv_accepts_optional_fields_omitted_or_blank(client):
    content = REQUIRED_HEADER + ",h2o2_concentration_vol_pct\n" + (VALID_ROW + ",\n") * 100
    response = upload_csv(client, content)
    assert response.status_code == 201, response.text
    assert len(response.json()["rows"]) == 100


def test_csv_requires_all_target_models(client, test_db, monkeypatch):
    monkeypatch.delitem(model_registry.pipelines, "krr-mn-v1")
    with test_db() as db:
        before = db.query(Prediction).count()

    response = upload_csv(client, REQUIRED_HEADER + "\n" + VALID_ROW)
    assert response.status_code == 503, response.text
    with test_db() as db:
        assert db.query(Prediction).count() == before


def test_csv_uses_existing_request_controls(client, monkeypatch):
    content = REQUIRED_HEADER + "\n" + VALID_ROW
    monkeypatch.setattr(settings, "api_key", "test-secret")
    monkeypatch.setattr(settings, "batch_rate_limit_requests", 1)
    headers = {"X-API-Key": "test-secret"}

    assert upload_csv(client, content).status_code == 401
    assert client.get(TEMPLATE_URL, headers=headers).status_code == 200
    assert upload_csv(client, content, headers=headers).status_code == 201
    assert upload_csv(client, content, headers=headers).status_code == 429


def test_default_version_resolves_a_model_for_the_requested_metal(client, monkeypatch):
    monkeypatch.setitem(settings.default_models, "Li", "krr-co-v1")
    response = client.post("/api/v1/predictions", json={"metal": "Li", "inputs": {}})
    assert response.status_code == 201, response.text
    assert response.json()["model_version"] == "krr-li-v1"
