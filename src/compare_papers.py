"""Stage both papers in one comparison CSV and trace saved error slices."""

import argparse
import hashlib
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, default=Path("data/exploratory-v1"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    parser.add_argument("--cleaned", type=Path, default=Path("data/mini-project/Data_sets/04_Cleaned_Datasets"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    paper01 = pd.read_csv(args.prepared / "paper01.csv")
    paper18 = pd.read_csv(args.prepared / "paper18.csv")
    source18 = pd.read_csv(args.cleaned / "Paper_18_Ren_2025_Cleaned.csv")
    for column in ["target_metal", "Groups", "References"]:
        paper18[f"paper18_{column}"] = paper18["source_row_index"].map(source18[column])
    combined = pd.concat([paper01, paper18], ignore_index=True)
    combined["proxy_group_key"] = (
        combined["source_paper_id"] + ":" + combined["experiment_group"].astype(str)
    )
    if combined.duplicated(["source_paper_id", "source_row_index"]).any():
        raise ValueError("Paper and source row identifiers must uniquely identify records.")
    args.out.mkdir(parents=True)
    combined.to_csv(args.out / "combined_comparison.csv", index=False)

    for paper, frame, model, metal, acid in [
        ("paper01", paper01, "random_forest", "Li", "Acetic_acid"),
        ("paper18", paper18, "svr", "Ni", "Ascorbic_acid"),
        ("paper18", paper18, "svr", "Mn", "Ascorbic_acid"),
    ]:
        run = args.artifacts / f"{paper}-exploratory-v1"
        manifest = pd.read_json(run / "run.json", typ="series")
        digest = hashlib.sha256((args.prepared / f"{paper}.csv").read_bytes()).hexdigest()
        if digest != manifest["dataset_sha256"]:
            raise ValueError(f"{paper} prepared CSV does not match the saved run.")
        predictions = pd.read_csv(run / model / metal / "predictions.csv")
        rows = frame.join(predictions.set_index("input_row_index"), how="left")
        rows = rows.loc[rows["acid_name"].eq(acid)].copy()
        rows["saved_split"] = "training"
        rows.loc[rows.index.isin(manifest["heldout_rows"]), "saved_split"] = "held_out"
        rows = rows.dropna(subset=[f"recovery_{metal}_pct"])
        rows.to_csv(args.out / f"{paper}_{metal}_{acid.lower()}_audit.csv", index=False)


if __name__ == "__main__":
    main()
