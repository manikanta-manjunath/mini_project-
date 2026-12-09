"""Pytest configuration and fixtures for API testing."""

import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.main as main_module
from backend.app.database import Base, get_db, sync_model_versions
from backend.app.main import app
from backend.app.predictor import model_registry


@pytest.fixture(autouse=True)
def reset_rate_limit_buckets():
    """Prevent rate-limit state from leaking between tests."""
    main_module.rate_limit_buckets.clear()
    yield
    main_module.rate_limit_buckets.clear()


@pytest.fixture(scope="session")
def test_db():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestingSessionLocal


@pytest.fixture(scope="session", autouse=True)
def load_models(test_db):
    """Ensure model registry is loaded and database synced before tests execute."""
    generator = Path(__file__).resolve().parents[1] / "models" / "generate_reference_models.py"
    subprocess.run([sys.executable, str(generator)], check=True)

    model_registry.load_registry()
    db = test_db()
    try:
        sync_model_versions(
            db=db,
            manifests=model_registry.manifests,
            verified_active_versions=set(model_registry.pipelines.keys()),
        )
    finally:
        db.close()


@pytest.fixture
def client(test_db):
    """FastAPI TestClient with overridden database dependency."""
    def override_get_db():
        db = test_db()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
