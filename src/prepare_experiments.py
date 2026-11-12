"""Prepare separate Paper 01 and Paper 18 training tables from cleaned CSVs."""

import argparse
from pathlib import Path

import pandas as pd

METALS = ("Li", "Co", "Ni", "Mn")
CONDITIONS = [
    "temperature_C", "reaction_time_min", "acid_concentration_mol_L",
    "h2o2_concentration_vol_pct", "solid_to_liquid_ratio_g_L", "acid_name",
]
PAPER_01_FEED = ["inputNi", "inputMn", "inputCo"]
PAPER_18_FEED = [f"{metal} content(%)" for metal in ("Lithium", "Cobalt", "Nickel", "Manganese")]


def prepare(source: Path, *, long_form: bool) -> pd.DataFrame:
    """Preserve source row provenance and keep related feed/leachant rows together."""
    rows = pd.read_csv(source).drop_duplicates().copy()
    rows["source_row_index"] = rows.index
    feed = PAPER_18_FEED if long_form else PAPER_01_FEED
    targets = [f"recovery_{metal}_pct" for metal in METALS]
    if long_form:
        unexpected = set(rows["target_metal"].unique()) - set(METALS)
        if unexpected:
            raise ValueError(f"Unexpected Paper 18 metal labels: {unexpected}")
        # The normalized column contains zeros where the source dosage is blank.
        rows["h2o2_concentration_vol_pct"] = rows["Hydrogen peroxide concentration(v%)"]
        # Do not invent experiment matches by joining metal records.
        for metal, target in zip(METALS, targets):
            rows[target] = rows["metal_recovery_pct"].where(rows["target_metal"].eq(metal))
        rows = rows.dropna(subset=targets, how="all")
    # Group proxy for exploratory comparison, not a verified batch or study ID.
    rows["experiment_group"] = rows.groupby(
        [*feed, "canonical_smiles"], dropna=False, sort=True
    ).ngroup()
    return rows[["source_paper_id", "source_row_index", "experiment_group", *CONDITIONS, *feed, *targets]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cleaned_directory", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    if args.cleaned_directory.name != "04_Cleaned_Datasets":
        parser.error("Provide the 04_Cleaned_Datasets directory.")
    tables = {
        "paper01": prepare(args.cleaned_directory / "Paper_01_Nogueira_2026_Cleaned.csv", long_form=False),
        "paper18": prepare(args.cleaned_directory / "Paper_18_Ren_2025_Cleaned.csv", long_form=True),
    }
    args.output_directory.mkdir(parents=True, exist_ok=False)
    for name, table in tables.items():
        table.to_csv(args.output_directory / f"{name}.csv", index=False)
        print(f"{name}: {len(table)} rows, {table['experiment_group'].nunique()} proxy groups")


if __name__ == "__main__":
    main()
