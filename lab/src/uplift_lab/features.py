"""
Đặc trưng hành vi cho X5 RetailHero.

Chỉ tính từ lịch sử mua TRƯỚC thời điểm liên lạc (purchases.csv đã là
lịch sử trước communication theo mô tả gốc / scikit-uplift).
Không dùng thông tin sau can thiệp. Không nạp purchases vào pandas.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from uplift_lab.data import ensure_x5_parquet, load_x5_labeled_clients
from uplift_lab.evaluate import calculate_ate


X5_AGE_MIN = 14
X5_AGE_MAX = 90


def _quote_path(path: Path) -> str:
    return str(path).replace("'", "''")


def aggregate_x5_purchase_history(purchases_parquet: Path) -> pd.DataFrame:
    """Tổng hợp RFM và hành vi giỏ hàng theo khách, qua DuckDB.

    Mỗi dòng purchases là một dòng sản phẩm trong hóa đơn. `purchase_sum`
    là tổng hóa đơn, lặp lại trên mọi dòng của cùng transaction_id, nên
    phải gộp theo giao dịch trước rồi mới gộp theo khách.
    """
    import duckdb

    con = duckdb.connect()
    src = _quote_path(purchases_parquet)
    query = f"""
        WITH line AS (
            SELECT
                client_id,
                transaction_id,
                CAST(transaction_datetime AS TIMESTAMP) AS ts,
                CAST(purchase_sum AS DOUBLE) AS purchase_sum,
                CAST(product_quantity AS DOUBLE) AS product_quantity,
                store_id,
                product_id
            FROM read_parquet('{src}')
        ),
        tx AS (
            SELECT
                client_id,
                transaction_id,
                MIN(ts) AS ts,
                MAX(purchase_sum) AS basket_sum,
                SUM(COALESCE(product_quantity, 0)) AS n_units,
                COUNT(*) AS n_items
            FROM line
            GROUP BY client_id, transaction_id
        ),
        cust AS (
            SELECT
                client_id,
                COUNT(*) AS frequency,
                SUM(basket_sum) AS monetary,
                AVG(basket_sum) AS avg_basket,
                STDDEV_SAMP(basket_sum) AS std_basket,
                SUM(n_units) AS total_units,
                SUM(n_items) AS total_line_items,
                COUNT(DISTINCT DATE_TRUNC('day', ts)) AS n_active_days,
                MIN(ts) AS first_purchase_ts,
                MAX(ts) AS last_purchase_ts,
                DATE_DIFF('day', MIN(ts), MAX(ts)) AS tenure_days
            FROM tx
            GROUP BY client_id
        ),
        bounds AS (
            SELECT MAX(last_purchase_ts) AS global_last FROM cust
        )
        SELECT
            cust.*,
            DATE_DIFF('day', cust.last_purchase_ts, bounds.global_last) AS recency_days
        FROM cust
        CROSS JOIN bounds
    """
    return con.execute(query).df()


def prepare_x5_client_profile(clients: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch age/gender và cờ ngày phát hành thẻ. Không dùng mốc redeem sau can thiệp như nhãn."""
    out = clients.copy()
    age = pd.to_numeric(out.get("age"), errors="coerce")
    out["age_raw"] = age
    out["age_invalid"] = ((age < X5_AGE_MIN) | (age > X5_AGE_MAX) | age.isna()).astype(int)
    out["age_clean"] = age.where(out["age_invalid"] == 0)
    gender = out.get("gender")
    if gender is not None:
        out["gender"] = gender.astype(str).str.upper().replace({"NAN": "U", "NONE": "U"})
        out["gender"] = out["gender"].where(out["gender"].isin(["M", "F", "U"]), "U")
    else:
        out["gender"] = "U"
    if "first_issue_date" in out.columns:
        out["first_issue_date"] = pd.to_datetime(out["first_issue_date"], errors="coerce")
    if "first_redeem_date" in out.columns:
        out["first_redeem_date"] = pd.to_datetime(out["first_redeem_date"], errors="coerce")
    return out


def add_pre_cutoff_redeem_features(
    profile: pd.DataFrame, cutoff: pd.Timestamp, alpha: float = 0.05
) -> pd.DataFrame:
    """Audit post-cutoff redeem dates; expose cutoff-safe features only if balanced."""
    out = profile.copy()
    if "first_redeem_date" not in out.columns:
        return out

    redeem_date = pd.to_datetime(out["first_redeem_date"], errors="coerce")
    out["first_redeem_after_cutoff"] = (redeem_date.notna() & (redeem_date > cutoff)).astype(int)
    treated = out["treatment"].astype(int) == 1
    control = out["treatment"].astype(int) == 0
    result = calculate_ate(
        out.loc[treated, "first_redeem_after_cutoff"],
        out.loc[control, "first_redeem_after_cutoff"],
    )
    out["first_redeem_cutoff_ts"] = pd.Timestamp(cutoff)
    if result["p_value"] >= alpha:
        valid_pre = redeem_date.notna() & (redeem_date <= cutoff)
        out["has_redeem_pre_cutoff"] = valid_pre.astype(int)
        out["days_since_first_redeem_at_cutoff"] = (
            (pd.Timestamp(cutoff) - redeem_date).dt.days.where(valid_pre, 0).astype(int)
        )
    return out


def add_x5_feature_bins(df: pd.DataFrame) -> pd.DataFrame:
    """Tạo biến phân nhóm cho kiểm tra dị biệt hiệu ứng (thăm dò, không dùng để chọn biến)."""
    out = df.copy()
    out["age_band"] = pd.cut(
        out["age_clean"],
        bins=[0, 24, 34, 44, 54, 90],
        labels=["14-24", "25-34", "35-44", "45-54", "55-90"],
    ).astype("string").fillna("unknown")
    out["rfm_monetary_band"] = pd.qcut(
        out["monetary"].rank(method="first"),
        q=4,
        labels=["Q1", "Q2", "Q3", "Q4"],
    ).astype(str)
    out["rfm_frequency_band"] = pd.qcut(
        out["frequency"].rank(method="first"),
        q=4,
        labels=["Q1", "Q2", "Q3", "Q4"],
    ).astype(str)
    recency = out["recency_days"].fillna(out["recency_days"].median())
    out["rfm_recency_band"] = pd.qcut(
        recency.rank(method="first"),
        q=4,
        labels=["Q1", "Q2", "Q3", "Q4"],
    ).astype(str)
    return out


def build_x5_analysis_frame(
    data_home: Optional[Path] = None,
    interim_home: Optional[Path] = None,
    download_if_missing: bool = True,
) -> pd.DataFrame:
    """Khung phân tích X5: 200.039 khách có nhãn + đặc trưng trước can thiệp."""
    paths = ensure_x5_parquet(
        data_home=data_home,
        interim_home=interim_home,
        download_if_missing=download_if_missing,
    )
    labeled = load_x5_labeled_clients(
        data_home=data_home,
        interim_home=interim_home,
        download_if_missing=download_if_missing,
    )
    profile = prepare_x5_client_profile(labeled)
    history = aggregate_x5_purchase_history(paths["purchases"])
    cutoff = pd.to_datetime(history["last_purchase_ts"], errors="coerce").max()
    profile = add_pre_cutoff_redeem_features(profile, cutoff)
    df = profile.merge(history, on="client_id", how="left")
    for col in ["frequency", "monetary", "avg_basket", "total_units", "n_active_days", "recency_days"]:
        if col in df.columns:
            df[col] = df[col].fillna(0)
    df["no_pre_purchase"] = (df["frequency"] == 0).astype(int)
    df = add_x5_feature_bins(df)
    return df


def x5_numeric_features() -> list[str]:
    return [
        "age_clean",
        "age_invalid",
        "frequency",
        "monetary",
        "avg_basket",
        "std_basket",
        "total_units",
        "n_active_days",
        "tenure_days",
        "recency_days",
        "no_pre_purchase",
        "has_redeem_pre_cutoff",
        "days_since_first_redeem_at_cutoff",
    ]


def x5_categorical_features() -> list[str]:
    return ["gender"]
