"""Random Forest regressor for leaching recovery."""

from sklearn.ensemble import RandomForestRegressor


def build_random_forest(seed: int = 42) -> RandomForestRegressor:
    """Return an unfitted Random Forest regressor."""
    return RandomForestRegressor(
        n_estimators=300, min_samples_leaf=2, random_state=seed, n_jobs=-1
    )
