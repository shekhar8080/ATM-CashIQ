import numpy as np


def calculate_metrics(actual, predicted):
    y = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    if y.ndim != 1 or y.shape != p.shape or not y.size:
        raise ValueError('Expected matching nonempty vectors')
    if not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError('Nonfinite values')
    if (y < 0).any() or (p < 0).any():
        raise ValueError('Negative cash demand')
    error = p - y
    total = y.sum()
    return {
        'mae': float(np.abs(error).mean()),
        'rmse': float(np.sqrt(np.mean(error ** 2))),
        'wape': float(100 * np.abs(error).sum() / total) if total else None,
        'bias_pct': float(100 * error.sum() / total) if total else None,
    }
