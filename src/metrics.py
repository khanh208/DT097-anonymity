"""Chỉ số privacy: k-anonymity, l-diversity, t-closeness, equivalence-class risk."""
import numpy as np
import pandas as pd


def class_sizes(df: pd.DataFrame, qi: list) -> pd.Series:
    return df.groupby(qi, sort=False).size()


def k_anonymity(df, qi) -> int:
    return int(class_sizes(df, qi).min()) if len(df) else 0


def l_diversity(df, qi, sensitive) -> pd.Series:
    """Distinct l-diversity của từng equivalence class."""
    return df.groupby(qi, sort=False)[sensitive].nunique()


def t_closeness(df, qi, sensitive) -> pd.Series:
    """EMD giữa phân phối sensitive trong từng class và toàn bộ bảng.

    Với thuộc tính phân loại, khoảng cách giữa 2 giá trị bất kỳ = 1
    (equal ground distance, Li et al. 2007) nên EMD = 1/2 * sum|p_i - q_i|.
    """
    overall = df[sensitive].value_counts(normalize=True)
    per_class = (df.groupby(qi, sort=False)[sensitive]
                 .value_counts(normalize=True).unstack(fill_value=0.0))
    per_class = per_class.reindex(columns=overall.index, fill_value=0.0)
    return 0.5 * (per_class - overall).abs().sum(axis=1)


def privacy_report(df: pd.DataFrame, qi: list, sensitive: str, risk_threshold=0.2) -> dict:
    """Tổng hợp các chỉ số privacy cho một bảng dữ liệu."""
    sizes = class_sizes(df, qi)
    l = l_diversity(df, qi, sensitive)
    t = t_closeness(df, qi, sensitive)
    n = len(df)
    record_size = sizes.repeat(sizes.values)        # kích thước class của từng record
    return {
        "records": n,
        "equivalence_classes": len(sizes),
        "k_anonymity": int(sizes.min()),
        "avg_class_size": n / len(sizes),
        "unique_records_pct": 100 * float((sizes == 1).sum()) / n,
        # prosecutor model: risk(record) = 1 / |class|
        "max_reid_risk": float(1 / sizes.min()),
        "avg_reid_risk": float(len(sizes) / n),
        f"records_risk_gt_{risk_threshold}_pct": 100 * float((1 / record_size > risk_threshold).sum()) / n,
        "l_diversity_min": int(l.min()),
        "classes_l1_pct": 100 * float((l == 1).mean()),
        "records_in_l1_classes_pct": 100 * float(sizes[l == 1].sum()) / n,
        "t_closeness_max": float(t.max()),
        "t_closeness_weighted_mean": float(np.average(t, weights=sizes.reindex(t.index))),
    }
