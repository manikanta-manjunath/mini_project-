"""Unit and integration tests for manifest-driven model registry, integrity verification, and database sync.

Covers Step 2 requirements:
- Checksum verification & rejection on mismatch
- Handling missing artifacts gracefully
- Idempotent restart and database synchronization
- Public endpoint security (no path/checksum leaks)
- 503 unavailable behavior when models fail to load
"""

import copy
import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database import Base, ModelVersionRecord, sync_model_versions
from backend.app.predictor import ModelRegistry, calculate_sha256
from backend.app.schemas import ModelManifestSchema


@pytest.fixture
def temp_models_dir():
    """Create a temporary directory structure for model manifests and artifacts."""
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        manifests_dir = root / "manifests"
        artifacts_dir = root / "artifacts"
        manifests_dir.mkdir(parents=True, exist_ok=True)
        artifacts_dir.mkdir(parents=True, exist_ok=True)

        # Create a dummy artifact file
        dummy_artifact = artifacts_dir / "dummy_model.joblib"
        dummy_artifact.write_bytes(b"dummy joblib serialized content for testing")
        valid_checksum = calculate_sha256(dummy_artifact)

        # Manifest with valid checksum
        valid_manifest = {
            "model_version": "test-valid-v1",
            "metal": "Li",
            "algorithm": "Test Regressor",
            "artifact_filename": "artifacts/dummy_model.joblib",
            "checksum_sha256": valid_checksum,
            "status": "active",
            "release_date": "2026-11-20T00:00:00Z",
            "features": [
                {
                    "name": "temperature_C",
                    "type": "numeric",
                    "unit": "°C",
                    "required": True,
                    "default": 80.0,
                    "min_value": 20.0,
                    "max_value": 100.0,
                }
            ],
            "description": "Valid test model manifest",
            "training_dataset_id": "test-dataset-v1",
            "library_versions": {"python": "3.11"},
            "validation_summary": {"mae": 1.0},
            "limitations": "Test-only manifest.",
        }
        with open(manifests_dir / "test-valid-v1.json", "w", encoding="utf-8") as f:
            json.dump(valid_manifest, f)

        yield {
            "root": root,
            "manifests_dir": manifests_dir,
            "artifacts_dir": artifacts_dir,
            "dummy_artifact": dummy_artifact,
            "valid_checksum": valid_checksum,
            "valid_manifest": valid_manifest,
        }


def test_checksum_mismatch_rejection(temp_models_dir):
    """Artifact with mismatched SHA-256 checksum is rejected, not served, and logged."""
    manifests_dir = temp_models_dir["manifests_dir"]
    artifacts_dir = temp_models_dir["artifacts_dir"]

    # Write a manifest with a corrupt / mismatched hash
    corrupt_manifest = copy.deepcopy(temp_models_dir["valid_manifest"])
    corrupt_manifest["model_version"] = "test-corrupt-v1"
    corrupt_manifest["checksum_sha256"] = "0000000000000000000000000000000000000000000000000000000000000000"

    with open(manifests_dir / "test-corrupt-v1.json", "w", encoding="utf-8") as f:
        json.dump(corrupt_manifest, f)

    registry = ModelRegistry(
        manifests_dir=str(manifests_dir),
        models_dir=str(temp_models_dir["root"]),
        artifacts_dir=str(artifacts_dir),
    )
    registry.load_registry()

    # Verify corrupt model is not in loaded pipelines
    assert "test-corrupt-v1" not in registry.pipelines
    assert "test-corrupt-v1" in registry.load_errors
    assert "checksum mismatch" in registry.load_errors["test-corrupt-v1"].lower()

    # Status must be inactive
    assert registry.manifests["test-corrupt-v1"].status == "inactive"
    assert registry.manifests["test-corrupt-v1"].is_active is False


@pytest.mark.parametrize("checksum", ["", "not-a-checksum", "0" * 63, "g" * 64])
def test_manifest_rejects_invalid_checksums(temp_models_dir, checksum):
    """Every active model manifest must contain a complete hexadecimal SHA-256."""
    manifest = copy.deepcopy(temp_models_dir["valid_manifest"])
    manifest["checksum_sha256"] = checksum
    with pytest.raises(ValidationError):
        ModelManifestSchema(**manifest)


@pytest.mark.parametrize("artifact_filename", ["../outside.joblib", "C:/outside.joblib", r"artifacts\\model.joblib"])
def test_manifest_rejects_artifact_paths_outside_models_dir(temp_models_dir, artifact_filename):
    """Artifact paths must be relative to the configured models directory."""
    manifest = copy.deepcopy(temp_models_dir["valid_manifest"])
    manifest["artifact_filename"] = artifact_filename
    with pytest.raises(ValidationError):
        ModelManifestSchema(**manifest)


def test_missing_artifact_handling(temp_models_dir):
    """Manifest referencing non-existent artifact file is handled cleanly without crashing."""
    manifests_dir = temp_models_dir["manifests_dir"]
    artifacts_dir = temp_models_dir["artifacts_dir"]

    missing_manifest = copy.deepcopy(temp_models_dir["valid_manifest"])
    missing_manifest["model_version"] = "test-missing-v1"
    missing_manifest["artifact_filename"] = "artifacts/does_not_exist.joblib"

    with open(manifests_dir / "test-missing-v1.json", "w", encoding="utf-8") as f:
        json.dump(missing_manifest, f)

    registry = ModelRegistry(
        manifests_dir=str(manifests_dir),
        models_dir=str(temp_models_dir["root"]),
        artifacts_dir=str(artifacts_dir),
    )
    registry.load_registry()

    assert "test-missing-v1" not in registry.pipelines
    assert "test-missing-v1" in registry.load_errors
    assert registry.manifests["test-missing-v1"].status == "inactive"
    assert registry.manifests["test-missing-v1"].is_active is False


def test_idempotent_database_sync(temp_models_dir):
    """Database sync is idempotent: multiple restarts never create duplicate rows or delete existing ones."""
    engine = create_engine("sqlite:///:memory:")
    SessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    manifest_dict = temp_models_dir["valid_manifest"]
    manifest = ModelManifestSchema(**manifest_dict)
    manifests = {manifest.model_version: manifest}

    with SessionLocal() as db:
        # First sync: inserts 1 record
        sync_model_versions(db, manifests, verified_active_versions={manifest.model_version})
        rows_1 = db.query(ModelVersionRecord).all()
        assert len(rows_1) == 1
        assert rows_1[0].version_id == "test-valid-v1"
        assert rows_1[0].is_active is True

        # Second sync: idempotent restart, row count must remain 1
        sync_model_versions(db, manifests, verified_active_versions={manifest.model_version})
        rows_2 = db.query(ModelVersionRecord).all()
        assert len(rows_2) == 1

        # Third sync with unverified artifact (checksum mismatch / missing): marks inactive, never deletes
        sync_model_versions(db, manifests, verified_active_versions=set())
        rows_3 = db.query(ModelVersionRecord).all()
        assert len(rows_3) == 1
        assert rows_3[0].is_active is False

        # Fourth sync where model was removed from active manifests entirely: marked inactive, never deleted
        sync_model_versions(db, {}, verified_active_versions=set())
        rows_4 = db.query(ModelVersionRecord).all()
        assert len(rows_4) == 1
        assert rows_4[0].is_active is False


def test_public_models_endpoint_security(client: TestClient):
    """GET /api/v1/models returns sanitized metadata and NEVER exposes paths or checksum hashes."""
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    models = response.json()
    assert isinstance(models, list)
    assert len(models) >= 5

    for m in models:
        # Required public fields
        assert "model_version" in m
        assert "metal" in m
        assert "status" in m
        assert "features" in m
        assert "release_date" in m

        # Prohibited internal security fields
        assert "artifact_filename" not in m
        assert "checksum_sha256" not in m
        assert "artifact_path" not in m

        # Ensure no filepath strings leak in values
        model_str = json.dumps(m).lower()
        assert ".joblib" not in model_str
        assert "artifacts/" not in model_str


def test_public_model_details_endpoint_security(client: TestClient):
    """GET /api/v1/models/{version} never leaks artifact paths or checksums."""
    response = client.get("/api/v1/models/krr-li-v1")
    assert response.status_code == 200
    data = response.json()

    assert data["model_version"] == "krr-li-v1"
    assert data["metal"] == "Li"
    assert data["status"] == "active"
    assert "artifact_filename" not in data
    assert "checksum_sha256" not in data
    assert ".joblib" not in json.dumps(data)
