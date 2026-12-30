import numpy as np
import pandas as pd
import pytest

from uplift_lab.x5_modeling import UPLIFT_LEARNERS, _choose, _policy_masks, _profit
from uplift_lab.x5_posthoc import (
    _bootstrap_counts,
    _bootstrap_profit,
    check_against_official,
    compare_policies,
)


def _data(n=400, seed=0):
    rng = np.random.default_rng(seed)
    treatment = rng.integers(0, 2, n).astype(np.int8)
    outcome = rng.integers(0, 2, n).astype(np.int8)
    scores = {name: rng.normal(0, 0.1, n) for name in UPLIFT_LEARNERS}
    scores["random"] = rng.random(n)
    scores["response_baseline"] = rng.random(n)
    return treatment, outcome, scores


def test_bootstrap_profit_matches_direct_resampling():
    treatment, outcome, scores = _data()
    n = len(treatment)
    # Few selected customers, so some resamples lose one arm or everybody.
    for selected in (scores["random"] > 0.5, np.arange(n) < 3):
        fast = _bootstrap_profit(_bootstrap_counts(n, 60, 7), selected,
                                 treatment, outcome, 0.05, 0.5)
        rng = np.random.default_rng(7)
        direct = []
        for _ in range(60):
            sample = rng.integers(0, n, size=n)
            direct.append(_profit(selected[sample], treatment[sample],
                                  outcome[sample], 0.05, 0.5))
        np.testing.assert_allclose(fast, direct, atol=1e-9)


def test_random_expected_is_the_mean_of_random_rankings():
    treatment, outcome, scores = _data(n=2000)
    masks = _policy_masks(scores, 0.2, 0.05, 0.5)
    rows = compare_policies(masks, treatment, outcome, _bootstrap_counts(2000, 5, 1), 0.05, 0.5)
    expected = next(r for r in rows if r["comparison"] == "uplift_minus_random_expected")
    rng = np.random.default_rng(3)
    draws = [_profit(_choose(rng.random(2000), 0.2), treatment, outcome, 0.05, 0.5)
             for _ in range(3000)]
    standard_error = np.std(draws) / np.sqrt(len(draws))
    assert abs(expected["reference_profit"] - np.mean(draws)) < 4 * standard_error


def test_missing_arm_gives_nan_with_a_reason():
    treatment, outcome, scores = _data()
    masks = _policy_masks(scores, 0.2, 0.05, 0.5)
    only_treated = np.zeros(len(treatment), dtype=bool)
    only_treated[np.flatnonzero(treatment == 1)[:2]] = True
    masks["profit_uplift:t_learner"] = only_treated
    rows = compare_policies(masks, treatment, outcome, _bootstrap_counts(400, 20, 1), 0.05, 0.5)
    row = next(r for r in rows if r["comparison"] == "profit_uplift_minus_uplift"
               and r["learner"] == "t_learner")
    assert np.isnan(row["difference"]) and np.isnan(row["ci95_lower"])
    assert row["undefined_reason"] == "no control customer selected"


def test_official_check_rejects_a_different_result():
    treatment, outcome, scores = _data()
    masks = _policy_masks(scores, 0.2, 0.05, 0.5)
    official = pd.DataFrame([
        {"config": "primary", "policy": name, "budget": 0.2, "contact_cost": 0.05,
         "discount": 0.5, "n_selected": int(mask.sum()),
         "observed_profit": _profit(mask, treatment, outcome, 0.05, 0.5)}
        for name, mask in masks.items()
    ])
    check_against_official(masks, treatment, outcome, official, "primary", 0.2, 0.5)
    official.loc[0, "observed_profit"] += 1
    with pytest.raises(RuntimeError, match="differs from the official"):
        check_against_official(masks, treatment, outcome, official, "primary", 0.2, 0.5)
