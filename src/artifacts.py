"""Export a fitted model and its held-out results."""

from pathlib import Path

import joblib
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from numpy.typing import NDArray
from sklearn.pipeline import Pipeline


def export_model(
    directory: Path,
    algorithm: str,
    metal: str,
    pipeline: Pipeline,
    measured: pd.Series,
    predicted: NDArray,
) -> None:
    """Write a pipeline, predictions, and two PNG diagnostics for one metal."""
    directory.mkdir(parents=True)
    residual = measured.to_numpy() - predicted
    joblib.dump(pipeline, directory / "model.joblib")
    pd.DataFrame({
        "input_row_index": measured.index,
        "measured_recovery_pct": measured.to_numpy(),
        "predicted_recovery_pct": predicted,
        "residual_pp": residual,
    }).to_csv(directory / "predictions.csv", index=False)

    figure = Figure(figsize=(6, 5), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots()
    axes.scatter(measured, predicted, alpha=0.6)
    axes.plot([0, 100], [0, 100], linestyle="--", color="gray")
    axes.set(
        title=f"{algorithm} / {metal}",
        xlabel="Measured recovery (%)", ylabel="Predicted recovery (%)",
        xlim=(0, 100), ylim=(0, 100), aspect="equal",
    )
    figure.savefig(directory / "actual_vs_predicted.png", dpi=150)

    axes.clear()
    axes.scatter(predicted, residual, alpha=0.6)
    axes.axhline(0, linestyle="--", color="gray")
    axes.set(
        title=f"{algorithm} / {metal}",
        xlabel="Predicted recovery (%)", ylabel="Measured minus predicted (percentage points)",
        xlim=(0, 100),
    )
    figure.savefig(directory / "residuals.png", dpi=150)
