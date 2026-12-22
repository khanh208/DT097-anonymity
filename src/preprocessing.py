"""Đọc và làm sạch UCI Adult (adult.data + adult.test = 48,842 dòng)."""
from pathlib import Path

import pandas as pd

COLUMNS = [
    "age", "workclass", "fnlwgt", "education", "education_num",
    "marital_status", "occupation", "relationship", "race", "sex",
    "capital_gain", "capital_loss", "hours_per_week", "native_country", "income",
]

# Quasi-identifiers (QI) và thuộc tính nhạy cảm dùng trong toàn bộ demo
QI = ["age", "sex", "education", "marital_status", "occupation", "native_country"]
SENSITIVE = "income"


def load_raw(raw_dir: Path) -> pd.DataFrame:
    """Ghép adult.data và adult.test; chuẩn hóa nhãn '>50K.' của tập test."""
    parts = []
    for name, skip in [("adult.data", 0), ("adult.test", 1)]:  # dòng đầu adult.test là chú thích
        df = pd.read_csv(raw_dir / name, header=None, names=COLUMNS, skiprows=skip,
                         skipinitialspace=True, na_values="?")
        parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    df["income"] = df["income"].str.rstrip(".")
    return df


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Bỏ dòng thiếu, bỏ dòng trùng hoàn toàn, chỉ giữ QI + sensitive."""
    stats = {"raw_rows": len(df)}
    df = df.dropna(subset=QI + [SENSITIVE] + ["workclass"])
    stats["after_dropna"] = len(df)
    df = df.drop_duplicates()  # trùng trên cả 15 cột (kể cả fnlwgt) => bản ghi lặp thật
    stats["after_dedup"] = len(df)
    df = df[QI + [SENSITIVE]].reset_index(drop=True)
    df["age"] = df["age"].astype(int)
    return df, stats


def load_clean(raw_dir: Path, out_path: Path | None = None) -> tuple[pd.DataFrame, dict]:
    df, stats = clean(load_raw(raw_dir))
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out_path, index=False)
    return df, stats
