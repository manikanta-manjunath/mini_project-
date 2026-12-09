"""Database connectivity, migration, and end-to-end CRUD tests (Step 8)."""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL

from backend.app.database import ModelVersionRecord, Prediction
from backend.scripts.verify_db_crud import redact_database_url, run_verification


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_redact_database_url_hides_password():
    """URL redaction strips passwords before logging or printing."""
    raw = "postgresql+psycopg://app_user:super-secret@db.internal:5432/battery_recovery"
    redacted = redact_database_url(raw)
    assert "super-secret" not in redacted
    assert "app_user:***@db.internal:5432/battery_recovery" in redacted


def test_crud_flow_and_non_persistence_of_invalid_requests(client: TestClient, test_db):
    """Verify full Create/Read/List/Export flow and ensure 422 errors are not saved."""
    with test_db() as db:
        db.execute(text("SELECT 1"))
        initial_count = db.query(Prediction).count()
        synced_models = db.query(ModelVersionRecord).count()
        assert synced_models >= 5

    # Create
    create_res = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "inputs": {
                "temperature_C": 75.0,
                "reaction_time_min": 60.0,
                "acid_concentration_mol_L": 2.0,
                "acid_name": "HCl",
            },
        },
    )
    assert create_res.status_code == 201
    pred_id = create_res.json()["prediction_id"]

    # Read by ID
    read_res = client.get(f"/api/v1/predictions/{pred_id}")
    assert read_res.status_code == 200
    assert read_res.json()["prediction_id"] == pred_id
    assert read_res.json()["status"] == "SUCCESS"

    # List with filters
    list_res = client.get("/api/v1/predictions", params={"metal": "Li", "model_version": "krr-li-v1"})
    assert list_res.status_code == 200
    assert any(item["prediction_id"] == pred_id for item in list_res.json())

    # Export JSON and CSV
    export_json = client.get("/api/v1/predictions/export", params={"format": "json", "metal": "Li"})
    assert export_json.status_code == 200
    assert any(item["prediction_id"] == pred_id for item in export_json.json())

    export_csv = client.get("/api/v1/predictions/export", params={"format": "csv", "metal": "Li"})
    assert export_csv.status_code == 200
    assert pred_id in export_csv.text

    # Step 7 rule: invalid requests return 422 and are not persisted
    with test_db() as db:
        count_before_invalid = db.query(Prediction).count()
        assert count_before_invalid == initial_count + 1

    bad_res = client.post(
        "/api/v1/predictions",
        json={
            "metal": "Li",
            "model_version": "krr-li-v1",
            "inputs": {"temperature_C": 500.0},
        },
    )
    assert bad_res.status_code == 422
    with test_db() as db:
        assert db.query(Prediction).count() == count_before_invalid


def test_verify_db_crud_script_end_to_end_sqlite(tmp_path):
    """Run the standalone CRUD verification script end-to-end against a migrated SQLite DB."""
    db_path = tmp_path / "crud_verify.sqlite"
    db_url = URL.create("sqlite", database=str(db_path)).render_as_string(hide_password=False)
    exit_code = run_verification(database_url=db_url, skip_migrate=False, keep_data=False)
    assert exit_code == 0

    engine = create_engine(db_url)
    inspector = inspect(engine)
    assert {"predictions", "model_versions", "alembic_version"} <= set(inspector.get_table_names())
    engine.dispose()


def test_alembic_offline_sql_generation(tmp_path):
    """Verify Alembic can generate PostgreSQL/SQLite DDL in offline --sql mode."""
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", "postgresql+psycopg://user:pass@localhost:5432/battery_recovery")
    cfg.attributes["configure_logger"] = False
    sql_output = tmp_path / "migration.sql"
    with open(sql_output, "w", encoding="utf-8") as fh:
        cfg.output_buffer = fh
        command.upgrade(cfg, "head", sql=True)
    sql_text = sql_output.read_text(encoding="utf-8")
    assert "CREATE TABLE predictions" in sql_text
    assert "CREATE TABLE model_versions" in sql_text


@pytest.mark.skipif(
    not os.getenv("TEST_POSTGRES_URL"),
    reason="Set TEST_POSTGRES_URL to run live PostgreSQL CRUD integration verification.",
)
def test_live_postgresql_crud_verification():
    """Run full migration and FastAPI CRUD verification against a live PostgreSQL instance."""
    pg_url = os.environ["TEST_POSTGRES_URL"]
    assert pg_url.startswith("postgresql")
    exit_code = run_verification(database_url=pg_url, skip_migrate=False, keep_data=False)
    assert exit_code == 0
