import numpy as np

from rul.evaluation.metrics import rmse


def tune_weight(med_cnn: np.ndarray, med_lstm: np.ndarray, y: np.ndarray) -> float:
    """Weight on the CNN that minimises RMSE on held-out validation engines."""
    grid = np.linspace(0, 1, 21)
    return float(min(grid, key=lambda w: rmse(y, w * med_cnn + (1 - w) * med_lstm)))


def blend(parts: dict[str, np.ndarray], weights: dict[str, float]) -> np.ndarray:
    return sum(weights[k] * parts[k] for k in weights)