"""Smoke checks for uplift and causal-ML dependencies.

Optional packages are skipped in lightweight Python installations. In the
named project Conda environment, missing packages are configuration failures.
"""

import importlib
import numpy as np
import pandas as pd
import pytest
import os


def _optional_module(module_name):
    try:
        return importlib.import_module(module_name)
    except ImportError:
        strict_env = (
            os.environ.get("UPLIFT_LAB_STRICT_OPTIONAL_DEPS") == "1"
            or os.environ.get("CONDA_DEFAULT_ENV") == "uplift-promotion-dsr"
        )
        if strict_env:
            pytest.fail(f"Required project dependency is missing: {module_name}")
        pytest.importorskip(module_name)


def test_smoke_scikit_uplift_solo_model():
    """Fit basic scikit-uplift learners on a small synthetic sample."""
    sklift_models = _optional_module("sklift.models")
    lightgbm = _optional_module("lightgbm")
    rng = np.random.default_rng(42)
    n = 1_000
    X = pd.DataFrame({"f1": rng.normal(size=n), "f2": rng.uniform(0, 10, n),
                      "f3": rng.integers(0, 2, n)})
    treatment = rng.integers(0, 2, n)
    y = (rng.random(n) < (0.1 + 0.05 * treatment + 0.02 * X["f1"])).astype(int)

    for estimator_class in (sklift_models.SoloModel, sklift_models.ClassTransformation):
        estimator = estimator_class(
            lightgbm.LGBMClassifier(n_estimators=10, random_state=42, verbose=-1)
        )
        estimator.fit(X, y, treatment)
        prediction = estimator.predict(X)
        assert len(prediction) == n
        assert np.isfinite(prediction).all()


def test_smoke_econml_linear_dml():
    """Fit a minimal LinearDML estimator when EconML is installed."""
    econml_dml = _optional_module("econml.dml")
    from sklearn.linear_model import LinearRegression, LogisticRegression

    rng = np.random.default_rng(42)
    n = 1_000
    X = rng.normal(size=(n, 3))
    treatment = rng.integers(0, 2, n)
    outcome = rng.normal(size=n) + 0.5 * treatment
    estimator = econml_dml.LinearDML(
        model_y=LinearRegression(), model_t=LogisticRegression(),
        discrete_treatment=True, random_state=42,
    )
    estimator.fit(outcome, treatment, X=X)
    assert np.isfinite(estimator.effect(X)).all()


def test_smoke_causalml_s_learner():
    """Fit a minimal CausalML S-learner when CausalML is installed."""
    causalml_meta = _optional_module("causalml.inference.meta")
    from sklearn.linear_model import LinearRegression

    rng = np.random.default_rng(42)
    n = 300
    X = rng.normal(size=(n, 3))
    treatment = rng.integers(0, 2, n)
    outcome = 1.0 + 0.4 * treatment + 0.2 * X[:, 0] + rng.normal(scale=0.1, size=n)
    estimator = causalml_meta.BaseSRegressor(learner=LinearRegression())
    estimator.fit(X=X, treatment=treatment, y=outcome)
    prediction = estimator.predict(X=X, treatment=treatment)
    assert prediction.shape[0] == n
    assert np.isfinite(prediction).all()
