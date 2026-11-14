"""Create the five candidate pipelines with consistent preprocessing."""

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from ..prepare_experiments import CONDITIONS
from .ann import build_ann
from .gradient_boosting import build_gradient_boosting
from .krr import build_krr_pipeline
from .random_forest import build_random_forest
from .svr import build_svr


def candidates(
    numeric: list[str], categorical: list[str], seed: int
) -> dict[str, Pipeline]:
    """Return independent, unfitted estimators using the same feature contract."""
    estimators = {
        "random_forest": build_random_forest(seed),
        "gradient_boosting": build_gradient_boosting(seed),
        "ann": build_ann(seed),
        "svr": build_svr(),
    }
    pipelines = {"krr": build_krr_pipeline(numeric, categorical)}
    for name, estimator in estimators.items():
        pipeline = build_krr_pipeline(numeric, categorical)
        pipeline.set_params(model__regressor=estimator)
        pipelines[name] = pipeline
    return pipelines


PAPER_18_DOSES = ["acid_mol_per_g_solids", "peroxide_vol_pct_L_per_g_solids"]


def paper18_dose_features(rows: pd.DataFrame, *, acetic_only: bool) -> pd.DataFrame:
    """Log-scale operating conditions and add reagent doses relative to solids."""
    if acetic_only and not rows.acid_name.eq("Acetic_acid").all():
        raise ValueError("This model requires acid_name=Acetic_acid.")
    process = CONDITIONS[:-1]
    if (rows[process] < 0).any().any() or rows[process[-1]].le(0).any():
        raise ValueError("Dose features require nonnegative conditions and positive solids loading.")
    solids = rows[process[-1]]
    transformed = rows.copy()
    transformed[PAPER_18_DOSES[0]] = np.log1p(100 * rows["acid_concentration_mol_L"] / solids)
    transformed[PAPER_18_DOSES[1]] = np.log1p(100 * rows["h2o2_concentration_vol_pct"] / solids)
    transformed[process] = np.log1p(rows[process])
    return transformed
