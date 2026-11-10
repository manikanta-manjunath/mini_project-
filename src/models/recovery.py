"""Create the five candidate pipelines with consistent preprocessing."""

from sklearn.pipeline import Pipeline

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
