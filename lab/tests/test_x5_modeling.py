import numpy as np
import pytest
from sklift.metrics import uplift_at_k

from uplift_lab.x5_modeling import (
    X5_BUDGETS,
    _profit,
    _uplift_at_budget,
)


def test_uplift_at_budget_supports_every_registered_budget():
    rng = np.random.default_rng(0)
    treatment = rng.integers(0, 2, 2000)
    y = (rng.random(2000) < 0.6 + 0.03 * treatment).astype(int)
    score = rng.random(2000)
    for budget in X5_BUDGETS:
        value = _uplift_at_budget(y, treatment, score, budget)
        if budget < 1.0:
            expected = uplift_at_k(y, score, treatment, strategy="overall", k=budget)
        else:
            expected = y[treatment == 1].mean() - y[treatment == 0].mean()
        assert value == pytest.approx(expected)


@pytest.mark.parametrize(
    ("treatment", "outcome", "expected"),
    [
        (np.array([1, 1]), np.array([1, 0]), np.nan),
        (np.array([0, 0]), np.array([1, 0]), np.nan),
        (np.array([1, 0]), np.array([1, 0]), 17.9),
    ],
)
def test_profit_is_nan_when_selected_group_lacks_one_arm(treatment, outcome, expected):
    selected = np.ones(2, dtype=bool)
    value = _profit(selected, treatment, outcome, 0.05, 1.0)
    if np.isnan(expected):
        assert np.isnan(value)
    else:
        assert value == pytest.approx(expected)
