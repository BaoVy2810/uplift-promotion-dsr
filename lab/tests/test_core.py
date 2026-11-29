import numpy as np
import pandas as pd
from uplift_lab.data import normalize_group_name, split_data_stratified
from uplift_lab.evaluate import (
    calculate_mean_and_ci,
    calculate_ate,
    calculate_smd,
    check_randomization_balance,
    calculate_subgroup_ate,
)
from uplift_lab.profit import (
    calculate_expected_incremental_profit_model,
    calculate_observed_incremental_profit,
    calculate_observed_incremental_profit_spend,
    rank_customers_by_policy,
)


def test_normalize_group_name():
    assert normalize_group_name("Mens E-Mail") == "men"
    assert normalize_group_name("Womens E-Mail") == "women"
    assert normalize_group_name("No E-Mail") == "control"


def test_calculate_mean_and_ci():
    s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    res = calculate_mean_and_ci(s)
    assert res["n"] == 5.0
    assert np.isclose(res["mean"], 3.0)
    assert res["ci_low"] < 3.0 < res["ci_high"]


def test_calculate_ate():
    y1 = pd.Series([1, 1, 1, 0, 1])
    y0 = pd.Series([0, 0, 1, 0, 0])
    res = calculate_ate(y1, y0)
    assert np.isclose(res["ate"], 0.6)
    assert res["ci_low"] < 0.6 < res["ci_high"]
    assert res["p_value"] < 0.1


def test_profit_model_expected():
    tau = np.array([0.10, 0.01, -0.05])
    p_t = np.array([0.20, 0.80, 0.10])
    margin = 10.0
    delta = 1.0
    c = 0.05

    # Customer 0: 0.10*10 - 1.0*0.20 - 0.05 = 1.0 - 0.20 - 0.05 = 0.75 > 0
    # Customer 1 (Sure Thing): 0.01*10 - 1.0*0.80 - 0.05 = 0.10 - 0.80 - 0.05 = -0.75 < 0
    # Customer 2 (Sleeping Dog): -0.05*10 - 1.0*0.10 - 0.05 = -0.50 - 0.10 - 0.05 = -0.65 < 0
    profits = calculate_expected_incremental_profit_model(tau, p_t, margin, delta, c)
    assert np.isclose(profits[0], 0.75)
    assert np.isclose(profits[1], -0.75)
    assert np.isclose(profits[2], -0.65)

    ranking_profit, max_pos = rank_customers_by_policy("profit_uplift", tau, p_t, margin, delta, c)
    assert ranking_profit[0] == 0  # Customer 0 là tốt nhất
    assert max_pos == 1  # Chỉ có 1 khách hàng duy nhất có Delta_Pi > 0


def test_observed_incremental_profit():
    # Tập S gồm 4 khách hàng: 2 nhận can thiệp, 2 đối chứng
    # Can thiệp: 1 mua, 1 không -> r_T = 0.5
    # Đối chứng: 0 mua, 2 không -> r_C = 0.0
    # m = 20.0, delta = 2.0, c = 0.5
    # Pi(S) = |S| * [ (0.5 - 0.0)*20 - 2.0*0.5 - 0.5 ] = 4 * [ 10.0 - 1.0 - 0.5 ] = 4 * 8.5 = 34.0
    y_obs = np.array([1, 0, 0, 0])
    t_obs = np.array([1, 1, 0, 0])
    profit = calculate_observed_incremental_profit(
        y_observed=y_obs,
        treatment=t_obs,
        margin=20.0,
        discount_cost=2.0,
        contact_cost=0.5,
    )
    assert np.isclose(profit, 34.0)


def test_observed_incremental_profit_spend():
    # spend: can thiệp chi tiêu [100, 50] -> TB = 75
    # đối chứng chi tiêu [20, 30] -> TB = 25
    # g = 0.4 (40%), d = 0.1 (10%), c = 1.0
    # Pi(S) = 4 * [ 0.4 * (75 - 25) - 0.1 * 75 - 1.0 ] = 4 * [ 20.0 - 7.5 - 1.0 ] = 4 * 11.5 = 46.0
    spend = np.array([100.0, 50.0, 20.0, 30.0])
    t_obs = np.array([1, 1, 0, 0])
    profit = calculate_observed_incremental_profit_spend(
        spend_observed=spend,
        treatment=t_obs,
        profit_margin_rate=0.4,
        discount_rate=0.1,
        contact_cost=1.0,
    )
    assert np.isclose(profit, 46.0)
