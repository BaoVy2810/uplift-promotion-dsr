import numpy as np
import pytest

from uplift_lab import reproducibility, rq1


def _synthetic(seed: int = 0):
    rng = np.random.default_rng(seed)
    n = 80
    treatment = np.array([0, 1] * (n // 2), dtype=np.int8)
    conversion = rng.integers(0, 2, n).astype(np.int8)
    spend = rng.random(n)
    masks_20 = {
        "random": rng.random(n) > 0.8,
        "response_baseline": np.r_[np.ones(16, dtype=bool), np.zeros(n - 16, dtype=bool)],
        "uplift:t_learner": np.r_[np.zeros(8, dtype=bool), np.ones(16, dtype=bool), np.zeros(n - 24, dtype=bool)],
    }
    masks_50 = {
        "random": rng.random(n) > 0.5,
        "response_baseline": np.r_[np.ones(40, dtype=bool), np.zeros(n - 40, dtype=bool)],
        "uplift:t_learner": np.r_[np.zeros(10, dtype=bool), np.ones(40, dtype=bool), np.zeros(n - 50, dtype=bool)],
    }
    return treatment, conversion, spend, {0.2: masks_20, 0.5: masks_50}


def test_budget_grid_reuses_the_reference_resample(monkeypatch):
    monkeypatch.setattr(rq1, "BOOTSTRAP_REPS", 40)
    treatment, conversion, spend, masks = _synthetic()
    both = rq1._bootstrap_policy_differences(
        masks, treatment, conversion, spend, np.random.default_rng(20261218)
    )
    only_reference = rq1._bootstrap_policy_differences(
        {0.2: masks[0.2]}, treatment, conversion, spend, np.random.default_rng(20261218)
    )
    reference_rows = [row for row in both if row["budget"] == 0.2]
    assert [row["budget"] for row in both].count(0.2) == len(only_reference)
    assert [row["budget"] for row in both].count(0.5) == len(only_reference)
    for left, right in zip(reference_rows, only_reference):
        assert left["policy"] == right["policy"]
        assert left["outcome"] == right["outcome"]
        assert left["difference_mean"] == right["difference_mean"]
        assert left["ci95_lower"] == right["ci95_lower"]
        assert left["ci95_upper"] == right["ci95_upper"]


def test_require_clean_commit_stops_when_dirty(monkeypatch, tmp_path):
    def fake_check_output(cmd, **kwargs):
        if "status" in cmd:
            return " M lab/src/uplift_lab/rq1.py\n"
        return "abc123\n"

    monkeypatch.setattr(reproducibility.subprocess, "check_output", fake_check_output)
    with pytest.raises(RuntimeError, match="not clean"):
        reproducibility.require_clean_commit(tmp_path)


def test_require_clean_commit_returns_head(monkeypatch, tmp_path):
    def fake_check_output(cmd, **kwargs):
        if "status" in cmd:
            return ""
        return "deadbeef\n"

    monkeypatch.setattr(reproducibility.subprocess, "check_output", fake_check_output)
    assert reproducibility.require_clean_commit(tmp_path) == "deadbeef"
