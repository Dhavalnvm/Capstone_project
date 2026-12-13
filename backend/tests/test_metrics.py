import numpy as np
import pytest

from rul.evaluation.conformal import conformal_qhat
from rul.evaluation.metrics import interval_coverage, mae, nasa_score, rmse


def test_rmse_mae():
    assert rmse([0, 0], [3, 4]) == pytest.approx(np.sqrt(12.5))
    assert mae([0, 0], [3, 4]) == pytest.approx(3.5)


def test_nasa_score_is_zero_when_perfect_and_asymmetric():
    assert nasa_score([50, 60], [50, 60]) == 0.0
    late = nasa_score([100], [110])                       # predicted too long: dangerous
    early = nasa_score([100], [90])
    assert late == pytest.approx(np.exp(1.0) - 1)
    assert early == pytest.approx(np.exp(10 / 13) - 1)
    assert late > early


def test_interval_coverage():
    assert interval_coverage([1, 2, 3, 4], [0, 0, 0, 0], [2, 2, 2, 2]) == 0.5


def test_conformal_qhat_expands_a_band_that_misses():
    y, lo, hi = np.full(10, 4.0), np.zeros(10), np.ones(10)
    assert conformal_qhat(y, lo, hi, alpha=0.2) == pytest.approx(3.0)


def test_conformal_qhat_not_positive_for_wide_band_and_empty_input():
    y = np.zeros(20)
    assert conformal_qhat(y, y - 5, y + 5, 0.2) <= 0
    assert conformal_qhat(np.array([]), np.array([]), np.array([]), 0.2) == 0.0


def test_conformal_restores_coverage_on_fresh_data():
    rng = np.random.default_rng(0)
    y = rng.normal(50, 10, 4000)
    lo, hi = y.mean() - 3 + 0 * y, y.mean() + 3 + 0 * y     # deliberately too narrow
    q = conformal_qhat(y[:2000], lo[:2000], hi[:2000], 0.2)
    cov = interval_coverage(y[2000:], lo[2000:] - q, hi[2000:] + q)
    assert 0.75 <= cov <= 0.86
