"""Create a non-imputed, Paper 01-only feature review pack without changing source rows."""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/mini-project/Data_sets/04_Cleaned_Datasets/Paper_01_Nogueira_2026_Cleaned.csv"
OUT = ROOT / "data/paper01-teacher-review-v1"

CORE_INPUTS = [
    "temperature_C", "reaction_time_min", "acid_concentration_mol_L",
    "h2o2_concentration_vol_pct", "solid_to_liquid_ratio_g_L",
    "battery_chemistry", "leachant_category", "acid_name",
]
TARGETS = ["recovery_Li_pct", "recovery_Co_pct", "recovery_Ni_pct", "recovery_Mn_pct"]
OPTIONAL_FIELDS = [
    "inputNi", "inputMn", "inputCo", "pKa1", "pKa2", "pKa3", "SMILES",
    "nProtons", "acidC", "canonical_smiles", "sLi", "sNi", "sMn", "sCo",
]
TARGET_ALIASES = ["xLi", "xCo", "xNi", "xMn"]
ALIASES = {
    "temp": "temperature_C", "temperature_K": "temperature_C",
    "acidC": "acid_concentration_mol_L", "H2O2_conc": "h2o2_concentration_vol_pct",
    "solidToLiquid": "solid_to_liquid_ratio_g_L", "time": "reaction_time_min",
}


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)

    df = pd.read_csv(SOURCE, encoding="utf-8-sig", low_memory=False)
    required = set(CORE_INPUTS + TARGETS + OPTIONAL_FIELDS + TARGET_ALIASES + list(ALIASES)) | {"source_paper_id", "doi"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Paper 01 source is missing expected columns: {sorted(missing)}")

    root = OUT
    source_dir = root / "source_unchanged"
    candidate_dir = root / "model_candidate_for_teacher_review"
    review_dir = root / "separate_fields_for_teacher_review"
    for directory in (source_dir, candidate_dir, review_dir):
        directory.mkdir(parents=True, exist_ok=False)

    source_copy = source_dir / SOURCE.name
    shutil.copy2(SOURCE, source_copy)
    indexed = df.copy()
    indexed.insert(0, "source_row_index", np.arange(len(indexed), dtype=int))
    candidate = indexed[["source_row_index", *CORE_INPUTS, *TARGETS]].copy()
    candidate.to_csv(candidate_dir / "paper01_core_inputs_and_targets.csv", index=False)

    optional = indexed[["source_row_index", *OPTIONAL_FIELDS]].copy()
    optional.to_csv(review_dir / "optional_feed_acid_and_state_fields.csv", index=False)
    aliases = indexed[["source_row_index", *TARGETS, *TARGET_ALIASES]].copy()
    aliases.to_csv(review_dir / "recovery_target_aliases_check.csv", index=False)
    trace = indexed[["source_row_index", "source_paper_id", "doi"]].copy()
    trace.to_csv(review_dir / "traceability_not_model_features.csv", index=False)
    duplicate_aliases = indexed[["source_row_index", *ALIASES]].copy()
    duplicate_aliases.to_csv(review_dir / "duplicate_unit_aliases_not_model_features.csv", index=False)

    group_path = ROOT / "data/exploratory-v1/paper01.csv"
    if group_path.is_file():
        old = pd.read_csv(group_path, encoding="utf-8-sig", low_memory=False)
        if {"source_row_index", "experiment_group"}.issubset(old.columns):
            proxy = old[["source_row_index", "experiment_group"]].copy()
            proxy["group_status"] = "unverified proxy; do not treat as experiment or batch ID"
            proxy = indexed[["source_row_index"]].merge(proxy, on="source_row_index", how="left", validate="one_to_one")
            proxy.to_csv(review_dir / "unverified_group_proxy_for_teacher_review.csv", index=False)

    rows = []
    for col in df.columns:
        if col in CORE_INPUTS:
            role, decision, reason = "pre-leach candidate predictor", "include in review candidate", "Operating condition or categorical leachant/feed descriptor available before the recovery outcome. Teacher must confirm units and availability at prediction time."
        elif col in TARGETS:
            role, decision, reason = "prediction target", "keep as target only", "Measured recovery percentage; never use as an input feature."
        elif col in TARGET_ALIASES:
            role, decision, reason = "possible target alias", "exclude from predictors; verify mapping", "Values appear to be 0–1 aliases of recovery targets; verify exact relation and units before any use."
        elif col in ALIASES:
            role, decision, reason = "duplicate/unit alias", "exclude from candidate predictors", f"Alias of canonical field {ALIASES[col]}; retaining both may double-count the same measurement."
        elif col in {"source_paper_id", "doi"}:
            role, decision, reason = "provenance", "traceability only", "Keep for auditing; do not use as a predictor."
        elif col in OPTIONAL_FIELDS:
            role, decision, reason = "optional physical/chemical/feed/state field", "separate for teacher decision", "Meaning, timing, redundancy, and whether available before leaching need confirmation; excluded from the core candidate until reviewed."
        else:
            role, decision, reason = "unclassified source field", "teacher review", "Not automatically included in model inputs."
        rows.append({"column": col, "role": role, "decision": decision, "review_note": reason,
                     "missing_count": int(df[col].isna().sum()), "source_dtype": str(df[col].dtype)})
    pd.DataFrame(rows).to_csv(review_dir / "column_decisions_for_teacher.csv", index=False)

    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    readme = f"""# Paper 01 teacher review pack

## What is in this folder

- `source_unchanged/` contains an exact copy of the supplied cleaned Paper 01 CSV. SHA-256: `{source_hash}`.
- `model_candidate_for_teacher_review/paper01_core_inputs_and_targets.csv` keeps every source row, missing value, and duplicate. It contains candidate pre-leach operating inputs, categorical descriptors, and four recovery targets. It has **not** been imputed, normalized, filtered, deduplicated, split, or trained.
- `separate_fields_for_teacher_review/` stores optional feed/chemistry/state fields, target aliases, duplicate unit aliases, provenance, column decisions, and the earlier group proxy for review. The group proxy is not a verified experiment or batch identifier.

## Counts

- Source rows preserved in both source copy and candidate table: {len(df)}
- Exact duplicate rows are retained as supplied; none were removed in this pack.
- Targets: Li, Co, Ni, and Mn recovery in percent.
- Paper 18 and reagent records are not included.

## Important feature boundary

Temperature, time, acid concentration, peroxide dose, solid-to-liquid ratio, acid/leachant identity, and battery chemistry are proposed candidate inputs because they describe the leaching setup. The fields in the optional review file are not silently discarded: some may be useful pre-leach predictors, while others may be redundant or represent a post-leach state. In particular, `xLi/xCo/xNi/xMn` appear to duplicate recovery on a 0–1 scale, and `sLi/sCo/sNi/sMn` require the teacher to define their meaning before use. Do not use target aliases or post-leach measurements as predictors.

## Accuracy

No rows were selected to obtain a desired score. The 80% goal must be measured only after the teacher confirms the feature definitions and supplies a defensible experiment/batch grouping. A model score cannot be guaranteed by rearranging the data.
"""
    (root / "README.md").write_text(readme, encoding="utf-8")
    print(f"Created Paper 01 review pack at {root} ({len(df)} source rows preserved).")


if __name__ == "__main__":
    main()
