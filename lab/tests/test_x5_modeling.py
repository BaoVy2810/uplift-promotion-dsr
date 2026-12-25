import numpy as np
import pytest
from sklift.metrics import uplift_at_k

from uplift_lab.x5_modeling import X5_BUDGETS, _uplift_at_budget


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
