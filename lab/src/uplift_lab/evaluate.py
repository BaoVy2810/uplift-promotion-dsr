"""
Mô-đun kiểm định thống kê, đánh giá cân bằng ngẫu nhiên hóa (balance checks),
ước lượng hiệu ứng can thiệp trung bình (ATE) và kiểm định dị biệt hiệu ứng (heterogeneity).
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats


def calculate_smd(
    df: pd.DataFrame,
    group_col: str,
    treatment_group: str,
    control_group: str,
    feature_cols: List[str],
) -> pd.Series:
    """Tính toán chênh lệch trung bình chuẩn hóa (Standardized Mean Difference - SMD).

    Công thức: SMD = (mean_T - mean_C) / sqrt((var_T + var_C) / 2)
    Quy ước quốc tế: |SMD| < 0.1 thường được xem là cân bằng tốt giữa hai nhóm.

    Args:
        df: DataFrame chứa dữ liệu
        group_col: Cột định danh nhóm
        treatment_group: Giá trị nhóm can thiệp
        control_group: Giá trị nhóm đối chứng
        feature_cols: Danh sách các cột đặc trưng cần tính

    Returns:
        Series chứa giá trị SMD cho từng đặc trưng
    """
    treat = df[df[group_col] == treatment_group][feature_cols]
    ctrl = df[df[group_col] == control_group][feature_cols]

    mean_diff = treat.mean() - ctrl.mean()
    pooled_var = (treat.var(ddof=1) + ctrl.var(ddof=1)) / 2.0
    smd = mean_diff / np.sqrt(pooled_var)
    return smd


def check_randomization_balance(
    df: pd.DataFrame,
    group_col: str,
    num_cols: List[str],
    cat_cols: List[str],
) -> pd.DataFrame:
    """Kiểm tra tính cân bằng ngẫu nhiên hóa trước can thiệp.

    Đổi tên từ test_randomization_balance để tránh pytest nhận nhầm là test function.
    Áp dụng kiểm định Chi-bình phương cho biến phân loại và kiểm định Kruskal-Wallis
    cho biến liên tục qua tất cả các nhóm can thiệp.

    Args:
        df: DataFrame chứa dữ liệu
        group_col: Tên cột nhóm can thiệp
        num_cols: Danh sách biến số liên tục
        cat_cols: Danh sách biến rời rạc/phân loại

    Returns:
        DataFrame tổng hợp tên biến, loại kiểm định, giá trị thống kê và p-value.
    """
    records = []
    groups = df[group_col].unique()

    # Biến phân loại: Chi-Square Test of Independence
    for col in cat_cols:
        contingency = pd.crosstab(df[col], df[group_col])
        stat, p, dof, _ = stats.chi2_contingency(contingency)
        records.append({
            "variable": col,
            "type": "categorical",
            "test": "Chi-Square",
            "stat": stat,
            "p_value": p,
        })

    # Biến liên tục: Kruskal-Wallis H-test
    for col in num_cols:
        group_samples = [df.loc[df[group_col] == g, col].dropna() for g in groups]
        stat, p = stats.kruskal(*group_samples)
        records.append({
            "variable": col,
            "type": "continuous",
            "test": "Kruskal-Wallis",
            "stat": stat,
            "p_value": p,
        })

    return pd.DataFrame(records)


def calculate_mean_and_ci(
    series: pd.Series,
    alpha: float = 0.05,
) -> Dict[str, float]:
    """Tính trung bình mẫu và khoảng tin cậy 95% (hoặc mức alpha tùy chọn).

    Args:
        series: Chuỗi giá trị số hoặc nhị phân
        alpha: Mức ý nghĩa thống kê (mặc định 0.05 tương ứng KTC 95%)

    Returns:
        Dict chứa n, mean, std, se, ci_low, ci_high
    """
    clean_s = series.dropna()
    n = len(clean_s)
    m = float(clean_s.mean())
    s = float(clean_s.std(ddof=1)) if n > 1 else 0.0
    se = s / np.sqrt(n) if n > 0 else 0.0

    z_crit = stats.norm.ppf(1.0 - alpha / 2.0)
    ci_low = m - z_crit * se
    ci_high = m + z_crit * se

    return {
        "n": float(n),
        "mean": m,
        "std": s,
        "se": se,
        "ci_low": ci_low,
        "ci_high": ci_high,
    }


def calculate_ate(
    y_treatment: pd.Series,
    y_control: pd.Series,
    alpha: float = 0.05,
) -> Dict[str, float]:
    """Ước lượng Hiệu ứng can thiệp trung bình (Average Treatment Effect - ATE).

    Sử dụng ước lượng sai số chuẩn không đồng nhất phương sai (Neyman Variance Estimator)
    và kiểm định giả thuyết Z-test hai phía cho H0: ATE = 0.

    Args:
        y_treatment: Chuỗi kết quả nhóm can thiệp
        y_control: Chuỗi kết quả nhóm đối chứng
        alpha: Mức ý nghĩa (mặc định 0.05)

    Returns:
        Dict chứa ATE, sai số chuẩn (se), KTC 95% (ci_low, ci_high) và p_value.
    """
    n1 = len(y_treatment)
    n0 = len(y_control)
    m1 = y_treatment.mean()
    m0 = y_control.mean()

    diff = float(m1 - m0)
    var1 = y_treatment.var(ddof=1) if n1 > 1 else 0.0
    var0 = y_control.var(ddof=1) if n0 > 1 else 0.0

    se = float(np.sqrt(var1 / n1 + var0 / n0))
    z_crit = stats.norm.ppf(1.0 - alpha / 2.0)

    ci_low = diff - z_crit * se
    ci_high = diff + z_crit * se

    z_stat = diff / se if se > 0 else 0.0
    p_value = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))

    return {
        "ate": diff,
        "se": se,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "p_value": p_value,
    }


def calculate_subgroup_ate(
    df: pd.DataFrame,
    treatment_mask: pd.Series,
    control_mask: pd.Series,
    subgroup_col: str,
    outcome_col: str,
    alpha: float = 0.05,
) -> pd.DataFrame:
    """Ước lượng ATE theo từng nhóm con (subgroup) của biến phân loại/nhị phân.

    Args:
        df: DataFrame chứa dữ liệu
        treatment_mask: Boolean series cho nhóm can thiệp
        control_mask: Boolean series cho nhóm đối chứng
        subgroup_col: Tên cột nhóm con (ví dụ: 'mens', 'womens', 'newbie', 'channel', 'zip_code', 'history_segment')
        outcome_col: Tên biến kết quả (ví dụ: 'visit', 'conversion')
        alpha: Mức ý nghĩa

    Returns:
        DataFrame chứa ATE, se, KTC 95%, p-value cho từng nhóm con.
    """
    results = []
    unique_vals = sorted(df[subgroup_col].dropna().unique())

    for val in unique_vals:
        sub_mask = df[subgroup_col] == val
        y_treat = df.loc[treatment_mask & sub_mask, outcome_col]
        y_ctrl = df.loc[control_mask & sub_mask, outcome_col]

        if len(y_treat) == 0 or len(y_ctrl) == 0:
            continue

        res = calculate_ate(y_treat, y_ctrl, alpha=alpha)
        res["variable"] = subgroup_col
        res["subgroup"] = str(val)
        res["n_treatment"] = len(y_treat)
        res["n_control"] = len(y_ctrl)
        results.append(res)

    return pd.DataFrame(results)


def test_treatment_interaction(
    df: pd.DataFrame,
    treatment_col: str,
    feature_col: str,
    outcome_col: str,
    is_categorical: bool = True,
) -> pd.DataFrame:
    """Kiểm định tương tác can thiệp: Hồi quy tuyến tính Y ~ T + X + T*X với sai số chuẩn robust (HC1).

    Hệ số tương tác khác 0 có ý nghĩa thống kê là dấu hiệu của hiệu ứng can thiệp không đồng nhất (dị biệt).
    Lưu ý: Đây là phân tích thăm dò (exploratory), không dùng p-value để cherry-picking biến.

    Args:
        df: DataFrame chứa dữ liệu
        treatment_col: Tên cột can thiệp (0/1)
        feature_col: Tên cột đặc trưng cần kiểm tra tương tác
        outcome_col: Tên biến kết quả (0/1)
        is_categorical: Có phải biến phân loại không

    Returns:
        DataFrame các hệ số tương tác kèm t-stat, p-value và KTC 95%.
    """
    clean_df = df[[treatment_col, feature_col, outcome_col]].dropna()
    y = clean_df[outcome_col].values.astype(float)
    t = clean_df[treatment_col].values.astype(float)

    if is_categorical:
        # One-hot encoding bỏ mức đầu tiên (reference level)
        x_dummies = pd.get_dummies(clean_df[feature_col], drop_first=True, dtype=float)
        x_mat = x_dummies.values
        var_names = [f"{feature_col}_{c}" for c in x_dummies.columns]
    else:
        x_mat = clean_df[[feature_col]].values.astype(float)
        var_names = [feature_col]

    # Ma trận thiết kế: Intercept, T, X, T*X
    n_obs = len(y)
    intercept = np.ones((n_obs, 1))
    t_col = t.reshape(-1, 1)
    tx_mat = t_col * x_mat

    X_full = np.hstack([intercept, t_col, x_mat, tx_mat])
    col_names = ["Intercept", "Treatment"] + var_names + [f"Treatment_x_{v}" for v in var_names]

    # OLS Estimator: beta = (X'X)^(-1) X'y
    try:
        XtX_inv = np.linalg.pinv(X_full.T @ X_full)
        beta = XtX_inv @ (X_full.T @ y)
        residuals = y - X_full @ beta

        # White/Huber-White Heteroskedasticity-Consistent Covariance (HC1)
        # V = XtX_inv @ (X' diag(e_i^2) X) @ XtX_inv * (n / (n - k))
        k_params = X_full.shape[1]
        omega = (residuals ** 2) * (n_obs / max(1, n_obs - k_params))
        meat = X_full.T @ (X_full * omega[:, None])
        cov_hc1 = XtX_inv @ meat @ XtX_inv
        se_hc1 = np.sqrt(np.maximum(0, np.diag(cov_hc1)))

        t_stats = beta / np.where(se_hc1 > 0, se_hc1, np.nan)
        p_values = 2.0 * (1.0 - stats.norm.cdf(np.abs(t_stats)))

        records = []
        for name, b, se, t_val, p_val in zip(col_names, beta, se_hc1, t_stats, p_values):
            if "Treatment_x_" in name:
                records.append({
                    "interaction_term": name,
                    "coefficient": float(b),
                    "robust_se": float(se),
                    "t_statistic": float(t_val),
                    "p_value": float(p_val),
                    "ci_low": float(b - 1.96 * se),
                    "ci_high": float(b + 1.96 * se),
                })
        return pd.DataFrame(records)
    except Exception as e:
        return pd.DataFrame([{"interaction_term": f"Error: {str(e)}"}])
