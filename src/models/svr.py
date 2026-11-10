"""Support vector regression for continuous leaching recovery."""

from sklearn.svm import SVR


def build_svr() -> SVR:
    """Return an unfitted support vector regressor with an RBF kernel."""
    return SVR(kernel="rbf", C=10.0, epsilon=0.1)
