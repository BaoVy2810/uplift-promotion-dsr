"""
Mô-đun quản lý, nạp và phân chia dữ liệu thử nghiệm ngẫu nhiên có đối chứng (RCT).

Hillstrom: nạp qua scikit-uplift.
X5 RetailHero và Criteo: tải file gốc, chuyển Parquet, đọc bằng DuckDB/Polars
để tránh nạp 45,8 triệu dòng lịch sử mua vào pandas (G-24.11.26 Mục 3.3).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklift.datasets import fetch_hillstrom

X5_FILES = {
    "uplift_train.csv.gz": {
        "url": "https://sklift.s3.eu-west-2.amazonaws.com/uplift_train.csv.gz",
        "md5": "2720bbb659daa9e0989b2777b6a42d19",
    },
    "clients.csv.gz": {
        "url": "https://sklift.s3.eu-west-2.amazonaws.com/clients.csv.gz",
        "md5": "b9cdeb2806b732771de03e819b3354c5",
    },
    "purchases.csv.gz": {
        "url": "https://sklift.s3.eu-west-2.amazonaws.com/purchases.csv.gz",
        "md5": "48d2de13428e24e8b61d66fef02957a8",
    },
}

CRITEO_FILES = {
    "full": {
        "filename": "criteo-uplift-v2.1.csv.gz",
        "url": "https://criteostorage.blob.core.windows.net/criteo-research-datasets/criteo-uplift-v2.1.csv.gz",
        # Criteo's current official download does not publish a checksum.
        "md5": None,
    },
}


def default_raw_dir() -> Path:
    """Thư mục dữ liệu gốc mặc định của repo (không commit)."""
    return Path(__file__).resolve().parents[3] / "data" / "raw"


def default_interim_dir() -> Path:
    """Thư mục dữ liệu trung gian Parquet mặc định của repo (không commit)."""
    return Path(__file__).resolve().parents[3] / "data" / "interim"


def md5sum(path: Path, chunk_size: int = 2**20) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, dest: Path, expected_md5: Optional[str] = None) -> Path:
    """Tải một tệp nếu chưa có, kiểm tra md5 khi cung cấp."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected_md5 and md5sum(dest) == expected_md5:
        return dest
    if dest.exists() and expected_md5 and md5sum(dest) != expected_md5:
        dest.unlink()

    tmp = dest.with_suffix(dest.suffix + ".part")
    with urlopen(url) as response, tmp.open("wb") as handle:
        while True:
            chunk = response.read(2**20)
            if not chunk:
                break
            handle.write(chunk)
    tmp.replace(dest)

    if expected_md5:
        actual = md5sum(dest)
        if actual != expected_md5:
            raise ValueError(f"Checksum mismatch for {dest.name}: {actual} != {expected_md5}")
    return dest


def gzip_csv_to_parquet(csv_gz_path: Path, parquet_path: Path) -> Path:
    """Chuyển CSV gzip sang Parquet theo luồng (Polars), không nạp hết vào RAM."""
    import polars as pl

    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    if parquet_path.exists():
        return parquet_path
    lf = pl.scan_csv(str(csv_gz_path), infer_schema_length=10_000)
    lf.sink_parquet(str(parquet_path), compression="zstd")
    return parquet_path


def csv_to_parquet(csv_path: Path, parquet_path: Path) -> Path:
    """Chuyển CSV hoặc CSV.GZ sang Parquet theo luồng Polars."""
    import polars as pl

    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    if not parquet_path.exists():
        pl.scan_csv(str(csv_path), infer_schema_length=10_000).sink_parquet(
            str(parquet_path), compression="zstd"
        )
    return parquet_path


def normalize_group_name(segment_name: str) -> str:
    """Chuẩn hóa tên nhóm can thiệp Hillstrom sang mã nhị phân gọn gàng.

    Args:
        segment_name: Chuỗi gốc trong cột segment ('Mens E-Mail', 'Womens E-Mail', 'No E-Mail')

    Returns:
        'women' | 'men' | 'control'
    """
    s = str(segment_name).lower()
    if "women" in s:
        return "women"
    if "men" in s:
        return "men"
    return "control"


def load_hillstrom_data(
    data_home: Optional[Path] = None,
) -> pd.DataFrame:
    """Nạp dữ liệu thử nghiệm Hillstrom MineThatData đầy đủ cả 3 biến kết quả.

    Ghép các biến kết quả (visit, conversion, spend) vào cùng một DataFrame duy nhất.

    Args:
        data_home: Đường dẫn lưu dữ liệu gốc. Nếu None, mặc định là data/raw.

    Returns:
        DataFrame chứa 64.000 dòng với 8 đặc trưng và 3 biến kết quả.
    """
    target_cols = ["visit", "conversion", "spend"]
    bunches = {}
    path_str = str(Path(data_home) if data_home else default_raw_dir())

    for col in target_cols:
        bunches[col] = fetch_hillstrom(target_col=col, data_home=path_str)

    base = bunches["visit"]
    df = base.data.copy()
    df["segment"] = base.treatment.astype(str).values
    df["group"] = df["segment"].map(normalize_group_name)

    for col in target_cols:
        df[col] = bunches[col].target.values

    return df


def split_data_stratified(
    df: pd.DataFrame,
    treatment_col: str = "treatment",
    outcome_col: str = "visit",
    train_size: float = 0.60,
    val_size: float = 0.20,
    test_size: float = 0.20,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Phân chia tập dữ liệu train/validation/test phân tầng 2 chiều (stratified).

    Bảo đảm phân phối của cả biến can thiệp (treatment) và biến kết quả (outcome)
    đồng nhất trên cả 3 tập con theo đúng quy chuẩn Pre-Analysis Plan.

    Args:
        df: DataFrame đầu vào
        treatment_col: Tên cột chỉ định can thiệp (0/1)
        outcome_col: Tên cột chỉ định kết quả chuyển đổi (0/1)
        train_size: Tỷ lệ tập huấn luyện (mặc định 0.60)
        val_size: Tỷ lệ tập thẩm định (mặc định 0.20)
        test_size: Tỷ lệ tập kiểm định (mặc định 0.20)
        random_state: Hạt giống ngẫu nhiên cố định (mặc định 42)

    Returns:
        Tuple[train_df, val_df, test_df]
    """
    assert np.isclose(train_size + val_size + test_size, 1.0), "Tổng các tỷ lệ chia phải bằng 1.0"

    # Tạo khóa phân tầng kết hợp: ví dụ T=1_Y=0
    strat_key = df[treatment_col].astype(str) + "_" + df[outcome_col].astype(str)

    # Bước 1: Tách tập train
    train_df, temp_df = train_test_split(
        df,
        train_size=train_size,
        stratify=strat_key,
        random_state=random_state,
    )

    # Bước 2: Tách validation và test từ phần còn lại
    relative_val_size = val_size / (val_size + test_size)
    temp_strat_key = temp_df[treatment_col].astype(str) + "_" + temp_df[outcome_col].astype(str)

    val_df, test_df = train_test_split(
        temp_df,
        train_size=relative_val_size,
        stratify=temp_strat_key,
        random_state=random_state,
    )

    return (
        train_df.reset_index(drop=True),
        val_df.reset_index(drop=True),
        test_df.reset_index(drop=True),
    )


def stratified_sample(
    df: pd.DataFrame,
    stratify_cols: Sequence[str],
    frac: float = 0.10,
    random_state: int = 42,
) -> pd.DataFrame:
    """Lấy mẫu phân tầng theo một hoặc nhiều cột (dùng cho EDA Criteo)."""
    if not 0.0 < frac <= 1.0:
        raise ValueError("frac must be in (0, 1].")
    if frac == 1.0:
        return df.copy()

    key = df[list(stratify_cols)].astype(str).agg("_".join, axis=1)
    sampled, _ = train_test_split(
        df,
        train_size=frac,
        stratify=key,
        random_state=random_state,
    )
    return sampled.reset_index(drop=True)


def ensure_x5_parquet(
    data_home: Optional[Path] = None,
    interim_home: Optional[Path] = None,
    download_if_missing: bool = True,
) -> Dict[str, Path]:
    """Tải X5 (train, clients, purchases) và chuyển sang Parquet.

    Chỉ dùng 200.039 khách có nhãn (uplift_train). Lịch sử mua giữ ở Parquet
    để truy vấn bằng DuckDB, không nạp vào CSDL website.
    """
    raw = Path(data_home) if data_home else default_raw_dir() / "x5"
    interim = Path(interim_home) if interim_home else default_interim_dir() / "x5"
    raw.mkdir(parents=True, exist_ok=True)
    interim.mkdir(parents=True, exist_ok=True)

    paths: Dict[str, Path] = {}
    mapping = {
        "uplift_train.csv.gz": "train.parquet",
        "clients.csv.gz": "clients.parquet",
        "purchases.csv.gz": "purchases.parquet",
    }
    for filename, meta in X5_FILES.items():
        compressed = raw / filename
        plain = raw / filename.removesuffix(".gz")
        source = compressed if compressed.exists() else plain
        if not source.exists():
            if not download_if_missing:
                raise FileNotFoundError(
                    f"X5 file missing: {compressed}. Download the official archive from "
                    "ODS.ai, extract uplift_train.csv, clients.csv, purchases.csv to data/raw/x5/."
                )
            try:
                download_file(meta["url"], compressed, expected_md5=meta["md5"])
                source = compressed
            except (HTTPError, URLError) as exc:
                raise RuntimeError(
                    "The scikit-uplift X5 mirror is currently unavailable. Download the "
                    "official RetailHero archive from ODS.ai and place uplift_train.csv, "
                    "clients.csv, and purchases.csv in data/raw/x5/."
                ) from exc
        if source == compressed and md5sum(source) != meta["md5"]:
            raise ValueError(f"Broken X5 file {filename}; remove it and re-download.")
        parquet_name = interim / mapping[filename]
        paths[parquet_name.stem] = csv_to_parquet(source, parquet_name)
    return paths


def load_x5_labeled_clients(
    data_home: Optional[Path] = None,
    interim_home: Optional[Path] = None,
    download_if_missing: bool = True,
) -> pd.DataFrame:
    """Nạp 200.039 khách có nhãn, ghép thông tin hồ sơ clients.

    Không đọc purchases ở bước này. Lịch sử mua được tổng hợp riêng trong features.py.
    """
    paths = ensure_x5_parquet(
        data_home=data_home,
        interim_home=interim_home,
        download_if_missing=download_if_missing,
    )
    train = pd.read_parquet(paths["train"])
    clients = pd.read_parquet(paths["clients"])

    id_candidates = [c for c in train.columns if "client" in c.lower() or c.endswith("_id")]
    client_col = "client_id" if "client_id" in train.columns else id_candidates[0]
    df = train.merge(clients, on=client_col, how="left", suffixes=("", "_client"))
    df["treatment"] = df["treatment_flg"].astype(int)
    df["group"] = np.where(df["treatment"] == 1, "treatment", "control")
    df["outcome"] = df["target"].astype(int)
    return df


def ensure_criteo_parquet(
    percent10: bool = False,
    data_home: Optional[Path] = None,
    interim_home: Optional[Path] = None,
    download_if_missing: bool = True,
) -> Path:
    """Tải Criteo (đầy đủ hoặc bản 10%) và chuyển sang Parquet."""
    spec = CRITEO_FILES["full"]
    raw = Path(data_home) if data_home else default_raw_dir() / "criteo"
    interim = Path(interim_home) if interim_home else default_interim_dir() / "criteo"
    raw.mkdir(parents=True, exist_ok=True)
    interim.mkdir(parents=True, exist_ok=True)

    gz_path = raw / spec["filename"]
    plain_path = raw / spec["filename"].removesuffix(".gz")
    if not gz_path.exists() and not plain_path.exists():
        if not download_if_missing:
            raise FileNotFoundError(
                f"Criteo data missing: {gz_path}. Download v2.1 from the official Criteo page."
            )
        download_file(spec["url"], gz_path, expected_md5=spec["md5"])
    elif gz_path.exists() and spec["md5"] and md5sum(gz_path) != spec["md5"]:
        raise ValueError(f"Broken Criteo file {spec['filename']}; delete and re-download.")

    full_parquet = interim / "criteo.parquet"
    if not full_parquet.exists():
        csv_to_parquet(gz_path if gz_path.exists() else plain_path, full_parquet)

    if not percent10:
        return full_parquet

    sample_parquet = interim / "criteo10.parquet"
    if not sample_parquet.exists():
        import polars as pl

        columns = [f"f{i}" for i in range(12)] + ["treatment", "conversion", "visit", "exposure"]
        lazy = pl.scan_parquet(str(full_parquet)).select(columns)
        lazy = lazy.with_columns(
            pl.struct(columns).hash(seed=42).alias("_sample_hash")
        ).with_columns(
            pl.col("_sample_hash").rank(method="ordinal").over(["treatment", "visit"]).alias("_rank")
        )
        sizes = (
            pl.scan_parquet(str(full_parquet))
            .group_by(["treatment", "visit"])
            .len(name="_stratum_n")
            .with_columns((pl.col("_stratum_n") * 0.10).ceil().alias("_sample_n"))
        )
        sampled = (
            lazy.join(sizes, on=["treatment", "visit"])
            .filter(pl.col("_rank") <= pl.col("_sample_n"))
            .drop("_sample_hash", "_rank", "_stratum_n", "_sample_n")
        )
        sampled.sink_parquet(str(sample_parquet), compression="zstd")
    return sample_parquet


def load_criteo_frame(
    percent10: bool = True,
    data_home: Optional[Path] = None,
    interim_home: Optional[Path] = None,
    download_if_missing: bool = True,
    sample_frac: Optional[float] = None,
    random_state: int = 42,
) -> pd.DataFrame:
    """Nạp Criteo cho EDA.

    Mặc định dùng mẫu phân tầng 10% tạo từ bản Criteo v2.1 hiện hành.
    Có thể lấy thêm mẫu phân tầng theo treatment × visit theo G-24.11.26 Mục 3.3.
    Can thiệp chính là `treatment` (ITT: tham gia đấu giá RTB), không dùng
    `exposure` (thắng đấu giá, không còn thuần ngẫu nhiên).
    """
    parquet_path = ensure_criteo_parquet(
        percent10=percent10,
        data_home=data_home,
        interim_home=interim_home,
        download_if_missing=download_if_missing,
    )
    df = pd.read_parquet(parquet_path)
    df["treatment"] = df["treatment"].astype(int)
    df["group"] = np.where(df["treatment"] == 1, "treatment", "control")
    if sample_frac is not None and sample_frac < 1.0:
        df = stratified_sample(
            df,
            stratify_cols=["treatment", "visit"],
            frac=sample_frac,
            random_state=random_state,
        )
    return df


def criteo_feature_columns() -> list[str]:
    return [f"f{i}" for i in range(12)]
