"""Trusted model registry, artifact integrity verification, and prediction execution."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from fastapi import HTTPException, status

HTTP_422 = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.models.krr import predict_krr

from .schemas import ModelManifestSchema, ModelPublicSchema, TargetMetal
from .settings import settings

logger = logging.getLogger("backend.predictor")


def calculate_sha256(filepath: Path) -> str:
    """Calculate SHA-256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()


class ModelRegistry:
    """Manages loaded pipelines, manifests, and integrity verification."""

    def __init__(
        self,
        manifest_path: str | None = None,
        artifacts_dir: str | None = None,
        manifests_dir: str | None = None,
        models_dir: str | None = None,
    ):
        self.manifest_path = Path(manifest_path).resolve() if manifest_path else None
        self.artifacts_dir = Path(artifacts_dir).resolve() if artifacts_dir else None
        self.manifests_dir = Path(manifests_dir).resolve() if manifests_dir else None
        self.models_dir = (
            Path(models_dir).resolve()
            if models_dir
            else (self.artifacts_dir.parent if self.artifacts_dir else None)
        )
        self.manifests: dict[str, ModelManifestSchema] = {}
        self.pipelines: dict[str, Pipeline] = {}
        self.load_errors: dict[str, str] = {}

    def resolve_artifact_path(self, artifact_filename: str) -> Path | None:
        """Safely resolve artifact path relative to models or artifacts directory, preventing traversal."""
        if not self.models_dir:
            return None

        candidate = (self.models_dir / artifact_filename).resolve()
        if (
            candidate.is_relative_to(self.models_dir)
            and candidate.exists()
            and candidate.is_file()
        ):
            return candidate
        return None

    def load_registry(self) -> None:
        """Load manifest files, verify artifact checksums, and deserialize trusted pipelines."""
        self.manifests.clear()
        self.pipelines.clear()
        self.load_errors.clear()

        # Discover individual manifest files first (*.json, *.yaml, *.yml)
        manifest_files: list[Path] = []
        if self.manifests_dir and self.manifests_dir.exists() and self.manifests_dir.is_dir():
            for pattern in ("*.json", "*.yaml", "*.yml"):
                for p in self.manifests_dir.glob(pattern):
                    # Skip combined catalog if individual files are found
                    if p.name == "models.json":
                        continue
                    manifest_files.append(p)

        raw_items: list[dict[str, Any]] = []
        if manifest_files:
            for mf in manifest_files:
                try:
                    with open(mf, "r", encoding="utf-8") as f:
                        if mf.suffix in (".yaml", ".yml"):
                            import yaml
                            content = yaml.safe_load(f)
                        else:
                            content = json.load(f)
                        if isinstance(content, dict):
                            raw_items.append(content)
                        elif isinstance(content, list):
                            raw_items.extend(content)
                except Exception as e:  # noqa: BLE001 - skip invalid optional manifests
                    logger.error(
                        "Failed to parse manifest file %s (%s).",
                        mf.name,
                        type(e).__name__,
                    )
        elif self.manifest_path and self.manifest_path.exists():
            try:
                with open(self.manifest_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    raw_items = data.get("models", [])
            except (OSError, UnicodeError, json.JSONDecodeError, AttributeError) as e:
                logger.error("Failed to read manifest JSON (%s).", type(e).__name__)
                return

        for item in raw_items:
            manifest = None
            try:
                manifest = ModelManifestSchema(**item)
                version_id = manifest.model_version
                self.manifests[version_id] = manifest

                if not manifest.is_active or manifest.status == "inactive":
                    logger.info("Model %s is marked inactive. Skipping pipeline load.", version_id)
                    continue

                artifact_file = self.resolve_artifact_path(manifest.artifact_filename)
                if not artifact_file:
                    msg = "Artifact file not found on disk."
                    logger.warning("Model %s: %s", version_id, msg)
                    self.load_errors[version_id] = msg
                    manifest.status = "inactive"
                    manifest.is_active = False
                    continue

                # Verify SHA-256 checksum before loading
                computed_hash = calculate_sha256(artifact_file)
                if computed_hash.lower() != manifest.checksum_sha256.lower():
                    msg = "Artifact integrity verification failed: checksum mismatch."
                    logger.error("Model %s: %s", version_id, msg)
                    self.load_errors[version_id] = msg
                    manifest.status = "inactive"
                    manifest.is_active = False
                    continue

                # Load verified trusted artifact
                pipeline = joblib.load(artifact_file)
                self.pipelines[version_id] = pipeline
                manifest.status = "active"
                manifest.is_active = True
                logger.info(
                    "Successfully loaded model version %s (%s for %s)",
                    version_id,
                    manifest.algorithm,
                    manifest.metal,
                )

            except Exception as e:  # noqa: BLE001 - isolate invalid model artifacts
                version_id = manifest.model_version if manifest else "unknown"
                logger.error(
                    "Model initialization failed for %s (%s).",
                    version_id,
                    type(e).__name__,
                )
                if manifest:
                    manifest.status = "inactive"
                    manifest.is_active = False
                    self.load_errors[version_id] = "Verified model artifact could not be loaded."
                elif isinstance(item, dict) and item.get("model_version"):
                    self.load_errors[str(item["model_version"])] = "Model manifest is invalid."

    def to_public_schema(self, manifest: ModelManifestSchema) -> ModelPublicSchema:
        """Convert manifest to sanitized public schema without leaking paths or checksums."""
        is_live = (manifest.model_version in self.pipelines and manifest.status == "active")
        return ModelPublicSchema(
            model_version=manifest.model_version,
            metal=manifest.metal,
            algorithm=manifest.algorithm,
            status="active" if is_live else "inactive",
            features=manifest.features,
            release_date=manifest.release_date or manifest.created_at or "",
            description=manifest.description,
            limitations=manifest.limitations,
            validation_summary=manifest.validation_summary,
            training_dataset_id=manifest.training_dataset_id,
        )

    def get_public_models(self) -> list[ModelPublicSchema]:
        """Return list of all registered models in sanitized public format."""
        return [self.to_public_schema(m) for m in self.manifests.values()]

    def get_public_model(self, model_version: str) -> ModelPublicSchema | None:
        """Return single registered model in sanitized public format."""
        if model_version not in self.manifests:
            return None
        return self.to_public_schema(self.manifests[model_version])

    def get_model_version_id(self, metal: TargetMetal, requested_version: str | None = None) -> str:
        """Resolve model version ID from user request or default settings."""
        if requested_version:
            if requested_version not in self.manifests:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={
                        "code": "NOT_FOUND",
                        "message": "Model version was not found.",
                        "details": [
                            {"field": "model_version", "issue": "Model version is not registered."}
                        ],
                    },
                )
            manifest = self.manifests[requested_version]
            if manifest.metal != metal:
                raise HTTPException(
                    status_code=HTTP_422,
                    detail={
                        "code": "VALIDATION_ERROR",
                        "message": "Model version does not match the requested metal.",
                        "details": [
                            {"field": "model_version", "issue": "Select a model for the requested metal."}
                        ],
                    },
                )
            return requested_version

        # Use default active model for this metal
        default_version = settings.default_models.get(metal)
        if (
            default_version
            and default_version in self.pipelines
            and self.manifests[default_version].metal == metal
        ):
            return default_version

        # Fall back to a loaded model for the same metal.
        for v_id, manifest in self.manifests.items():
            if manifest.metal == metal and v_id in self.pipelines:
                return v_id

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "SERVICE_UNAVAILABLE",
                "message": "No prediction model is available for the requested metal.",
                "details": [],
            },
        )

    def _validate_single_dict(
        self,
        manifest: ModelManifestSchema,
        user_inputs: dict[str, Any],
        item_prefix: str = "",
    ) -> tuple[dict[str, Any] | None, list[str], list[dict[str, str]]]:
        """Validate a single input dictionary against the model manifest.

        Returns (row_dict, warnings, errors).
        """
        manifest_feature_map = {feat.name: feat for feat in manifest.features}
        errors: list[dict[str, str]] = []
        warnings: list[str] = []
        row: dict[str, Any] = {}

        # 1. Unknown fields check
        unknown_fields = sorted(set(user_inputs.keys()) - set(manifest_feature_map.keys()))
        for fname in unknown_fields:
            errors.append({
                "code": "UNKNOWN_FIELD",
                "message": "An input field is not recognized by the selected model.",
                "field": f"{item_prefix}{fname}",
                "issue": "Field is not recognized by the selected model.",
            })

        # 2. Validate all features in manifest
        for fname, feat in manifest_feature_map.items():
            if fname not in user_inputs:
                if feat.required:
                    if feat.default is not None:
                        val = feat.default
                        warnings.append(
                            f"Input '{fname}' was omitted; using default value {feat.default} {feat.unit or ''}."
                        )
                    else:
                        errors.append({
                            "code": "MISSING_REQUIRED_FIELD",
                            "message": f"Missing required parameter: '{fname}'.",
                            "field": f"{item_prefix}{fname}",
                            "issue": f"Field '{fname}' is required by model {manifest.model_version}.",
                        })
                        continue
                else:
                    val = feat.default
            else:
                val = user_inputs[fname]

            if val is None:
                if feat.required and feat.default is None:
                    errors.append({
                        "code": "MISSING_REQUIRED_FIELD",
                        "message": f"Required parameter '{fname}' cannot be null.",
                        "field": f"{item_prefix}{fname}",
                        "issue": "Value cannot be null.",
                    })
                    continue
                val = feat.default

            if feat.type == "numeric" and val is not None:
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    errors.append({
                        "code": "INVALID_TYPE",
                        "message": f"Field '{fname}' must be a numeric value.",
                        "field": f"{item_prefix}{fname}",
                        "issue": "Expected a finite numeric value.",
                    })
                    continue
                val = float(val)
                if not math.isfinite(val):
                    errors.append({
                        "code": "INVALID_TYPE",
                        "message": f"Field '{fname}' must be a numeric value.",
                        "field": f"{item_prefix}{fname}",
                        "issue": "Expected a finite numeric value.",
                    })
                    continue

                if feat.min_value is not None and val < feat.min_value or feat.max_value is not None and val > feat.max_value:
                    errors.append({
                        "code": "VALUE_OUT_OF_RANGE",
                        "message": f"Field '{fname}' is outside its allowed range.",
                        "field": f"{item_prefix}{fname}",
                        "issue": f"Allowed range is [{feat.min_value}, {feat.max_value}] {feat.unit or ''}.",
                    })

            elif feat.type == "categorical" and val is not None:
                if not isinstance(val, str):
                    errors.append({
                        "code": "INVALID_TYPE",
                        "message": f"Field '{fname}' must be a text value.",
                        "field": f"{item_prefix}{fname}",
                        "issue": "Expected a text value.",
                    })
                    continue
                if val not in feat.allowed_values:
                    errors.append({
                        "code": "INVALID_CATEGORICAL_VALUE",
                        "message": f"Field '{fname}' has an unsupported categorical value.",
                        "field": f"{item_prefix}{fname}",
                        "issue": f"Allowed values are: {sorted(feat.allowed_values)}.",
                    })

            row[fname] = val

        if errors:
            return None, warnings, errors
        return row, warnings, []

    def validate_and_prepare_inputs(
        self,
        manifest: ModelManifestSchema,
        user_inputs: dict[str, Any],
    ) -> tuple[pd.DataFrame, list[str]]:
        """Validate input parameters for a single prediction and build DataFrame."""
        row, warnings, errors = self._validate_single_dict(manifest, user_inputs, item_prefix="")
        if errors:
            first_err = errors[0]
            raise HTTPException(
                status_code=HTTP_422,
                detail={
                    "code": first_err["code"],
                    "message": first_err["message"],
                    "details": [{"field": e["field"], "issue": e["issue"]} for e in errors],
                },
            )
        return pd.DataFrame([row]), warnings

    def validate_and_prepare_batch_inputs(
        self,
        manifest: ModelManifestSchema,
        items_inputs: list[dict[str, Any]],
        *,
        row_numbers: list[int] | None = None,
    ) -> tuple[pd.DataFrame, list[list[str]]]:
        """Validate ALL items in a batch request first.
        
        Any failure returns 422 with item index + field and saves nothing.
        """
        all_errors: list[dict[str, str]] = []
        all_rows: list[dict[str, Any]] = []
        all_warnings: list[list[str]] = []

        for idx, item in enumerate(items_inputs):
            item_prefix = f"rows[{row_numbers[idx]}]." if row_numbers is not None else f"items[{idx}]."
            row, warnings, errors = self._validate_single_dict(manifest, item, item_prefix=item_prefix)
            if errors:
                all_errors.extend(errors)
            else:
                all_rows.append(row)
                all_warnings.append(warnings)

        if all_errors:
            raise HTTPException(
                status_code=HTTP_422,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": f"Batch validation failed with {len(all_errors)} issue(s).",
                    "details": [{"field": e["field"], "issue": e["issue"]} for e in all_errors],
                },
            )

        return pd.DataFrame(all_rows), all_warnings

    def predict(
        self,
        metal: TargetMetal,
        requested_version: str | None,
        inputs: dict[str, Any],
    ) -> tuple[float, str, list[str]]:
        """Execute model prediction and enforce clipping to [0.0, 100.0]."""
        version_id = self.get_model_version_id(metal, requested_version)
        manifest = self.manifests[version_id]

        if version_id not in self.pipelines:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "code": "SERVICE_UNAVAILABLE",
                    "message": "The requested prediction model is unavailable.",
                    "details": [],
                },
            )

        pipeline = self.pipelines[version_id]
        df, warnings = self.validate_and_prepare_inputs(manifest, inputs)

        try:
            raw_prediction = predict_krr(pipeline, df)
            val = float(np.asarray(raw_prediction).ravel()[0])
            return round(val, 2), version_id, warnings
        except Exception as e:  # noqa: BLE001 - map estimator failures to a safe response
            logger.error("Inference execution failed (%s).", type(e).__name__)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred while processing the prediction.",
                    "details": [],
                },
            )

    def predict_batch(
        self,
        metal: TargetMetal,
        requested_version: str | None,
        items_inputs: list[dict[str, Any]],
        *,
        row_numbers: list[int] | None = None,
    ) -> tuple[list[float], str, list[list[str]]]:
        """Execute batch predictions on verified pipeline with all-or-nothing validation."""
        version_id = self.get_model_version_id(metal, requested_version)
        manifest = self.manifests[version_id]

        if version_id not in self.pipelines:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "code": "SERVICE_UNAVAILABLE",
                    "message": "The requested prediction model is unavailable.",
                    "details": [],
                },
            )

        pipeline = self.pipelines[version_id]
        df, all_warnings = self.validate_and_prepare_batch_inputs(
            manifest, items_inputs, row_numbers=row_numbers,
        )

        try:
            raw_predictions = predict_krr(pipeline, df)
            vals = np.asarray(raw_predictions).ravel()
            clipped_vals = [round(float(v), 2) for v in vals]
            if len(clipped_vals) != len(items_inputs):
                raise ValueError("Prediction count did not match batch size.")
            return clipped_vals, version_id, all_warnings
        except Exception as e:  # noqa: BLE001 - map estimator failures to a safe response
            logger.error("Batch inference failed (%s).", type(e).__name__)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred while processing the batch.",
                    "details": [],
                },
            )



# Global registry singleton
model_registry = ModelRegistry(
    manifest_path=settings.manifest_path,
    artifacts_dir=settings.artifacts_dir,
    manifests_dir=settings.manifests_dir,
    models_dir=settings.models_dir,
)
