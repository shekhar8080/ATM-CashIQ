import pytest
from src.forecasting.baseline_metrics import calculate_metrics


def test_perfect():
    assert calculate_metrics([100, 200], [100, 200]) == dict(mae=0, rmse=0, wape=0, bias_pct=0)


def test_metrics():
    m = calculate_metrics([100, 200], [120, 180])
    assert m['mae'] == 20
    assert m['rmse'] == 20
    assert m['wape'] == pytest.approx(100 * 40 / 300)
    assert m['bias_pct'] == 0


def test_positive_bias():
    assert calculate_metrics([100], [120])['bias_pct'] == 20


def test_negative_bias():
    assert calculate_metrics([100], [80])['bias_pct'] == -20


def test_zero_actual():
    assert calculate_metrics([0], [10])['wape'] is None


@pytest.mark.parametrize('a,p', [([], []), ([1], [1, 2]), ([float('nan')], [1]), ([1], [-1])])
def test_invalid(a, p):
    with pytest.raises(ValueError):
        calculate_metrics(a, p)
