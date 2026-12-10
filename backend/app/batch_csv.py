"""Read the leaching conditions CSV shared by the default metal models."""

import csv
import io
from collections.abc import Iterable
from typing import Any

from fastapi import HTTPException

from .schemas import MAX_BATCH_ITEMS, FeatureMetadata, ModelManifestSchema


def csv_features(manifests: Iterable[ModelManifestSchema]) -> dict[str, FeatureMetadata]:
    """Collect the columns needed across the models in manifest order."""
    features: dict[str, FeatureMetadata] = {}
    for manifest in manifests:
        for feature in manifest.features:
            previous = features.setdefault(feature.name, feature)
            if (previous.type, previous.unit) != (feature.type, feature.unit):
                raise HTTPException(
                    status_code=503,
                    detail={
                        "code": "SERVICE_UNAVAILABLE",
                        "message": "The configured models require incompatible CSV column types or units.",
                        "details": [],
                    },
                )
            if feature.required and not previous.required:
                features[feature.name] = feature
    return features


def invalid_csv(field: str, issue: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={
            "code": "VALIDATION_ERROR",
            "message": "Check the leaching conditions CSV.",
            "details": [{"field": field, "issue": issue}],
        },
    )


def read_leaching_csv(
    content: bytes, features: dict[str, FeatureMetadata],
) -> list[tuple[int, dict[str, Any]]]:
    """Read typed inputs and preserve their line numbers for results and errors."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise invalid_csv("file", "Save the CSV with UTF-8 encoding.") from None

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    line_number = 1
    rows = []
    try:
        columns = [column.strip() for column in next(reader, [])]
        if not columns or "" in columns:
            raise invalid_csv("file", "The first line must contain the CSV column names.")

        column_names: set[str] = set()
        for column in columns:
            if column not in features:
                raise invalid_csv(column, "Column is not used by the configured models.")
            if column in column_names:
                raise invalid_csv(column, "Column appears more than once.")
            column_names.add(column)

        for feature in features.values():
            if feature.required and feature.name not in column_names:
                raise invalid_csv(feature.name, "Required column is missing.")

        while True:
            line_number = reader.line_num + 1
            cells = next(reader, None)
            if cells is None:
                break
            if not any(cell.strip() for cell in cells):
                continue
            if len(cells) != len(columns):
                raise invalid_csv(f"rows[{line_number}]", f"Expected {len(columns)} columns.")
            if len(rows) == MAX_BATCH_ITEMS:
                raise invalid_csv("file", f"Upload at most {MAX_BATCH_ITEMS} data rows at a time.")

            inputs = {}
            for name, cell in zip(columns, cells):
                value = cell.strip()
                feature = features[name]
                field = f"rows[{line_number}].{name}"
                if not value:
                    if feature.required:
                        raise invalid_csv(field, "Enter a value for this required column.")
                    continue
                if feature.type == "numeric":
                    try:
                        inputs[name] = float(value)
                    except ValueError:
                        raise invalid_csv(field, "Expected a finite numeric value.") from None
                else:
                    inputs[name] = value
            rows.append((line_number, inputs))
    except csv.Error:
        raise invalid_csv(f"rows[{line_number}]", "Invalid CSV quoting or field length.") from None

    if not rows:
        raise invalid_csv("file", "Add at least one data row below the column names.")
    return rows
