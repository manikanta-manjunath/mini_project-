"""Gradient boosting regressor for leaching recovery."""

from sklearn.ensemble import GradientBoostingRegressor


def build_gradient_boosting(seed: int = 42) -> GradientBoostingRegressor:
    """Return an unfitted gradient boosting regressor."""
    return GradientBoostingRegressor(random_state=seed)
