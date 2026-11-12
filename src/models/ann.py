"""Artificial neural network regressor for leaching recovery."""

from sklearn.neural_network import MLPRegressor


def build_ann(seed: int = 42) -> MLPRegressor:
    """Return an unfitted multilayer perceptron regressor."""
    return MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=1000, random_state=seed)
