"""K-nearest neighbors regressor for leaching recovery."""

from sklearn.neighbors import KNeighborsRegressor


def build_knn(n_neighbors: int = 5) -> KNeighborsRegressor:
    """Return an unfitted distance-weighted KNN regressor."""
    return KNeighborsRegressor(n_neighbors=n_neighbors, weights="distance")
