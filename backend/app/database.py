"""Database configuration, models, and session management."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional
from sqlalchemy import Boolean, Column, DateTime, Float, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from .settings import settings


# Configure engine based on database URL
connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    echo=settings.debug,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Prediction(Base):
    """Stores individual model inference requests and generated estimates.

    Conforms to the minimal table schema documented in database.md.
    """

    __tablename__ = "predictions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    metal = Column(String(10), nullable=False, index=True)
    model_version = Column(String(50), nullable=False, index=True)
    inputs_json = Column(Text, nullable=False)
    predicted_recovery_pct = Column(Float, nullable=False)
    status = Column(String(20), default="SUCCESS", nullable=False)
    warnings_json = Column(Text, default="[]", nullable=False)

    @property
    def inputs(self) -> Dict[str, Any]:
        """Deserialize inputs JSON."""
        try:
            return json.loads(self.inputs_json)
        except Exception:
            return {}

    @property
    def warnings(self) -> List[str]:
        """Deserialize warnings JSON."""
        try:
            return json.loads(self.warnings_json)
        except Exception:
            return []


class ModelVersionRecord(Base):
    """Persists model version registry and manifests as recommended in database.md."""

    __tablename__ = "model_versions"

    version_id = Column(String(50), primary_key=True, index=True)
    metal = Column(String(10), nullable=False, index=True)
    algorithm = Column(String(100), nullable=False)
    artifact_path = Column(String(255), nullable=False)
    checksum_sha256 = Column(String(64), nullable=False)
    manifest_json = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


def get_db() -> Generator[Session, None, None]:
    """FastAPI database session dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def save_prediction(
    db: Session,
    prediction_id: str,
    metal: str,
    model_version: str,
    inputs: Dict[str, Any],
    predicted_recovery_pct: float,
    warnings: List[str],
    status: str = "SUCCESS",
) -> Prediction:
    """Persist a prediction result to the database."""
    record = Prediction(
        id=prediction_id,
        metal=metal,
        model_version=model_version,
        inputs_json=json.dumps(inputs),
        predicted_recovery_pct=float(predicted_recovery_pct),
        warnings_json=json.dumps(warnings),
        status=status,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def save_predictions_batch(
    db: Session,
    records_data: List[Dict[str, Any]],
) -> List[Prediction]:
    """Persist multiple prediction results in a single transaction (all-or-nothing rollback)."""
    records = [
        Prediction(
            id=item["prediction_id"],
            metal=item["metal"],
            model_version=item["model_version"],
            inputs_json=json.dumps(item["inputs"]),
            predicted_recovery_pct=float(item["predicted_recovery_pct"]),
            warnings_json=json.dumps(item.get("warnings", [])),
            status=item.get("status", "SUCCESS"),
        )
        for item in records_data
    ]
    try:
        db.add_all(records)
        db.commit()
        return records
    except Exception:
        db.rollback()
        raise


def get_prediction_by_id(db: Session, prediction_id: str) -> Optional[Prediction]:
    """Retrieve a prediction record by its unique identifier."""
    return db.query(Prediction).filter(Prediction.id == prediction_id).first()


def list_predictions(
    db: Session,
    metal: Optional[str] = None,
    model_version: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[Prediction]:
    """List recent prediction records with filtering and pagination."""
    query = db.query(Prediction)
    if metal:
        query = query.filter(Prediction.metal == metal)
    if model_version:
        query = query.filter(Prediction.model_version == model_version)
    if date_from:
        query = query.filter(Prediction.created_at >= date_from)
    if date_to:
        query = query.filter(Prediction.created_at <= date_to)
    return query.order_by(Prediction.created_at.desc()).offset(offset).limit(limit).all()



def sync_model_versions(
    db: Session,
    manifests: Dict[str, Any],
    verified_active_versions: set,
) -> None:
    """Idempotently syncs loaded model manifests into the model_versions table.

    - Upserts manifests into model_versions
    - Marks missing or unverified manifests as is_active=False
    - Never deletes rows
    """
    try:
        existing_records = {rec.version_id: rec for rec in db.query(ModelVersionRecord).all()}

        # Upsert discovered manifests
        for v_id, manifest in manifests.items():
            is_active = (v_id in verified_active_versions and getattr(manifest, "status", "active") == "active")
            manifest_dict = manifest.model_dump() if hasattr(manifest, "model_dump") else dict(manifest)
            artifact_rel = str(getattr(manifest, "artifact_filename", ""))

            if v_id in existing_records:
                rec = existing_records[v_id]
                rec.metal = manifest.metal
                rec.algorithm = manifest.algorithm
                rec.artifact_path = artifact_rel
                rec.checksum_sha256 = manifest.checksum_sha256
                rec.manifest_json = json.dumps(manifest_dict)
                rec.is_active = is_active
            else:
                new_rec = ModelVersionRecord(
                    version_id=v_id,
                    metal=manifest.metal,
                    algorithm=manifest.algorithm,
                    artifact_path=artifact_rel,
                    checksum_sha256=manifest.checksum_sha256,
                    manifest_json=json.dumps(manifest_dict),
                    is_active=is_active,
                )
                db.add(new_rec)

        # Mark records in DB that are not in current manifests as inactive (NEVER delete)
        for v_id, rec in existing_records.items():
            if v_id not in manifests:
                rec.is_active = False

        db.commit()
    except Exception as e:
        db.rollback()
        raise e
