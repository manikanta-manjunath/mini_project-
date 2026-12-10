"""Pydantic schemas for request, response, and manifest validation."""

import math
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Target metals supported by project models
TargetMetal = Literal["Li", "Co", "Ni", "Mn"]
MAX_BATCH_ITEMS = 100


class FeatureMetadata(BaseModel):
    """Metadata describing a single feature accepted by a model."""

    name: str = Field(..., min_length=1, description="Feature column identifier")
    type: Literal["numeric", "categorical"] = Field(..., description="Data type of feature")
    unit: str | None = Field(None, description="Physical unit of measurement, e.g. °C, min, mol/L")
    required: bool = Field(True, description="Whether the feature is required for inference")
    default: float | str | None = Field(None, description="Default value if omitted")
    min_value: float | None = Field(None, description="Recommended lower boundary")
    max_value: float | None = Field(None, description="Recommended upper boundary")
    allowed_values: list[str] | None = Field(None, description="Permitted values for categorical features")
    description: str | None = Field(None, description="Domain explanation of feature")

    @model_validator(mode="after")
    def validate_definition(self) -> "FeatureMetadata":
        if self.type == "numeric":
            if self.unit is None or not self.unit.strip():
                raise ValueError("Numeric features must declare a unit.")
            if self.min_value is None or self.max_value is None:
                raise ValueError("Numeric features must declare reviewed minimum and maximum values.")
            if not math.isfinite(self.min_value) or not math.isfinite(self.max_value):
                raise ValueError("Numeric feature bounds must be finite.")
            if self.min_value > self.max_value:
                raise ValueError("Numeric feature minimum cannot exceed its maximum.")
            if self.allowed_values:
                raise ValueError("Numeric features cannot declare categorical values.")
            if self.default is not None:
                if isinstance(self.default, bool) or not isinstance(self.default, (int, float)):
                    raise ValueError("Numeric feature defaults must be numeric.")
                if not math.isfinite(float(self.default)):
                    raise ValueError("Numeric feature defaults must be finite.")
                if not self.min_value <= self.default <= self.max_value:
                    raise ValueError("Numeric feature defaults must be within the reviewed range.")
        else:
            if not self.allowed_values or any(not value for value in self.allowed_values):
                raise ValueError("Categorical features must declare allowed values.")
            if self.min_value is not None or self.max_value is not None:
                raise ValueError("Categorical features cannot declare numeric bounds.")
            if self.default is not None and (
                not isinstance(self.default, str) or self.default not in self.allowed_values
            ):
                raise ValueError("Categorical feature defaults must be in the allowed values.")
        return self


class ModelManifestSchema(BaseModel):
    """Schema for a verified model manifest."""

    model_version: str = Field(..., description="Unique immutable model version identifier")
    metal: TargetMetal = Field(..., description="Target metal this model predicts")
    algorithm: str = Field(..., description="Model algorithm name (e.g., Kernel Ridge Regression, Random Forest)")
    artifact_filename: str = Field(..., min_length=1, description="Path relative to the models directory")
    checksum_sha256: str = Field(
        ...,
        pattern=r"^[0-9a-fA-F]{64}$",
        description="SHA-256 checksum for artifact integrity verification",
    )
    features: list[FeatureMetadata] = Field(..., min_length=1, description="List of expected input features")
    description: str | None = Field(None, description="Model description and training provenance")
    created_at: str | None = Field(None, description="Model release date/timestamp")
    release_date: str = Field(..., min_length=1, description="Model release date ISO string")
    status: Literal["active", "inactive"] = Field(..., description="Model status")
    is_active: bool = Field(True, description="Whether this model is enabled for predictions")
    training_dataset_id: str = Field(..., min_length=1, description="Training dataset identifier")
    library_versions: dict[str, str] = Field(..., min_length=1, description="Key package versions")
    validation_summary: dict[str, Any] = Field(..., min_length=1, description="Validation metrics summary")
    limitations: str = Field(..., min_length=1, description="Model limitations and boundary warnings")
    mae: float | None = Field(None, description="Mean Absolute Error on held-out validation")
    r2_score: float | None = Field(None, description="R2 score on held-out validation")

    model_config = ConfigDict(extra="forbid")

    @field_validator("artifact_filename")
    @classmethod
    def validate_artifact_filename(cls, value: str) -> str:
        path = PurePosixPath(value)
        if (
            "\\" in value
            or path.is_absolute()
            or not path.parts
            or ":" in path.parts[0]
            or path.as_posix() != value
            or any(part in ("", ".", "..") for part in path.parts)
        ):
            raise ValueError("Artifact filename must be a safe relative path under the models directory.")
        return value

    @model_validator(mode="after")
    def validate_manifest_features(self) -> "ModelManifestSchema":
        feature_names = [feature.name for feature in self.features]
        if len(feature_names) != len(set(feature_names)):
            raise ValueError("Manifest feature names must be unique.")
        return self


class ModelPublicSchema(BaseModel):
    """Sanitized public model information for API responses.

    Strictly satisfies security rules: never exposes filesystem paths, URIs, or checksums.
    """

    model_version: str = Field(..., description="Unique immutable model version identifier")
    metal: TargetMetal = Field(..., description="Target metal this model predicts")
    algorithm: str = Field(..., description="Model algorithm name")
    status: str = Field(..., description="Availability status: active or inactive")
    features: list[FeatureMetadata] = Field(..., description="List of accepted input features and ranges")
    release_date: str = Field(..., description="Model release date")
    description: str | None = Field(None, description="Model description and domain context")
    limitations: str | None = Field(None, description="Operational boundaries and limitations")
    validation_summary: dict[str, Any] | None = Field(None, description="Held-out validation summary")
    training_dataset_id: str | None = Field(None, description="Source training dataset identifier")


class PredictionRequest(BaseModel):
    """Request payload for model inference matching the backend.md contract."""

    metal: TargetMetal = Field(
        ...,
        description="Target metal to predict (Li, Co, Ni, or Mn)",
        examples=["Li"],
    )
    model_version: str | None = Field(
        None,
        description="Optional model version ID. If omitted, default active version for the metal is used.",
        examples=["krr-li-v1"],
    )
    inputs: dict[str, Any] = Field(
        ...,
        description="Key-value mapping of operational parameters",
        examples=[{
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
            "h2o2_concentration_vol_pct": 0.0,
            "solid_to_liquid_ratio_g_L": 50.0,
        }],
    )


class PredictionResponse(BaseModel):
    """Prediction response conforming strictly to backend.md."""

    prediction_id: str = Field(..., description="Server-generated unique identifier for this record")
    metal: TargetMetal = Field(..., description="Target metal evaluated")
    predicted_recovery_pct: float = Field(
        ...,
        description="Predicted recovery percentage clipped to [0.0, 100.0]",
    )
    model_version: str = Field(..., description="Model version used for prediction")
    warnings: list[str] = Field(default_factory=list, description="Operational or domain warning messages")


class BatchPredictionItem(BaseModel):
    """Single input item in a batch prediction request."""

    inputs: dict[str, Any] = Field(
        ...,
        description="Operational parameters for this item",
        examples=[{
            "temperature_C": 80.0,
            "reaction_time_min": 60.0,
            "acid_concentration_mol_L": 2.0,
            "acid_name": "HCl",
            "h2o2_concentration_vol_pct": 0.0,
            "solid_to_liquid_ratio_g_L": 50.0,
        }],
    )


class BatchPredictionRequest(BaseModel):
    """Batch prediction request for 1-100 items conforming strictly to Step 4 specification."""

    metal: TargetMetal = Field(..., description="Target metal evaluated for all items", examples=["Li"])
    model_version: str | None = Field(
        None,
        description="Optional model version ID; default model used if omitted",
        examples=["krr-li-v1"],
    )
    items: list[BatchPredictionItem] = Field(
        ...,
        description="List of 1 to 100 input items",
    )

    @field_validator("items")
    @classmethod
    def validate_items_count(cls, v: list[BatchPredictionItem]) -> list[BatchPredictionItem]:
        if not 1 <= len(v) <= MAX_BATCH_ITEMS:
            raise ValueError(f"Batch must contain between 1 and {MAX_BATCH_ITEMS} items.")
        return v


class BatchItemResult(BaseModel):
    """Prediction result for a single item in a batch."""

    prediction_id: str
    predicted_recovery_pct: float
    warnings: list[str] = Field(default_factory=list)


class BatchPredictionResponse(BaseModel):
    """Batch response containing metal, model_version, and ordered predictions."""

    metal: TargetMetal
    model_version: str
    predictions: list[BatchItemResult]


class CsvPredictionRow(BaseModel):
    row_number: int = Field(description="Starting line of the input row in the CSV, counting the header as line 1")
    predictions: dict[TargetMetal, BatchItemResult]


class CsvBatchPredictionResponse(BaseModel):
    model_versions: dict[TargetMetal, str]
    rows: list[CsvPredictionRow]


class PredictionRecordSchema(BaseModel):
    """Detailed stored prediction record including inputs and timestamp."""

    prediction_id: str
    metal: str
    model_version: str
    inputs: dict[str, Any]
    predicted_recovery_pct: float
    status: str
    warnings: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HealthResponse(BaseModel):
    """System health check response."""

    status: str = Field("ok", description="Overall service status")
    service: str = Field(..., description="Service identifier")
    version: str = Field(..., description="Service version")
    environment: str = Field(..., description="Runtime environment")
    active_models: list[str] = Field(..., description="List of registered model versions")
    database_connected: bool = Field(..., description="Whether database connection is healthy")


class LivenessResponse(BaseModel):
    """Minimal liveness response that does not probe dependencies."""

    status: str
    service: str
    version: str
    environment: str


class ReadinessResponse(LivenessResponse):
    """Readiness response exposing dependency status without diagnostic details."""

    database_connected: bool
    models_loaded: bool


class ErrorDetail(BaseModel):
    """Specific parameter issue or validation failure detail."""

    field: str | None = Field(None, description="Field name where error occurred")
    issue: str = Field(..., description="Description of the validation or operational issue")


class ErrorContent(BaseModel):
    """Standardized error container."""

    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable safe error message")
    details: list[ErrorDetail] = Field(default_factory=list, description="List of specific issue details")


class ErrorResponse(BaseModel):
    """Standardized error response conforming strictly to Step 3 specification."""

    error: ErrorContent = Field(..., description="Structured error payload")
    request_id: str = Field(..., description="Request tracking identifier")
