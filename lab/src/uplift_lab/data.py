"""Nạp, kiểm tra và phân chia dữ liệu thử nghiệm ngẫu nhiên có đối chứng.

X5 dùng CSV RetailHero đã tải từ ODS.ai; Criteo dùng bản chính thức trên
Hugging Face. Nguồn được băm SHA-256 trước khi chuyển sang Parquet.
"""

from __future__ import annotations

from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
from typing import Dict, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklift.datasets import fetch_hillstrom

X5_EXPECTED_ROWS = {"clients.csv": 400_162, "purchases.csv": 45_786_568, "uplift_train.csv": 200_039}
X5_SHA256 = {
    "clients.csv": "0135e7a3dfb2174c0fff4033cc895c070794e3c19bf5a6b2a685f4acde32e7ba",
    "purchases.csv": "a9e132e3dde95655a0074622bb93af0616b7c4f047e71c4ce7322e2fe6d262c1",
    "uplift_train.csv": "ae3dc4c17e98426fa4233fa03421328d259b8720e56ad0380b260ca2edd19bd4",
}
CRITEO_REPO_ID = "criteo/criteo-uplift"
CRITEO_FILENAME = "criteo-research-uplift-v2.1.csv.gz"
CRITEO_EXPECTED_ROWS = 13_979_592
# SHA-256 of the official v2.1 CSV.GZ recorded in docs/data-cards/criteo.md.
CRITEO_SHA256 = "2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc"


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    """Tính SHA-256 theo luồng cho cả các tệp lớn."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _record_source(path: Path, dataset_dir: Path, expected_sha256: Optional[str] = None,
                   revision: Optional[str] = None) -> str:
    digest = sha256_file(path)
    if expected_sha256 and digest.lower() != expected_sha256.lower():
        raise ValueError(f"SHA-256 mismatch for {path.name}: {digest}")
    manifest_path = dataset_dir / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    previous = manifest.get(path.name, {})
    previous_sha256 = previous.get("sha256")
    if previous_sha256 and previous_sha256.lower() != digest.lower():
        raise ValueError(
            f"{path.name} changed since it was first recorded: expected {previous_sha256}, "
            f"found {digest}. Remove the local manifest only after verifying a new source version."
        )
    previous_revision = manifest.get(path.name, {}).get("revision")
    manifest[path.name] = {
        "sha256": digest,
        "bytes": path.stat().st_size,
        "revision": revision or previous_revision,
        "recorded_at_utc": previous.get("recorded_at_utc") or datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return digest


def _verify_manifest_sha256(dataset_dir: Path, filename: str, expected_sha256: str) -> None:
    """Xác minh checksum nguồn đã ghi khi chỉ còn bản Parquet cache cục bộ."""
    manifest_path = dataset_dir / "source_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Cannot verify cached data: {manifest_path} is missing. Keep the official "
            "source file available or download it again to verify its SHA-256."
        )
    manifest = json.loads(manifest_path.read_text())
    recorded_sha256 = manifest.get(filename, {}).get("sha256")
    if not recorded_sha256:
        raise ValueError(
            f"Cannot verify cached data: {filename} has no SHA-256 in {manifest_path}."
        )
    if recorded_sha256.lower() != expected_sha256.lower():
        raise ValueError(
            f"Recorded SHA-256 mismatch for {filename}: expected {expected_sha256}, "
            f"found {recorded_sha256}."
        )


def default_raw_dir() -> Path:
    """Thư mục dữ liệu gốc mặc định của repo (không commit)."""
    return Path(__file__).resolve().parents[3] / "data" / "raw"


def default_interim_dir() -> Path:
    """Thư mục dữ liệu trung gian Parquet mặc định của repo (không commit)."""
    return Path(__file__).resolve().parents[3] / "data" / "interim"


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
    download_if_missing: bool = False,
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
    mapping = {"uplift_train.csv": "train.parquet", "clients.csv": "clients.parquet",
               "purchases.csv": "purchases.parquet"}
    import polars as pl
    for filename, expected_rows in X5_EXPECTED_ROWS.items():
        source = raw / filename
        if not source.exists():
            raise FileNotFoundError(
                f"Missing {source}. Extract the three CSV files from retailhero-uplift.zip "
                "downloaded from ODS.ai."
            )
        _record_source(source, raw, expected_sha256=X5_SHA256[filename])
        actual_rows = pl.scan_csv(str(source)).select(pl.len()).collect().item()
        if actual_rows != expected_rows:
            raise ValueError(f"{filename}: expected {expected_rows:,} rows, found {actual_rows:,}.")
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
    raw = Path(data_home) if data_home else default_raw_dir() / "criteo"
    interim = Path(interim_home) if interim_home else default_interim_dir() / "criteo"
    raw.mkdir(parents=True, exist_ok=True)
    interim.mkdir(parents=True, exist_ok=True)

    gz_path = raw / CRITEO_FILENAME
    full_parquet = interim / "criteo_huggingface_v2.1.parquet"
    expected_columns = [f"f{i}" for i in range(12)] + ["treatment", "conversion", "visit", "exposure"]
    revision = None
    source = gz_path
    if source.exists():
        # Always verify the official compressed source, even if Parquet is cached.
        _record_source(source, raw, expected_sha256=CRITEO_SHA256)
    elif full_parquet.exists():
        _verify_manifest_sha256(raw, CRITEO_FILENAME, CRITEO_SHA256)
    if not full_parquet.exists():
        if not gz_path.exists():
            if not download_if_missing:
                raise FileNotFoundError(
                    f"Criteo data missing: {gz_path}. Install huggingface-hub in the active "
                    "Jupyter kernel environment, restart the kernel, and rerun."
                )
            try:
                from huggingface_hub import HfApi, hf_hub_download
            except ModuleNotFoundError as exc:
                if exc.name != "huggingface_hub":
                    raise
                raise ModuleNotFoundError(
                    "The active Python environment does not have huggingface-hub installed. "
                    "From the repository root, run `conda env update -f environment.yml` "
                    "or activate uplift-promotion-dsr and run "
                    "`python -m pip install 'huggingface-hub>=0.24.0'`. Then restart the "
                    "Jupyter kernel and rerun this cell."
                ) from exc
            try:
                info = HfApi().dataset_info(CRITEO_REPO_ID, files_metadata=True)
                revision = info.sha
                remote_file = next(item for item in info.siblings if item.rfilename == CRITEO_FILENAME)
                if remote_file.lfs is not None:
                    hub_sha256 = remote_file.lfs.sha256
                    if hub_sha256.lower() != CRITEO_SHA256:
                        raise ValueError(
                            "The official Hugging Face file checksum differs from the "
                            f"pinned data-card checksum: expected {CRITEO_SHA256}, found {hub_sha256}."
                        )
                hf_hub_download(
                    repo_id=CRITEO_REPO_ID,
                    repo_type="dataset",
                    filename=CRITEO_FILENAME,
                    revision=revision,
                    local_dir=str(raw),
                )
            except Exception as exc:
                raise RuntimeError(
                    "Could not download Criteo from the official Hugging Face dataset "
                    f"(repo={CRITEO_REPO_ID}, file={CRITEO_FILENAME}, revision={revision!r}). "
                    f"Underlying error: {type(exc).__name__}: {exc}. "
                    "Check Hugging Face connectivity, repository access, and the "
                    "huggingface_hub version."
                ) from exc
        source = gz_path
        if not source.exists():
            raise FileNotFoundError(f"Hugging Face download completed without creating {gz_path}.")
        _record_source(source, raw, expected_sha256=CRITEO_SHA256, revision=revision)
        csv_to_parquet(source, full_parquet)
        import polars as pl
        actual_rows = pl.scan_parquet(str(full_parquet)).select(pl.len()).collect().item()
        if actual_rows != CRITEO_EXPECTED_ROWS:
            full_parquet.unlink(missing_ok=True)
            raise ValueError(
                f"Criteo v2.1 expected {CRITEO_EXPECTED_ROWS:,} rows, found {actual_rows:,}."
            )
    else:
        import polars as pl
        actual_rows = pl.scan_parquet(str(full_parquet)).select(pl.len()).collect().item()
        if actual_rows != CRITEO_EXPECTED_ROWS:
            raise ValueError(
                f"Criteo v2.1 expected {CRITEO_EXPECTED_ROWS:,} rows, found {actual_rows:,}."
            )
    import polars as pl
    actual_columns = pl.scan_parquet(str(full_parquet)).collect_schema().names()
    if actual_columns != expected_columns:
        full_parquet.unlink(missing_ok=True)
        raise ValueError(f"Unexpected Criteo columns: {actual_columns}")

    if not percent10:
        return full_parquet

    sample_parquet = interim / "criteo_sklift10.parquet"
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
