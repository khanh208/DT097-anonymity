"""Mondrian (LeFevre et al. 2006) — làm mờ cục bộ đa chiều, phần cuối kỳ.

Khác Lattice (mọi record dùng chung một mức tổng quát hóa), Mondrian chia đôi
dữ liệu đệ quy: mỗi lần chọn cột có miền rộng nhất trong vùng hiện tại, cắt tại
trung vị, chỉ cắt khi CẢ HAI nửa vẫn thỏa k, l (và t nếu có). Vùng không cắt
được nữa thành một equivalence class; nhãn của nó là khoảng/tập giá trị trong vùng.

* Cột số (age): khoảng [min, max] thực tế của vùng.
* Cột phân loại: các giá trị lá được xếp theo thứ tự cây phân cấp (giá trị cùng
  nhánh nằm cạnh nhau) rồi xử lý như cột có thứ tự, nên mỗi vùng là một đoạn lá
  liền nhau; nhãn = tên nút trong cây nếu đoạn trùng một nút, ngược lại là tập lá.
* Không xóa record: gốc (toàn bảng) luôn thỏa k, l, t, mọi lần cắt đều giữ ràng buộc.
"""
import time

import numpy as np
import pandas as pd

from .anonymization import CAT_HIERARCHIES, SUPPRESSED, AnonResult, class_t


def _leaf_order(values: pd.Series, col: str) -> list:
    """Thứ tự lá theo cây phân cấp: sắp theo nhãn mức cao -> thấp."""
    leaves = list(values.unique())
    fns = CAT_HIERARCHIES[col][1:-1]      # các mức trung gian (bỏ lá và "*")
    return sorted(leaves, key=lambda v: tuple(f(v) for f in reversed(fns)) + (v,))


def _cat_label(order: list, lo: int, hi: int, col: str) -> str:
    seg = order[lo:hi + 1]
    if len(seg) == 1:
        return seg[0]
    if len(seg) == len(order):
        return SUPPRESSED
    for f in CAT_HIERARCHIES[col][1:-1]:          # trùng đúng một nút trong cây?
        groups = {f(v) for v in seg}
        if len(groups) == 1 and sum(f(v) == next(iter(groups)) for v in order) == len(seg):
            return next(iter(groups))
    return "{" + ",".join(seg) + "}"


def mondrian_anonymize(df: pd.DataFrame, qi: list, sensitive: str, k: int, l: int = 1,
                       t: float | None = None, weights: dict | None = None) -> AnonResult:
    t0 = time.perf_counter()
    n = len(df)
    q = df[sensitive].value_counts(normalize=True)
    s_codes = pd.Categorical(df[sensitive], categories=q.index).codes.astype(np.int64)
    qv = q.to_numpy()

    # Mã hóa mỗi QI thành số nguyên có thứ tự + độ rộng miền để chuẩn hóa
    X, span, orders = {}, {}, {}
    for c in qi:
        if c == "age":
            X[c] = df[c].to_numpy(dtype=np.int64)
            span[c] = float(X[c].max() - X[c].min())
        else:
            orders[c] = _leaf_order(df[c], c)
            rank = {v: i for i, v in enumerate(orders[c])}
            X[c] = df[c].map(rank).to_numpy(dtype=np.int64)
            span[c] = float(len(orders[c]) - 1)

    def allowed(idx: np.ndarray) -> bool:
        if len(idx) < k:
            return False
        if l <= 1 and t is None:
            return True
        distinct, tc = class_t(np.zeros(len(idx), dtype=np.int64), s_codes[idx], 1, qv)
        return distinct[0] >= l and (t is None or tc[0] <= t + 1e-12)

    final, stack = [], [np.arange(n)]
    while stack:
        idx = stack.pop()
        # thử các cột theo độ rộng chuẩn hóa giảm dần
        widths = {c: (X[c][idx].max() - X[c][idx].min()) / span[c] if span[c] else 0.0 for c in qi}
        split = False
        for c in sorted(qi, key=lambda c: -widths[c]):
            if widths[c] == 0:
                break
            v = np.sort(X[c][idx])
            med = v[(len(v) - 1) // 2]
            left = X[c][idx] <= med
            if left.all():                    # trung vị = max -> cắt ngay dưới max
                left = X[c][idx] < med
            li, ri = idx[left], idx[~left]
            if len(li) and len(ri) and allowed(li) and allowed(ri):
                stack += [li, ri]
                split = True
                break
        if not split:
            final.append(idx)

    # Gán nhãn vùng + tính LM từng record
    released = df.copy()
    class_id = np.empty(n, dtype=np.int64)
    w = np.array([1.0 if weights is None else float(weights[c]) for c in qi])
    loss_cols = np.zeros((n, len(qi)))
    labels = {c: np.empty(n, dtype=object) for c in qi}
    for gid, idx in enumerate(final):
        class_id[idx] = gid
        for j, c in enumerate(qi):
            lo, hi = int(X[c][idx].min()), int(X[c][idx].max())
            if c == "age":
                full = lo == X[c].min() and hi == X[c].max()
                labels[c][idx] = SUPPRESSED if full else (str(lo) if lo == hi else f"{lo}-{hi}")
            else:
                labels[c][idx] = _cat_label(orders[c], lo, hi, c)
            loss_cols[idx, j] = (hi - lo) / span[c] if span[c] else 0.0
    for c in qi:
        released[c] = labels[c]
    info_loss = float(np.average(loss_cols, axis=1, weights=w).mean())

    res = AnonResult("mondrian", {}, released, released.index, 0, info_loss,
                     time.perf_counter() - t0, nodes_evaluated=len(final))
    res.extra["class_id"] = class_id
    res.extra["loss_cols"] = loss_cols        # LM từng record x từng QI (để tính LM có/không trọng số)
    return res
