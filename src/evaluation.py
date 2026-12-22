"""Đánh giá ngoài privacy metric: tấn công liên kết (re-identification)
và utility task (phân loại income)."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder

from .anonymization import generalize


def linkage_attack(original: pd.DataFrame, released: pd.DataFrame, levels: dict,
                   qi: list, sensitive: str, n_targets: int, seed: int) -> dict:
    """Attacker biết QI gốc của nạn nhân + biết hierarchy (công khai).

    * Re-identification: nạn nhân ở trong bảng phát hành -> xác suất đoán đúng
      = 1 / số record khớp; bị suppress -> 0.
    * Attribute inference: đoán income = giá trị chiếm đa số trong nhóm khớp.
      Nhóm khớp đồng nhất (l = 1) -> attacker biết chắc income dù không biết
      đó là ai (tương ứng tri thức de dicto trong bài báo).
    """
    rng = np.random.default_rng(seed)
    targets = original.loc[rng.choice(original.index, size=n_targets, replace=False)]
    # levels: dict mức tổng quát hóa (Thủ công/Lattice) hoặc hàm ánh xạ QI gốc
    # -> nhãn đã làm mờ (Mondrian: vùng chứa nạn nhân)
    gen_targets = levels(targets) if callable(levels) else generalize(targets, levels)

    grp = released.groupby(qi, sort=False)[sensitive]
    majority = (released.groupby(qi + [sensitive], sort=False).size().rename("n").reset_index()
                .sort_values("n", ascending=False, kind="stable").drop_duplicates(qi)
                .set_index(qi)[sensitive].rename("majority"))
    stats = pd.concat([grp.size().rename("matches"), majority,
                       grp.nunique().rename("distinct")], axis=1).reset_index()
    joined = gen_targets[qi + [sensitive]].reset_index().merge(stats, on=qi, how="left")
    joined["matches"] = joined["matches"].fillna(0).astype(int)
    in_release = joined["index"].isin(released.index).to_numpy()

    success = np.where(in_release & (joined["matches"] > 0), 1 / joined["matches"].clip(lower=1), 0.0)
    global_major = released[sensitive].mode().iloc[0]
    guess = joined["majority"].fillna(global_major)
    certain = (joined["distinct"] == 1) & (joined["matches"] > 0)
    return {
        "targets": n_targets,
        "unique_reid_pct": 100 * float((in_release & (joined["matches"] == 1)).mean()),
        "avg_reid_success_prob": float(success.mean()),
        "median_matches": float(joined["matches"].median()),
        "attr_inference_acc_pct": 100 * float((guess == joined[sensitive]).mean()),
        "attr_certain_pct": 100 * float(certain.mean()),
        "attr_certain_correct_pct": 100 * float((certain & (guess == joined[sensitive])).mean()),
    }


def utility_task(original: pd.DataFrame, released: pd.DataFrame, qi: list,
                 sensitive: str, seed: int, positive=">50K") -> dict:
    """Huấn luyện Logistic Regression dự đoán income chỉ từ QI.

    Tách train/test trên index của dữ liệu gốc (cùng seed cho mọi phương pháp),
    sau đó chỉ dùng các record còn lại trong bảng phát hành.
    """
    train_idx, test_idx = train_test_split(original.index, test_size=0.3, random_state=seed,
                                           stratify=original[sensitive])
    tr = released.loc[released.index.intersection(train_idx)]
    te = released.loc[released.index.intersection(test_idx)]
    enc = OneHotEncoder(handle_unknown="ignore")
    Xtr = enc.fit_transform(tr[qi].astype(str))
    Xte = enc.transform(te[qi].astype(str))
    ytr, yte = (tr[sensitive] == positive).astype(int), (te[sensitive] == positive).astype(int)
    model = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
    proba = model.predict_proba(Xte)[:, 1]
    pred = (proba >= 0.5).astype(int)
    return {
        "train_rows": len(tr), "test_rows": len(te),
        "accuracy": accuracy_score(yte, pred),
        "f1_gt50k": f1_score(yte, pred),
        "roc_auc": roc_auc_score(yte, proba),
    }


def column_importance(original: pd.DataFrame, qi: list, sensitive: str, seeds,
                      floor: float = 0.05) -> tuple[dict, dict]:
    """Trọng số QI cho LM có trọng số, đo theo mục đích sử dụng (dự đoán income).

    Mức quan trọng của cột c = độ chính xác giảm bao nhiêu khi bỏ cột c
    (trung bình các seed). Trọng số = mức quan trọng chuẩn hóa về tổng 1, mỗi
    cột ít nhất `floor` để không cột nào bị coi là "làm mờ miễn phí".
    Trả về (trọng số, độ chính xác khi bỏ từng cột).
    """
    base = np.mean([utility_task(original, original, qi, sensitive, s)["accuracy"] for s in seeds])
    acc_drop = {}
    for c in qi:
        rest = [x for x in qi if x != c]
        acc_drop[c] = float(np.mean([utility_task(original, original, rest, sensitive, s)["accuracy"]
                                     for s in seeds]))
    drop = {c: max(base - a, 0.0) for c, a in acc_drop.items()}
    total = sum(drop.values()) or 1.0
    w = {c: drop[c] / total for c in qi}
    w = {c: max(v, floor) for c, v in w.items()}
    s = sum(w.values())
    return {c: v / s for c, v in w.items()}, {"base": float(base), **acc_drop}
