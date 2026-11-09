"""Create the four candidate pipelines with consistent preprocessing."""

from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.svm import SVR

from .krr import build_krr_pipeline


def candidates(numeric: list[str], categorical: list[str], seed: int) -> dict[str, Pipeline]:
    """Return independent, unfitted estimators using the same feature contract."""
    estimators = {
        "random_forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=2, random_state=seed, n_jobs=-1
        ),
        "ann": MLPRegressor(
            hidden_layer_sizes=(64, 32), max_iter=1000, random_state=seed
        ),
        "svr": SVR(kernel="rbf", C=10.0, epsilon=0.1),
    }
    pipelines = {"krr": build_krr_pipeline(numeric, categorical)}
    for name, estimator in estimators.items():
        pipeline = build_krr_pipeline(numeric, categorical)
        pipeline.set_params(model__regressor=estimator)
        pipelines[name] = pipeline
    return pipelines
