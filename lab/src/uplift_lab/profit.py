"""
Mô-đun mô hình hóa lợi nhuận kinh tế (Profit Model) và đánh giá chi phí
cho các chính sách nhắm mục tiêu khuyến mãi.

Bao gồm cả:
1. Lợi nhuận kỳ vọng theo mô hình (dùng để xếp hạng ở Policy 4).
2. Lợi nhuận gia tăng quan sát được trên dữ liệu thử nghiệm ngẫu nhiên (dùng để đánh giá mọi chính sách).
Dựa trên khung lý thuyết của Haupt & Lessmann (2022) và Verbeke et al. (2023).
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


def calculate_expected_incremental_profit_model(
    tau: np.ndarray,
    p_treatment: np.ndarray,
    margin: float,
    discount_cost: float,
    contact_cost: float,
) -> np.ndarray:
    """Tính lợi nhuận gia tăng kỳ vọng theo mô hình: Delta_Pi(i).

    Hàm này CHỈ dùng để dự đoán điểm xếp hạng cho Chính sách 4 (Profit-driven uplift).
    KHÔNG dùng để đánh giá hiệu quả cuối cùng của chính sách (tránh tự đánh giá chính mình).

    Công thức:
        Delta_Pi(i) = tau(i) * m - delta * p_T(i) - c

    Trong đó:
        - tau(i): Điểm uplift ước lượng = p_T(i) - p_C(i)
        - p_treatment: Xác suất mua khi nhận can thiệp p_T(i)
        - margin (m): Biên lợi nhuận gộp trên một đơn hàng (chưa trừ khuyến mãi)
        - discount_cost (delta): Chi phí ưu đãi/chiết khấu thực tế trên mỗi đơn dùng mã
        - contact_cost (c): Chi phí tiếp cận/gửi thông điệp cố định trên mỗi khách hàng

    Args:
        tau: Mảng uplift ước lượng từ mô hình
        p_treatment: Mảng xác suất mua ước lượng dưới can thiệp
        margin: Biên lợi nhuận m
        discount_cost: Chi phí ưu đãi delta
        contact_cost: Chi phí tiếp cận c

    Returns:
        Mảng lợi nhuận gia tăng kỳ vọng cho từng khách hàng
    """
    return tau * margin - discount_cost * p_treatment - contact_cost


# Tương thích ngược với tên cũ
calculate_expected_incremental_profit = calculate_expected_incremental_profit_model


def calculate_observed_incremental_profit(
    y_observed: np.ndarray,
    treatment: np.ndarray,
    margin: float,
    discount_cost: float,
    contact_cost: float,
) -> float:
    """Tính lợi nhuận gia tăng quan sát được trên tập khách hàng được chọn S (biến nhị phân: conversion).

    Đánh giá khách quan dựa trên dữ liệu thực nghiệm RCT, không dựa trên dự đoán của mô hình.

    Công thức (G-24.11.26 Mục 4.1):
        Pi(S) = |S| * [ (r_T - r_C) * m - delta * r_T - c ]

    Trong đó:
        - |S|: Số khách hàng được chọn trong tập S
        - r_T: Tỷ lệ chuyển đổi quan sát được của nhóm nhận can thiệp trong S
        - r_C: Tỷ lệ chuyển đổi quan sát được của nhóm đối chứng trong S
        - m: Biên lợi nhuận mỗi đơn hàng
        - delta: Chi phí ưu đãi trên mỗi đơn dùng mã
        - c: Chi phí tiếp cận mỗi khách được chọn

    Args:
        y_observed: Mảng kết quả quan sát (0/1) trong tập S
        treatment: Mảng can thiệp (1 nếu nhận can thiệp, 0 nếu đối chứng) trong tập S
        margin: Biên lợi nhuận gộp m
        discount_cost: Chi phí ưu đãi delta
        contact_cost: Chi phí tiếp cận c

    Returns:
        Tổng lợi nhuận gia tăng quan sát được Pi(S)
    """
    n_s = len(y_observed)
    if n_s == 0:
        return 0.0

    t_mask = treatment == 1
    c_mask = treatment == 0

    n_t = np.sum(t_mask)
    n_c = np.sum(c_mask)

    if n_t == 0 or n_c == 0:
        return 0.0

    r_t = np.mean(y_observed[t_mask])
    r_c = np.mean(y_observed[c_mask])

    profit_per_customer = (r_t - r_c) * margin - discount_cost * r_t - contact_cost
    return float(n_s * profit_per_customer)


def calculate_observed_incremental_profit_spend(
    spend_observed: np.ndarray,
    treatment: np.ndarray,
    profit_margin_rate: float,
    discount_rate: float,
    contact_cost: float,
) -> float:
    """Tính lợi nhuận gia tăng quan sát được trên tập khách hàng S (biến liên tục: spend).

    Công thức:
        Pi(S) = |S| * [ g * (s_bar_T - s_bar_C) - d * s_bar_T - c ]

    Trong đó:
        - s_bar_T, s_bar_C: Chi tiêu trung bình quan sát được của nhóm can thiệp và đối chứng trong S
        - g: Tỷ suất lợi nhuận biên (profit margin rate, e.g. 0.3 = 30%)
        - d: Tỷ lệ giảm giá (discount rate, e.g. 0.1 = 10%)
        - c: Chi phí tiếp cận mỗi khách được chọn

    Args:
        spend_observed: Mảng chi tiêu thực tế trong tập S
        treatment: Mảng can thiệp (0/1) trong tập S
        profit_margin_rate: Tỷ suất lợi nhuận biên g
        discount_rate: Tỷ lệ chiết khấu d
        contact_cost: Chi phí tiếp cận c

    Returns:
        Tổng lợi nhuận gia tăng quan sát được từ spend
    """
    n_s = len(spend_observed)
    if n_s == 0:
        return 0.0

    t_mask = treatment == 1
    c_mask = treatment == 0

    if not np.any(t_mask) or not np.any(c_mask):
        return 0.0

    s_bar_t = np.mean(spend_observed[t_mask])
    s_bar_c = np.mean(spend_observed[c_mask])

    profit_per_customer = (
        profit_margin_rate * (s_bar_t - s_bar_c) - discount_rate * s_bar_t - contact_cost
    )
    return float(n_s * profit_per_customer)


def rank_customers_by_policy(
    policy: str,
    tau: np.ndarray,
    p_treatment: np.ndarray,
    margin: float = 10.0,
    discount_cost: float = 2.0,
    contact_cost: float = 0.05,
    random_seed: int = 42,
    apply_profit_threshold: bool = True,
) -> Tuple[np.ndarray, int]:
    """Xếp hạng thứ tự ưu tiên của khách hàng theo 4 chính sách nhắm mục tiêu.

    Các chính sách:
        1. 'random': Xếp hạng ngẫu nhiên
        2. 'propensity': Xếp theo xác suất mua p_T(i) giảm dần (dễ sa vào Sure Things)
        3. 'uplift': Xếp theo điểm uplift tau(i) giảm dần (tập trung Persuadables)
        4. 'profit_uplift': Xếp theo lợi nhuận gia tăng kỳ vọng Delta_Pi(i) giảm dần.
           Khi apply_profit_threshold=True, trả về số lượng khách có Delta_Pi > 0 để dừng ở ngưỡng.

    Args:
        policy: Tên chính sách ('random' | 'propensity' | 'uplift' | 'profit_uplift')
        tau: Mảng điểm uplift
        p_treatment: Mảng xác suất mua p_T
        margin: Biên lợi nhuận
        discount_cost: Chi phí ưu đãi delta
        contact_cost: Chi phí tiếp cận c
        random_seed: Hạt giống ngẫu nhiên
        apply_profit_threshold: Có áp dụng ngưỡng Delta_Pi > 0 cho profit_uplift không

    Returns:
        Tuple[sorted_indices, max_profitable_count]:
            - sorted_indices: Mảng chỉ số sắp xếp giảm dần theo độ ưu tiên
            - max_profitable_count: Số khách hàng tối đa có Delta_Pi > 0 (cho Policy 4; với các policy khác là toàn bộ n)
    """
    n = len(tau)
    if policy == "random":
        rng = np.random.default_rng(random_seed)
        return rng.permutation(n), n
    elif policy == "propensity":
        return np.argsort(-p_treatment), n
    elif policy == "uplift":
        return np.argsort(-tau), n
    elif policy == "profit_uplift":
        profit = calculate_expected_incremental_profit_model(
            tau=tau,
            p_treatment=p_treatment,
            margin=margin,
            discount_cost=discount_cost,
            contact_cost=contact_cost,
        )
        sorted_indices = np.argsort(-profit)
        profitable_count = int(np.sum(profit > 0)) if apply_profit_threshold else n
        return sorted_indices, profitable_count
    else:
        raise ValueError(
            f"Chính sách '{policy}' không hợp lệ. Chọn: random, propensity, uplift, profit_uplift."
        )


def evaluate_policy_observed_profit(
    ranking: np.ndarray,
    y_observed: np.ndarray,
    treatment: np.ndarray,
    cutoff_k: float,
    margin: float,
    discount_cost: float,
    contact_cost: float,
    max_count: Optional[int] = None,
) -> float:
    """Đánh giá lợi nhuận gia tăng quan sát được của một chính sách tại tỷ lệ ngân sách cutoff_k.

    Nếu max_count được chỉ định (cho Policy 4 khi dừng ở ngưỡng), số lượng khách chọn sẽ bị chặn ở min(k_samples, max_count).

    Args:
        ranking: Mảng thứ tự ưu tiên của khách hàng
        y_observed: Nhãn kết quả thực tế (conversion)
        treatment: Nhãn can thiệp thực tế (0/1)
        cutoff_k: Tỷ lệ khách hàng được chọn (e.g. 0.20 = 20%)
        margin: Biên lợi nhuận m
        discount_cost: Chi phí ưu đãi delta
        contact_cost: Chi phí tiếp cận c
        max_count: Ngưỡng chặn số khách hàng tối đa

    Returns:
        Lợi nhuận quan sát được tại phân vị k
    """
    n = len(ranking)
    target_k = int(np.round(n * cutoff_k))
    actual_k = min(target_k, max_count) if max_count is not None else target_k

    if actual_k <= 0:
        return 0.0

    selected_indices = ranking[:actual_k]
    return calculate_observed_incremental_profit(
        y_observed=y_observed[selected_indices],
        treatment=treatment[selected_indices],
        margin=margin,
        discount_cost=discount_cost,
        contact_cost=contact_cost,
    )


def paired_bootstrap_profit_ci(
    rankings_dict: Dict[str, np.ndarray],
    y_observed: np.ndarray,
    treatment: np.ndarray,
    cutoff_k: float,
    margin: float,
    discount_cost: float,
    contact_cost: float,
    n_bootstraps: int = 1000,
    random_seed: int = 42,
) -> pd.DataFrame:
    """Thực hiện Bootstrap ghép cặp (Paired Bootstrap) để ước lượng KTC 95% cho lợi nhuận quan sát của các chính sách.

    Mỗi lần lặp lấy mẫu lại (with replacement) trên cùng một tập khách hàng,
    giúp bảo toàn tương quan giữa các chính sách khi so sánh chênh lệch.

    Args:
        rankings_dict: Dict tên chính sách -> ranking array
        y_observed: Kết quả thực tế
        treatment: Can thiệp thực tế
        cutoff_k: Tỷ lệ chọn
        margin: Biên lợi nhuận
        discount_cost: Chi phí ưu đãi
        contact_cost: Chi phí tiếp cận
        n_bootstraps: Số lần lặp bootstrap
        random_seed: Hạt giống ngẫu nhiên

    Returns:
        DataFrame chứa trung bình bootstrap, sai số chuẩn và KTC 95% cho từng chính sách.
    """
    rng = np.random.default_rng(random_seed)
    n = len(y_observed)
    policy_profits = {p: [] for p in rankings_dict.keys()}

    for _ in range(n_bootstraps):
        boot_idx = rng.choice(n, size=n, replace=True)
        b_y = y_observed[boot_idx]
        b_t = treatment[boot_idx]

        for p_name, rank in rankings_dict.items():
            b_rank = np.argsort(np.argsort(rank)[boot_idx])  # thứ tự tương ứng trong mẫu bootstrap
            prof = evaluate_policy_observed_profit(
                ranking=b_rank,
                y_observed=b_y,
                treatment=b_t,
                cutoff_k=cutoff_k,
                margin=margin,
                discount_cost=discount_cost,
                contact_cost=contact_cost,
            )
            policy_profits[p_name].append(prof)

    records = []
    for p_name, prof_list in policy_profits.items():
        arr = np.array(prof_list)
        records.append({
            "policy": p_name,
            "mean_profit": float(np.mean(arr)),
            "se": float(np.std(arr, ddof=1)),
            "ci_low": float(np.percentile(arr, 2.5)),
            "ci_high": float(np.percentile(arr, 97.5)),
        })
    return pd.DataFrame(records)
