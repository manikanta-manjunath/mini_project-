"""Alembic schema migration tests."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL

from backend.app.database import Base


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _upgrade(database_path: Path) -> str:
    database_url = URL.create("sqlite", database=str(database_path)).render_as_string(
        hide_password=False
    )
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")
    return database_url


def _assert_schema(database_url: str) -> None:
    engine = create_engine(database_url)
    inspector = inspect(engine)
    assert {"predictions", "model_versions", "alembic_version"} <= set(inspector.get_table_names())
    assert {column["name"] for column in inspector.get_columns("predictions")} == {
        "id",
        "created_at",
        "metal",
        "model_version",
        "inputs_json",
        "predicted_recovery_pct",
        "status",
        "warnings_json",
    }
    assert {column["name"] for column in inspector.get_columns("model_versions")} == {
        "version_id",
        "metal",
        "algorithm",
        "artifact_path",
        "checksum_sha256",
        "manifest_json",
        "is_active",
        "created_at",
    }
    prediction_indexes = {index["name"] for index in inspector.get_indexes("predictions")}
    assert {
        "ix_predictions_created_at",
        "ix_predictions_metal",
        "ix_predictions_model_version",
    } <= prediction_indexes
    engine.dispose()


def test_initial_migration_creates_fresh_sqlite_schema(tmp_path):
    database_url = _upgrade(tmp_path / "fresh.sqlite")
    _assert_schema(database_url)


def test_initial_migration_adopts_existing_create_all_schema(tmp_path):
    database_path = tmp_path / "existing.sqlite"
    database_url = URL.create("sqlite", database=str(database_path)).render_as_string(
        hide_password=False
    )
    engine = create_engine(database_url)
    Base.metadata.create_all(bind=engine)
    engine.dispose()

    migrated_url = _upgrade(database_path)
    _assert_schema(migrated_url)
