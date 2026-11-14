"""Predict recovery from operating parameters using a trusted saved model."""

import argparse
import sys
from pathlib import Path

import pandas as pd

from .models.krr import load_krr, predict_krr


def main() -> None:
    """Read a feature CSV and write recovery percentages to standard output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    model = load_krr(args.model)
    rows = pd.read_csv(args.csv)
    missing = set(model.feature_names_in_) - set(rows.columns)
    if missing:
        parser.error(f"Missing model inputs: {sorted(missing)}")
    model_inputs = rows.loc[:, list(model.feature_names_in_)]
    pd.DataFrame({"predicted_recovery_pct": predict_krr(model, model_inputs)}).to_csv(
        sys.stdout, index=False
    )


if __name__ == "__main__":
    main()
