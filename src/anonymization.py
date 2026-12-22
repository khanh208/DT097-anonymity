"""Cây phân cấp tổng quát hóa, xóa record (suppression) và 2 phương pháp ẩn danh:

* manual  (Thủ công): mức tổng quát hóa cố định (theo Project Brief) + xóa record vi phạm.
* lattice (Lattice) : thử toàn bộ lưới các mức tổng quát hóa (full-domain generalization),
                      chọn phương án mất thông tin ít nhất mà vẫn thỏa k (và l) với
                      tỉ lệ xóa <= max_suppression.
"""
import itertools
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

SUPPRESSED = "*"

# ---------------------------------------------------------------- hierarchies
_EDU_L1 = {
    **{v: "Below-HS" for v in ["Preschool", "1st-4th", "5th-6th", "7th-8th",
                               "9th", "10th", "11th", "12th"]},
    "HS-grad": "HS-grad",
    "Some-college": "Some-college/Assoc", "Assoc-acdm": "Some-college/Assoc",
    "Assoc-voc": "Some-college/Assoc",
    "Bachelors": "Bachelors",
    "Masters": "Graduate", "Prof-school": "Graduate", "Doctorate": "Graduate",
}
_EDU_L2 = {"Below-HS": "Below-HS", "HS-grad": "HS/College",
           "Some-college/Assoc": "HS/College", "Bachelors": "Higher-Education",
           "Graduate": "Higher-Education"}

_MARITAL_L1 = {
    "Married-civ-spouse": "Married", "Married-AF-spouse": "Married",
    "Married-spouse-absent": "Married", "Never-married": "Never-married",
    "Divorced": "Previously-married", "Separated": "Previously-married",
    "Widowed": "Previously-married",
}

_OCC_L1 = {
    **{v: "White-collar" for v in ["Exec-managerial", "Prof-specialty",
                                   "Adm-clerical", "Sales", "Tech-support"]},
    **{v: "Blue-collar" for v in ["Craft-repair", "Machine-op-inspct",
                                  "Handlers-cleaners", "Transport-moving",
                                  "Farming-fishing"]},
    **{v: "Service/Military" for v in ["Other-service", "Priv-house-serv",
                                       "Protective-serv", "Armed-Forces"]},
}

_COUNTRY_L1 = {
    **{v: "North-America" for v in ["United-States", "Canada",
                                    "Outlying-US(Guam-USVI-etc)"]},
    **{v: "Latin-America" for v in ["Columbia", "Cuba", "Dominican-Republic",
                                    "Ecuador", "El-Salvador", "Guatemala", "Haiti",
                                    "Honduras", "Jamaica", "Mexico", "Nicaragua",
                                    "Peru", "Puerto-Rico", "Trinadad&Tobago"]},
    **{v: "Europe" for v in ["England", "France", "Germany", "Greece",
                             "Holand-Netherlands", "Hungary", "Ireland", "Italy",
                             "Poland", "Portugal", "Scotland", "Yugoslavia"]},
    **{v: "Asia" for v in ["Cambodia", "China", "Hong", "India", "Iran", "Japan",
                           "Laos", "Philippines", "South", "Taiwan", "Thailand",
                           "Vietnam"]},
}
_COUNTRY_L2 = {"North-America": "North-America", "Latin-America": "Other",
               "Europe": "Other", "Asia": "Other"}

AGE_WIDTHS = [1, 5, 10, 20, None]  # None = "*"


def _chain(*maps):
    def f(v):
        for m in maps:
            v = m.get(v, v)
        return v
    return f


# Với mỗi QI: danh sách hàm leaf -> nhãn ở level 0..max (level max = "*")
CAT_HIERARCHIES = {
    "sex": [lambda v: v, lambda v: SUPPRESSED],
    "education": [lambda v: v, _chain(_EDU_L1), _chain(_EDU_L1, _EDU_L2),
                  lambda v: SUPPRESSED],
    "marital_status": [lambda v: v, _chain(_MARITAL_L1), lambda v: SUPPRESSED],
    "occupation": [lambda v: v, _chain(_OCC_L1), lambda v: SUPPRESSED],
    "native_country": [lambda v: v, _chain(_COUNTRY_L1),
                       _chain(_COUNTRY_L1, _COUNTRY_L2), lambda v: SUPPRESSED],
}


def n_levels(col: str) -> int:
    return len(AGE_WIDTHS) if col == "age" else len(CAT_HIERARCHIES[col])


def _age_interval(age: np.ndarray, width):
    if width is None:
        return None
    lo = (age // width) * width
    return lo, lo + width - 1


def generalize_column(values: pd.Series, col: str, level: int) -> pd.Series:
    if col == "age":
        width = AGE_WIDTHS[level]
        if width is None:
            return pd.Series(SUPPRESSED, index=values.index)
        if width == 1:
            return values.astype(str)
        lo, hi = _age_interval(values.to_numpy(), width)
        return pd.Series([f"{a}-{b}" for a, b in zip(lo, hi)], index=values.index)
    fn = CAT_HIERARCHIES[col][level]
    mapping = {v: fn(v) for v in values.unique()}
    return values.map(mapping)


def generalize(df: pd.DataFrame, levels: dict) -> pd.DataFrame:
    out = df.copy()
    for col, lvl in levels.items():
        out[col] = generalize_column(df[col], col, lvl)
    return out


# ---------------------------------------------------------------- info loss
def column_loss(values: pd.Series, col: str, level: int, domain: pd.Series) -> np.ndarray:
    """Loss Metric (Iyengar 2002) theo từng record, trong [0, 1].

    * age (số): (độ rộng khoảng - 1) / (max - min)
    * phân loại: (số giá trị lá bị gộp - 1) / (|domain| - 1)
    """
    if level == 0:
        return np.zeros(len(values))
    if col == "age":
        amin, amax = domain.min(), domain.max()
        width = AGE_WIDTHS[level]
        if width is None:
            return np.ones(len(values))
        lo, hi = _age_interval(values.to_numpy(), width)
        lo, hi = np.maximum(lo, amin), np.minimum(hi, amax)
        return (hi - lo) / (amax - amin)
    leaves = pd.Series(domain.unique())
    if len(leaves) == 1:  # domain chỉ có 1 giá trị -> tổng quát hóa không mất gì
        return np.zeros(len(values))
    gen_leaves = generalize_column(leaves, col, level)
    group_size = gen_leaves.value_counts()
    leaf_loss = {leaf: (group_size[g] - 1) / (len(leaves) - 1)
                 for leaf, g in zip(leaves, gen_leaves)}
    return values.map(leaf_loss).to_numpy(dtype=float)


def _weight_list(qi: list, weights) -> list:
    """Trọng số từng QI cho LM (None = các cột như nhau)."""
    return [1.0] * len(qi) if weights is None else [float(weights[c]) for c in qi]


def information_loss(df: pd.DataFrame, qi: list, levels: dict, domain_df: pd.DataFrame,
                     n_suppressed: int = 0, weights: dict | None = None) -> float:
    """LM trung bình (có trọng số nếu truyền weights) trên mọi ô QI;
    record bị suppress tính loss = 1."""
    if len(df) == 0:
        return 1.0
    per_record = np.average([column_loss(df[c], c, levels[c], domain_df[c]) for c in qi],
                            axis=0, weights=_weight_list(qi, weights))
    total = len(df) + n_suppressed
    return float((per_record.sum() + n_suppressed) / total)


# ---------------------------------------------------------------- suppression
def class_t(codes: np.ndarray, s_codes: np.ndarray, n_classes: int, q: np.ndarray):
    """(số giá trị nhạy cảm khác nhau, t-closeness) của từng class.

    codes: mã class của từng record; s_codes: mã giá trị nhạy cảm;
    q: phân phối giá trị nhạy cảm của toàn bảng gốc.
    t = EMD với khoảng cách bằng nhau = 1/2 * sum|p_i - q_i|.
    """
    n_s = len(q)
    pc = np.bincount(codes * n_s + s_codes, minlength=n_classes * n_s).reshape(n_classes, n_s)
    size = pc.sum(axis=1, keepdims=True)
    t = 0.5 * np.abs(pc / size - q).sum(axis=1)
    return (pc > 0).sum(axis=1), t


def violating_mask(gen: pd.DataFrame, qi: list, sensitive: str, k: int, l: int,
                   t: float | None = None, q: pd.Series | None = None) -> pd.Series:
    """True cho record thuộc equivalence class vi phạm k, l hoặc t.

    q: phân phối nhạy cảm của bảng gốc (mặc định: của chính `gen`).
    """
    grp = gen.groupby(qi, sort=False)[sensitive]
    size = grp.transform("size")
    distinct = grp.transform("nunique")
    bad = (size < k) | (distinct < l)
    if t is not None:
        q = gen[sensitive].value_counts(normalize=True) if q is None else q
        gid = gen.groupby(qi, sort=False).ngroup().to_numpy()
        s_codes = pd.Categorical(gen[sensitive], categories=q.index).codes.astype(np.int64)
        _, tc = class_t(gid, s_codes, gid.max() + 1, q.to_numpy())
        bad |= pd.Series(tc[gid] > t + 1e-12, index=gen.index)
    return bad


@dataclass
class AnonResult:
    method: str
    levels: dict
    released: pd.DataFrame          # dữ liệu đã ẩn danh (đã bỏ record bị suppress)
    kept_index: pd.Index            # index (trong df gốc) của record được giữ lại
    n_suppressed: int
    info_loss: float
    runtime_s: float
    nodes_evaluated: int = 1
    extra: dict = field(default_factory=dict)


def apply_levels(df, qi, sensitive, levels, k, l=1, method="manual",
                 t=None, weights=None) -> AnonResult:
    t0 = time.perf_counter()
    gen = generalize(df, levels)
    q = df[sensitive].value_counts(normalize=True)
    bad = violating_mask(gen, qi, sensitive, k, l, t, q)
    released = gen[~bad]
    loss = information_loss(df.loc[released.index], qi, levels, df, int(bad.sum()), weights)
    return AnonResult(method, dict(levels), released, released.index, int(bad.sum()),
                      loss, time.perf_counter() - t0)


# Mức tổng quát hóa cố định theo ví dụ trong Project Brief
MANUAL_LEVELS = {"age": 2, "sex": 0, "education": 2, "marital_status": 1,
                 "occupation": 1, "native_country": 1}


def manual_anonymize(df, qi, sensitive, k, l=1) -> AnonResult:
    return apply_levels(df, qi, sensitive, MANUAL_LEVELS, k, l, method="manual")


def lattice_anonymize(df, qi, sensitive, k, l=1, max_suppression=0.05,
                      record_nodes=False, t=None, weights=None) -> AnonResult:
    """Duyệt toàn bộ lưới tổng quát hóa, trả về node có info loss nhỏ nhất.

    t: ngưỡng t-closeness (None = không ràng buộc) — phần cuối kỳ.
    weights: trọng số từng QI trong LM (None = như nhau) — phần cuối kỳ.
    record_nodes=True: lưu (levels, số record bị xóa, loss, hợp lệ?) của mọi node
    vào res.extra["nodes"] để giải thích quá trình chọn (demo chi tiết).
    """
    t0 = time.perf_counter()
    n = len(df)
    q = df[sensitive].value_counts(normalize=True)
    s_codes = pd.Categorical(df[sensitive], categories=q.index).codes.astype(np.int64)
    w = _weight_list(qi, weights)

    # Tiền tính: mã số nguyên + loss từng record cho mọi (cột, level)
    codes, losses = {}, {}
    for c in qi:
        for lvl in range(n_levels(c)):
            g = generalize_column(df[c], c, lvl)
            codes[c, lvl] = pd.factorize(g)[0].astype(np.int64)
            losses[c, lvl] = column_loss(df[c], c, lvl, df[c])

    best = None
    evaluated = 0
    nodes = []
    for combo in itertools.product(*[range(n_levels(c)) for c in qi]):
        evaluated += 1
        key = np.zeros(n, dtype=np.int64)
        for c, lvl in zip(qi, combo):
            key = key * (codes[c, lvl].max() + 1) + codes[c, lvl]
        _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
        size = cnt[inv]
        bad = size < k
        if l > 1 or t is not None:
            distinct, tc = class_t(inv.astype(np.int64), s_codes, len(cnt), q.to_numpy())
            bad |= distinct[inv] < l
            if t is not None:
                bad |= tc[inv] > t + 1e-12
        n_sup = int(bad.sum())
        feasible = n_sup <= max_suppression * n
        if not feasible and not record_nodes:
            continue
        per_record = np.average([losses[c, lvl] for c, lvl in zip(qi, combo)], axis=0, weights=w)
        loss = float((per_record[~bad].sum() + n_sup) / n)
        if record_nodes:
            nodes.append((dict(zip(qi, combo)), n_sup, loss, feasible))
        if feasible and (best is None or loss < best[0]):
            best = (loss, combo)

    if best is None:
        raise ValueError(f"Không có node nào thỏa k={k}, l={l}, t={t} với suppression <= {max_suppression}")
    levels = dict(zip(qi, best[1]))
    res = apply_levels(df, qi, sensitive, levels, k, l, method="lattice", t=t, weights=weights)
    res.runtime_s = time.perf_counter() - t0
    res.nodes_evaluated = evaluated
    if record_nodes:
        res.extra["nodes"] = nodes
    return res
