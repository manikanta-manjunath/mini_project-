"""Unit tests for leakage and split-overlap verification helpers."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from src.verify_data import (
    feature_contract_violations,
    identical_feature_overlap,
    logo_fold_audit,
    preprocessing_fit_evidence,
    validate_split_indices,
)


def sample_frame() -> pd.DataFrame:
    rows = 24
    groups = np.repeat(["g1", "g2", "g3", "g4"], 6)
    return pd.DataFrame({
        "temperature_C": np.linspace(25, 95, rows),
        "reaction_time_min": np.arange(rows, dtype=float) * 10,
        "acid_concentration_mol_L": np.tile([0.5, 1.0, 2.0, 3.0, 4.0, 5.0], 4),
        "h2o2_concentration_vol_pct": np.tile([0.0, 1.0, 2.0], 8),
        "solid_to_liquid_ratio_g_L": np.tile([10.0, 20.0, 40.0, 80.0], 6),
        "acid_name": np.tile(["Acetic_acid", "Citric_acid"], 12),
        "experiment_group": groups,
        "recovery_Li_pct": np.linspace(20, 98, rows),
    })


def test_feature_contract_rejects_targets_and_identifiers() -> None:
    violations = feature_contract_violations([
        "temperature_C", "acid_name", "recovery_Li_pct", "experiment_group", "source_row_index",
    ])
    assert violations == ["experiment_group", "recovery_Li_pct", "source_row_index"]


def test_group_split_has_zero_row_and_group_overlap() -> None:
    frame = sample_frame()
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_rows, test_rows = next(splitter.split(frame, groups=frame["experiment_group"]))
    audit = validate_split_indices(frame, "experiment_group", train_rows, test_rows)
    assert audit["row_overlap"] == 0
    assert audit["group_overlap"] == 0
    assert audit["train_rows"] + audit["test_rows"] == len(frame)


def test_leave_one_group_out_holds_every_group_once() -> None:
    frame = sample_frame()
    audit = logo_fold_audit(frame, "experiment_group")
    assert audit["group_overlap"] == 0
    assert audit["unique_groups"] == 4
    assert audit["folds"] == 4
    assert audit["held_once"] is True


def test_identical_feature_overlap_is_reported() -> None:
    features = ["temperature_C", "acid_name"]
    train = pd.DataFrame({"temperature_C": [40.0, 60.0], "acid_name": ["HCl", "H2SO4"]})
    test = pd.DataFrame({"temperature_C": [40.0, 80.0], "acid_name": ["HCl", "HNO3"]})
    audit = identical_feature_overlap(train, test, features)
    assert audit == {"heldout_rows": 2, "identical_feature_rows": 1}


def test_scaler_uses_training_fold_not_full_data() -> None:
    frame = sample_frame()
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_rows, _ = next(splitter.split(frame, groups=frame["experiment_group"]))
    evidence, _ = preprocessing_fit_evidence(
        frame,
        train_rows,
        "recovery_Li_pct",
        [
            "temperature_C",
            "reaction_time_min",
            "acid_concentration_mol_L",
            "h2o2_concentration_vol_pct",
            "solid_to_liquid_ratio_g_L",
        ],
        ["acid_name"],
        42,
    )
    assert evidence["scaler_mean_matches_train"] is True
    assert evidence["scaler_differs_from_full"] is True
    assert evidence["scaled_train_max_abs_mean"] < 1e-10
    assert evidence["scaled_train_max_abs_std_error"] < 1e-10
    assert abs(evidence["scaled_target_mean"]) < 1e-10
    assert abs(evidence["scaled_target_std"] - 1) < 1e-10
