"""Compare recovery models on a candidate pool of Paper 01, Paper 18 and reagent data."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut

from src.models.krr import predict_krr
from src.models.recovery import candidates

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data/mini-project/Data_sets/04_Cleaned_Datasets"
INPUTS = {
    "Paper 01": CLEAN / "Paper_01_Nogueira_2026_Cleaned.csv",
    "Paper 18": CLEAN / "Paper_18_Ren_2025_Cleaned.csv",
    "Reagents": ROOT / "artifacts/reagent-literature-regularized-v1/prepared_observations.csv",
}
METALS = ("Li", "Co", "Ni", "Mn")
NUMERIC = [
    "temperature_C", "reaction_time_min", "acid_concentration_mol_L",
    "solid_to_liquid_ratio_g_L",
]
FEATURES = NUMERIC + ["acid_name"]


def acid_name(value: str) -> str:
    """Standardize spelling and extract the primary acid from reagent mixtures."""
    name = unicodedata.normalize("NFKC", str(value)).lower().replace("_", " ").strip()
    if "choline chloride" in name or re.search(r"\bdes\b", name):
        return "DES"
    primary = name.split("+", 1)[0].strip()
    return {
        "hcl": "hydrochloric acid", "h2so4": "sulfuric acid",
        "hno3": "nitric acid", "h3po4": "phosphoric acid",
    }.get(primary, primary)


def author_year(reference: str, *, paper18: bool) -> tuple[str, str] | None:
    """Find candidate citation links for conservative grouping."""
    author = reference.split(",", 1)[0] if paper18 else re.split(
        r"\s+et al\.|\s+and\s+|\s*&\s*|\s*\(", reference, maxsplit=1
    )[0]
    year = re.search(r"\b(?:19|20)\d{2}\b", reference)
    if not year:
        return None
    return author.strip().casefold(), year[0]


def assemble() -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Preserve source row identifiers and classify each candidate observation."""
    p01, p18, reagent = (pd.read_csv(path, encoding="utf-8-sig") for path in INPUTS.values())
    p01["record"] = p01.index
    p01["reference"] = ""
    p01["group"] = "p01-proxy:" + p01.groupby(
        ["inputNi", "inputMn", "inputCo", "canonical_smiles"], dropna=False
    ).ngroup().astype(str)
    p01 = p01.melt(
        id_vars=["record", "reference", "group", *FEATURES],
        value_vars=[f"recovery_{metal}_pct" for metal in METALS],
        var_name="metal", value_name="target_pct",
    )
    p01["metal"] = p01["metal"].str.split("_").str[1]

    p18["record"] = p18.index
    # The spreadsheet lists citations at the beginning of row blocks.
    p18["reference"] = p18["References"].ffill()
    if p18["reference"].isna().any():
        raise ValueError("Paper 18 starts with rows outside a citation block")
    paper18_ids = {ref: f"p18-citation:{i}" for i, ref in enumerate(p18.reference.unique(), 1)}
    p18["group"] = p18["reference"].map(paper18_ids)
    p18 = p18.rename(columns={"target_metal": "metal", "metal_recovery_pct": "target_pct"})

    reagent = reagent.rename(columns={
        "record_id": "record", "reported_efficiency_pct": "target_pct",
        "reagent_system": "acid_name",
    })
    reagent["group"] = "reagent:" + reagent["study_group"].astype(str)
    links = []
    for group, records in reagent.groupby("group"):
        keys = {author_year(ref, paper18=False) for ref in records.reference.dropna()}
        matches = [
            (ref, label) for ref, label in paper18_ids.items()
            if author_year(ref, paper18=True) in keys - {None}
        ]
        if len(matches) == 1:
            reference, label = matches[0]
            reagent.loc[records.index, "group"] = label
            links.append({"reagent_group": group, "paper18_reference": reference})

    columns = ["record", "reference", "group", "metal", "target_pct", *FEATURES]
    data = pd.concat([
        frame[columns].assign(source=source)
        for source, frame in zip(INPUTS, (p01, p18, reagent))
    ], ignore_index=True)
    data["acid_as_reported"] = data["acid_name"]
    data["acid_name"] = data["acid_name"].map(acid_name, na_action="ignore")
    data[NUMERIC] = data[NUMERIC].apply(pd.to_numeric, errors="coerce").replace(
        [np.inf, -np.inf], np.nan
    )
    data["target_pct"] = pd.to_numeric(data["target_pct"], errors="coerce")
    data["eligibility"] = np.select(
        [~data["metal"].isin(METALS), ~data["target_pct"].between(0, 100),
         data[FEATURES].isna().all(axis=1)],
        ["unsupported metal", "missing or invalid measured recovery", "no model inputs"],
        default="eligible",
    )
    return data, links


def scores(predictions: pd.DataFrame) -> pd.Series:
    error = (predictions["measured_pct"] - predictions["predicted_pct"]).abs()
    return pd.Series({
        "n": len(error), "mae_pp": error.mean(), "within_10_count": int((error <= 10).sum()),
        "within_10_pct": 100 * (error <= 10).mean(),
    })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--match-reagent-acids", action="store_true",
        help="Keep only acid identities with eligible measurements in a paper and the reagent data.",
    )
    parser.add_argument(
        "--leave-one-group-out", action="store_true",
        help="Evaluate each available source group in its own fold.",
    )
    parser.add_argument(
        "--exclude-observations", type=Path,
        help="CSV audit listing source, record, metal and removal_reason for excluded observations.",
    )
    parser.add_argument(
        "--reserve-largest-group", action="store_true",
        help="Reserve the largest eligible group as a separate evaluation set.",
    )
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    (out / "models").mkdir()

    audit, links = assemble()
    matched_acids = None
    if args.match_reagent_acids:
        eligible = audit["eligibility"].eq("eligible")
        reagent = audit["source"].eq("Reagents")
        reagent_acids = set(audit.loc[eligible & reagent, "acid_name"].dropna())
        paper_acids = set(audit.loc[eligible & ~reagent, "acid_name"].dropna())
        matched_acids = sorted(reagent_acids & paper_acids)
        audit.loc[eligible & ~audit["acid_name"].isin(matched_acids), "eligibility"] = (
            "acid identity absent from either the reagent data or both papers"
        )
    if args.exclude_observations is not None:
        keys = ["source", "record", "metal"]
        exclusions = pd.read_csv(args.exclude_observations, dtype={key: str for key in keys})
        if exclusions["removal_reason"].isna().any() or exclusions.duplicated(keys).any():
            raise ValueError("Exclusions must have unique observation keys and a reason.")
        reasons = exclusions.set_index(keys)["removal_reason"]
        row_keys = pd.MultiIndex.from_frame(audit[keys].astype(str))
        matched = row_keys.isin(reasons.index)
        if matched.sum() != len(exclusions) or not audit.loc[matched, "eligibility"].eq("eligible").all():
            raise ValueError("Every exclusion must match exactly one eligible observation.")
        audit.loc[matched, "eligibility"] = reasons.reindex(row_keys[matched]).to_numpy()
    reserved_group = None
    reserved = audit.iloc[:0].copy()
    if args.reserve_largest_group:
        eligible = audit["eligibility"].eq("eligible")
        group_sizes = audit.loc[eligible].groupby("group").size()
        reserved_group = group_sizes.idxmax()
        reserved_rows = eligible & audit["group"].eq(reserved_group)
        audit.loc[reserved_rows, "eligibility"] = "reserved for separate evaluation"
        reserved = audit.loc[reserved_rows].copy()
        reserved.to_csv(out / "reserved_group.csv", index=False)
    audit.to_csv(out / "row_eligibility.csv", index=False)
    data = audit.loc[audit["eligibility"].eq("eligible")].reset_index(drop=True)
    data.to_csv(out / "combined_training.csv", index=False)
    data.groupby(["source", "metal"]).size().rename("observations").to_csv(out / "counts.csv")
    if matched_acids is not None:
        data.groupby(["acid_name", "source", "metal"]).size().rename("observations").to_csv(
            out / "counts_by_acid.csv"
        )
    pd.DataFrame(links, columns=["reagent_group", "paper18_reference"]).to_csv(
        out / "citation_group_links.csv", index=False
    )

    templates = candidates(NUMERIC, ["acid_name"], seed=42)
    templates["random_forest"].set_params(model__regressor__n_jobs=4)
    templates["ann"].set_params(
        model__regressor__hidden_layer_sizes=(8,), model__regressor__alpha=1.0,
        model__regressor__max_iter=1500, model__regressor__solver="lbfgs",
    )
    sample_record = data.loc[
        data["source"].eq("Paper 01") & data["reaction_time_min"].gt(0), "record"
    ].iloc[0]
    sample = data.loc[
        data["source"].eq("Paper 01") & data["record"].eq(sample_record), ["metal", *FEATURES]
    ].reset_index(drop=True)
    sample.to_csv(out / "sample_prediction_input.csv", index=False)
    sample_predictions = sample.copy()
    results = []
    splitter = LeaveOneGroupOut() if args.leave_one_group_out else GroupKFold(n_splits=5)
    for fold, (train_rows, held_rows) in enumerate(
        splitter.split(data, groups=data["group"]), 1
    ):
        train, held = data.iloc[train_rows], data.iloc[held_rows]
        print(f"Evaluating fold {fold}: {len(held)} held-out observations", flush=True)
        for metal in METALS:
            tr, te = train[train["metal"].eq(metal)], held[held["metal"].eq(metal)]
            if te.empty:
                continue
            labels = te[["source", "record", "metal", "group", "target_pct"]].rename(
                columns={"target_pct": "measured_pct"}
            )
            results.append(labels.assign(
                fold=fold, model="median_baseline", predicted_pct=tr["target_pct"].median()
            ))
            for name, template in templates.items():
                model = clone(template).fit(tr[FEATURES], tr["target_pct"])
                results.append(labels.assign(
                    fold=fold, model=name, predicted_pct=predict_krr(model, te[FEATURES])
                ))

    predictions = pd.concat(results, ignore_index=True)
    predictions.to_csv(out / "held_out_predictions.csv", index=False)
    for filename, groups in [
        ("metrics.csv", ["model"]), ("metrics_by_metal.csv", ["model", "metal"]),
        ("metrics_by_source.csv", ["model", "source"]),
    ]:
        predictions.groupby(groups).apply(scores, include_groups=False).to_csv(out / filename)

    print("Fitting final models on the combined dataset", flush=True)
    reserved_predictions = []
    for name, template in templates.items():
        directory = out / "models" / name
        directory.mkdir()
        for metal in METALS:
            rows = data[data["metal"].eq(metal)]
            model = clone(template).fit(rows[FEATURES], rows["target_pct"])
            joblib.dump(model, directory / f"{metal}.joblib", compress=3)
            example = sample["metal"].eq(metal)
            sample_predictions.loc[example, name] = predict_krr(model, sample.loc[example, FEATURES])
            held = reserved.loc[reserved["metal"].eq(metal)]
            if not held.empty:
                labels = held[["source", "record", "metal", "group", "target_pct"]].rename(
                    columns={"target_pct": "measured_pct"}
                )
                reserved_predictions.append(labels.assign(
                    model=name, predicted_pct=predict_krr(model, held[FEATURES])
                ))
                if name == "random_forest":
                    reserved_predictions.append(labels.assign(
                        model="median_baseline", predicted_pct=rows["target_pct"].median()
                    ))
    sample_predictions.to_csv(out / "sample_predictions.csv", index=False)
    if reserved_predictions:
        reserved_scores = pd.concat(reserved_predictions, ignore_index=True)
        reserved_scores.to_csv(out / "reserved_group_predictions.csv", index=False)
        reserved_scores.groupby(["model", "metal"]).apply(scores, include_groups=False).to_csv(
            out / "reserved_group_metrics_by_metal.csv"
        )
        reserved_scores.groupby("model").apply(scores, include_groups=False).to_csv(
            out / "reserved_group_metrics.csv"
        )

    manifest = {
        "inputs": {name: {
            "path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        } for name, path in INPUTS.items()},
        "features": FEATURES,
        "reagent_acid_matching": matched_acids,
        "reserved_group": reserved_group,
        "held_out": (
            ("Leave one group out." if args.leave_one_group_out else "Five grouped folds.")
            + " Folds are shared across metals. Paper 01 uses feed-composition and acid proxies."
            + " Paper 18 uses inferred citation blocks. Unique reagent author-year matches"
            + " to Paper 18 are grouped together as a precaution."
        ),
        "exclusion_audit_sha256": (
            hashlib.sha256(args.exclude_observations.read_bytes()).hexdigest()
            if args.exclude_observations is not None else None
        ),
        "limits": "Paper 01 row-level sources are missing, so cross-source overlap can remain. The original studies' target definitions and the inferred Paper 18 citation boundaries require further verification.",
        "excluded_inputs": "Peroxide dose uses different reported bases. Feed composition, reductant details and physical descriptors lack a common representation. Identifiers and measured recoveries are excluded from predictors.",
        "sample": "Observed Paper 01 inputs used for a format demonstration. The example is included in the final fit.",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
