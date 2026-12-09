"""Verify database connectivity, schema migrations, and full FastAPI CRUD flow.

Usage (from backend/ or repository root with PYTHONPATH configured):
    python -m backend.scripts.verify_db_crud
    python -m backend.scripts.verify_db_crud --database-url sqlite:///./verify_crud.db
    python -m backend.scripts.verify_db_crud --keep-data

Never prints database passwords or raw connection secrets.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunparse

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def redact_database_url(database_url: str) -> str:
    """Return database URL with any password replaced by '***'."""
    parsed = urlparse(database_url)
    if not parsed.password:
        return database_url
    host = parsed.hostname or ""
    if parsed.port:
        host = f"{host}:{parsed.port}"
    user = parsed.username or ""
    netloc = f"{user}:***@{host}" if user else host
    return urlunparse(parsed._replace(netloc=netloc))


def run_verification(database_url: str | None = None, skip_migrate: bool = False, keep_data: bool = False) -> int:
    """Verify DB connection, Alembic schema, and API CRUD roundtrip."""
    if database_url:
        os.environ["DATABASE_URL"] = database_url

    # Import backend settings/app after optional DATABASE_URL override.
    from backend.app import main as app_main
    from backend.app.database import ModelVersionRecord, Prediction, get_db
    from backend.app.settings import settings

    target_url = database_url or settings.database_url
    os.environ["DATABASE_URL"] = target_url
    settings.database_url = target_url
    redacted = redact_database_url(target_url)
    print(f"[1/5] Target database: {redacted}")

    connect_args = {"check_same_thread": False} if target_url.startswith("sqlite") else {}
    engine = create_engine(target_url, connect_args=connect_args)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            dialect = engine.dialect.name
            if dialect == "postgresql":
                db_user, db_name = conn.execute(
                    text("SELECT current_user, current_database()")
                ).fetchone()
                print(f"[2/5] Database connection OK (dialect={dialect}, user={db_user}, db={db_name})")
            else:
                print(f"[2/5] Database connection OK (dialect={dialect})")
    except Exception as exc:  # noqa: BLE001 - report all connection failures uniformly
        print(f"[FAIL] Database connection failed ({type(exc).__name__}): {exc}")
        engine.dispose()
        return 1

    try:
        if not skip_migrate:
            cfg = Config(str(BACKEND_DIR / "alembic.ini"))
            cfg.set_main_option("sqlalchemy.url", target_url.replace("%", "%%"))
            cfg.attributes["configure_logger"] = False
            command.upgrade(cfg, "head")

        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        expected_tables = {"predictions", "model_versions", "alembic_version"}
        missing = expected_tables - tables
        if missing:
            print(f"[FAIL] Missing expected tables: {sorted(missing)}")
            engine.dispose()
            return 1
        print(f"[3/5] Schema verification OK (tables={sorted(expected_tables)})")
    except Exception as exc:  # noqa: BLE001 - report all verification failures uniformly
        print(f"[FAIL] Schema/migration check failed ({type(exc).__name__}): {exc}")
        engine.dispose()
        return 1

    # Override app DB dependency & SessionLocal to target the verified database cleanly.
    prev_auto_migrate = settings.auto_migrate
    prev_session_local = app_main.SessionLocal
    prev_override = app_main.app.dependency_overrides.get(get_db)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    settings.auto_migrate = False
    app_main.SessionLocal = TestSessionLocal
    app_main.app.dependency_overrides[get_db] = override_get_db
    created_ids: list[str] = []

    try:
        with TestClient(app_main.app) as client:
            health = client.get("/health")
            ready = client.get("/ready")
            if health.status_code != 200 or ready.status_code != 200:
                print(f"[FAIL] Health/readiness failed: /health={health.status_code}, /ready={ready.status_code}")
                return 1

            models_res = client.get("/api/v1/models")
            if models_res.status_code != 200 or not models_res.json():
                print(f"[FAIL] Model catalog check failed: status={models_res.status_code}")
                return 1

            # Create single prediction
            single_payload = {
                "metal": "Li",
                "model_version": "krr-li-v1",
                "inputs": {
                    "temperature_C": 80.0,
                    "reaction_time_min": 60.0,
                    "acid_concentration_mol_L": 2.0,
                    "acid_name": "HCl",
                },
            }
            create_res = client.post("/api/v1/predictions", json=single_payload)
            if create_res.status_code != 201:
                print(f"[FAIL] Single prediction create failed: {create_res.status_code} {create_res.text}")
                return 1
            pred_id = create_res.json()["prediction_id"]
            created_ids.append(pred_id)

            # Read by ID
            get_res = client.get(f"/api/v1/predictions/{pred_id}")
            if get_res.status_code != 200 or get_res.json()["prediction_id"] != pred_id:
                print(f"[FAIL] Prediction read-by-id failed: {get_res.status_code}")
                return 1

            # List & filter
            list_res = client.get("/api/v1/predictions", params={"metal": "Li", "model_version": "krr-li-v1", "limit": 20})
            if list_res.status_code != 200 or not any(r["prediction_id"] == pred_id for r in list_res.json()):
                print(f"[FAIL] Prediction list/filter failed: {list_res.status_code}")
                return 1

            # Export JSON & CSV
            export_json = client.get("/api/v1/predictions/export", params={"format": "json", "metal": "Li"})
            export_csv = client.get("/api/v1/predictions/export", params={"format": "csv", "metal": "Li"})
            if export_json.status_code != 200 or export_csv.status_code != 200:
                print(f"[FAIL] Prediction export failed: json={export_json.status_code}, csv={export_csv.status_code}")
                return 1

            # Batch create
            batch_res = client.post(
                "/api/v1/predictions/batch",
                json={
                    "metal": "Li",
                    "model_version": "krr-li-v1",
                    "items": [{"inputs": single_payload["inputs"]}, {"inputs": single_payload["inputs"]}],
                },
            )
            if batch_res.status_code != 201 or len(batch_res.json()["predictions"]) != 2:
                print(f"[FAIL] Batch prediction create failed: {batch_res.status_code}")
                return 1
            created_ids.extend(item["prediction_id"] for item in batch_res.json()["predictions"])

            # Verify invalid request (422) does NOT persist a row (Step 7)
            with TestSessionLocal() as db:
                count_before = db.query(Prediction).count()
                synced_models = db.query(ModelVersionRecord).count()
            bad_res = client.post(
                "/api/v1/predictions",
                json={
                    "metal": "Li",
                    "model_version": "krr-li-v1",
                    "inputs": {**single_payload["inputs"], "temperature_C": 999.0},
                },
            )
            with TestSessionLocal() as db:
                count_after = db.query(Prediction).count()
            if bad_res.status_code != 422 or count_after != count_before:
                print(f"[FAIL] Failed-request non-persistence check failed: status={bad_res.status_code}")
                return 1

            print(
                f"[4/5] CRUD & API verification OK "
                f"(created={len(created_ids)} records, synced_models={synced_models}, 422_not_persisted=True)"
            )
    finally:
        if not keep_data and created_ids:
            with TestSessionLocal() as db:
                db.query(Prediction).filter(Prediction.id.in_(created_ids)).delete(synchronize_session=False)
                db.commit()
            print(f"[5/5] Cleanup OK (removed {len(created_ids)} verification rows)")
        else:
            print("[5/5] Cleanup skipped (--keep-data or no rows created)")

        settings.auto_migrate = prev_auto_migrate
        app_main.SessionLocal = prev_session_local
        if prev_override is not None:
            app_main.app.dependency_overrides[get_db] = prev_override
        else:
            app_main.app.dependency_overrides.pop(get_db, None)
        engine.dispose()

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify backend database connection and CRUD flow.")
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional SQLAlchemy database URL override (defaults to DATABASE_URL / .env).",
    )
    parser.add_argument(
        "--skip-migrate",
        action="store_true",
        help="Skip running `alembic upgrade head` before checking tables.",
    )
    parser.add_argument(
        "--keep-data",
        action="store_true",
        help="Keep synthetic verification prediction rows after completion.",
    )
    args = parser.parse_args()
    return run_verification(
        database_url=args.database_url,
        skip_migrate=args.skip_migrate,
        keep_data=args.keep_data,
    )


if __name__ == "__main__":
    raise SystemExit(main())
