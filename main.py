"""DT097 - Demo ẩn danh hóa dữ liệu: đo ban đầu -> ẩn danh -> đo lại -> so sánh.

Chạy:  python main.py              (đầy đủ, gồm khảo sát nhiều mức k)
       python main.py --no-sweep   (chỉ demo chính, nhanh hơn)
"""
import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.anonymization import generalize, lattice_anonymize, manual_anonymize
from src.evaluation import linkage_attack, utility_task
from src.metrics import privacy_report
from src.preprocessing import QI, SENSITIVE, load_clean

ROOT = Path(__file__).parent
RAW, PROCESSED, RESULTS = ROOT / "data/raw", ROOT / "data/processed", ROOT / "results"

# Tên hiển thị của các kịch bản (khóa nội bộ giữ nguyên trong CSV)
TEN = {"before": "Trước", "manual": "Thủ công", "lattice": "Lattice"}


class Tee:
    """In ra màn hình đồng thời ghi vào results/run.log."""
    def __init__(self, path):
        self.file = open(path, "w", encoding="utf-8")
        self.stdout = sys.stdout

    def write(self, s):
        self.stdout.write(s)
        self.file.write(s)

    def flush(self):
        self.stdout.flush()
        self.file.flush()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mean_std(rows: list[dict]) -> dict:
    df = pd.DataFrame(rows)
    out = {}
    for c in df.columns:
        out[c] = df[c].mean()
        if df[c].std() > 0:
            out[c + "_std"] = df[c].std()
    return out


def evaluate(name, df, released, levels, n_sup, info_loss, runtimes, args):
    """Gộp privacy metric + attack + utility (trung bình qua các seed)."""
    rep = privacy_report(released, QI, SENSITIVE)
    attack = mean_std([linkage_attack(df, released, levels, QI, SENSITIVE, args.targets, s)
                       for s in args.seeds])
    util = mean_std([utility_task(df, released, QI, SENSITIVE, s) for s in args.seeds])
    return {"scenario": name, **rep,
            "suppressed_records": n_sup, "suppression_pct": 100 * n_sup / len(df),
            "info_loss_LM": info_loss,
            "runtime_s": float(np.mean(runtimes)), "runtime_s_std": float(np.std(runtimes, ddof=1)) if len(runtimes) > 1 else 0.0,
            **{f"attack_{k}": v for k, v in attack.items()},
            **{f"util_{k}": v for k, v in util.items()},
            "levels": json.dumps(levels)}


def run_method(fn, df, k, l, args, repeats):
    """Chạy anonymization `repeats` lần (thuật toán tất định) để đo runtime ổn định."""
    results = [fn(df, k, l) for _ in range(repeats)]
    return results[0], [r.runtime_s for r in results]


def print_table(rows: list[dict], cols: list[tuple[str, str, str]]):
    names = [TEN.get(r["scenario"], r["scenario"]) for r in rows]
    w = max(len(n) for n in names) + 4
    print(f"{'Chỉ số':<38}" + "".join(f"{n:>{w}}" for n in names))
    for key, label, fmt in cols:
        vals = "".join(f"{format(r[key], fmt):>{w}}" for r in rows)
        print(f"{label:<38}" + vals)


MAIN_COLS = [
    ("records", "Số record được công bố", "d"),
    ("equivalence_classes", "Số equivalence class", "d"),
    ("k_anonymity", "k-anonymity", "d"),
    ("unique_records_pct", "Record duy nhất (%)", ".2f"),
    ("max_reid_risk", "Rủi ro định danh tối đa (1/k)", ".3f"),
    ("avg_reid_risk", "Rủi ro định danh trung bình", ".4f"),
    ("records_risk_gt_0.2_pct", "Record có rủi ro > 0.2 (%)", ".2f"),
    ("l_diversity_min", "l-diversity (min)", "d"),
    ("records_in_l1_classes_pct", "Record trong nhóm l=1 (%)", ".2f"),
    ("t_closeness_max", "t-closeness (max)", ".3f"),
    ("t_closeness_weighted_mean", "t-closeness (TB có trọng số)", ".3f"),
    ("suppression_pct", "Tỉ lệ record bị xóa (%)", ".2f"),
    ("info_loss_LM", "Mất mát thông tin (LM)", ".3f"),
    ("attack_unique_reid_pct", "Tấn công: định danh chắc chắn (%)", ".2f"),
    ("attack_avg_reid_success_prob", "Tấn công: xác suất đoán đúng TB", ".4f"),
    ("attack_attr_certain_pct", "Tấn công: biết chắc income (%)", ".2f"),
    ("util_accuracy", "Hữu ích: độ chính xác", ".4f"),
    ("util_f1_gt50k", "Hữu ích: F1 (>50K)", ".4f"),
    ("util_roc_auc", "Hữu ích: ROC-AUC", ".4f"),
    ("runtime_s", "Thời gian ẩn danh (giây)", ".3f"),
]


def reid_demo(df, results):
    """Minh họa 1 record: kẻ tấn công biết QI gốc, đếm số record khớp trước/sau."""
    sizes = df.groupby(QI).size()
    unique_keys = sizes[sizes == 1].index
    # chọn record duy nhất đầu tiên còn được giữ lại sau mọi phương pháp
    key_of = df[QI].apply(tuple, axis=1)
    for key in unique_keys:
        idx = key_of.index[key_of == key][0]
        if all(idx in r.kept_index for r in results.values()):
            break
    target = df.loc[[idx]]
    print("Kẻ tấn công biết về nạn nhân (QI gốc):")
    print("  " + ", ".join(f"{c}={target.iloc[0][c]}" for c in QI))
    print(f"  -> Trước ẩn danh: khớp {int(sizes[key])} record -> định danh chắc chắn, "
          f"lộ income = {target.iloc[0][SENSITIVE]}")
    for name, res in results.items():
        g = generalize(target, res.levels).iloc[0]
        m = res.released[(res.released[QI] == g[QI]).all(axis=1)]
        dist = m[SENSITIVE].value_counts(normalize=True).mul(100).round(1).to_dict()
        print(f"  -> Sau [{TEN[name]}]: " + ", ".join(f"{c}={g[c]}" for c in QI))
        if len(m) == 0:
            print("     record đã bị xóa -> không khớp record nào")
            continue
        print(f"     khớp {len(m)} record -> xác suất đoán đúng = {1/len(m):.3f}; "
              f"phân phối income trong nhóm: {dist}")


def k_sweep(df, args):
    rows = []
    for l in sorted({1, args.l}):
        for k in args.k_sweep:
            for name, fn in [("manual", lambda d, k, l: manual_anonymize(d, QI, SENSITIVE, k, l)),
                             ("lattice", lambda d, k, l: lattice_anonymize(d, QI, SENSITIVE, k, l, args.max_suppression))]:
                try:
                    res, rt = run_method(fn, df, k, l, args, repeats=1)
                except ValueError as e:
                    print(f"  k={k:<3} l={l} {TEN[name]:<9}: {e}")
                    continue
                row = evaluate(f"{name}_k{k}_l{l}", df, res.released, res.levels,
                               res.n_suppressed, res.info_loss, rt, args)
                row.update(method=name, k=k, l=l)
                rows.append(row)
                print(f"  k={k:<3} l={l} {TEN[name]:<9}: k đạt={row['k_anonymity']:<4} "
                      f"l_min={row['l_diversity_min']} xóa={row['suppression_pct']:5.2f}% "
                      f"LM={row['info_loss_LM']:.3f} độ CX={row['util_accuracy']:.4f} "
                      f"t_max={row['t_closeness_max']:.3f} tg={row['runtime_s']:.2f}s")
    return pd.DataFrame(rows)


def make_figures(sweep: pd.DataFrame, before_sizes, after_sizes, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    for (method, l), g in sweep.groupby(["method", "l"]):
        lbl = f"{TEN[method]} (l={l})"
        axes[0].plot(g["k"], g["info_loss_LM"], marker="o", label=lbl)
        axes[1].plot(g["k"], g["util_accuracy"], marker="o", label=lbl)
        axes[2].plot(g["k"], g["suppression_pct"], marker="o", label=lbl)
    for ax, t in zip(axes, ["Mất mát thông tin (LM)", "Độ chính xác mô hình", "Tỉ lệ record bị xóa (%)"]):
        ax.set_xscale("log")
        ax.set_xticks(sorted(sweep["k"].unique()))
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.get_xaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel("k")
        ax.set_title(t)
        ax.grid(alpha=.3)
    axes[0].legend()
    fig.suptitle("Đánh đổi giữa quyền riêng tư và tính hữu ích theo k")
    fig.tight_layout()
    fig.savefig(out / "privacy_utility_tradeoff.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    bins = [1, 2, 5, 10, 20, 50, 100, 1000, 100000]
    labels = ["1", "2-4", "5-9", "10-19", "20-49", "50-99", "100-999", "≥1000"]
    for name, s in [("Trước", before_sizes), ("Sau (Lattice)", after_sizes)]:
        rec = pd.cut(s.repeat(s.values), bins=bins, right=False, labels=labels).value_counts(sort=False)
        ax.bar(np.arange(len(labels)) + (0 if name == "Trước" else 0.4), 100 * rec / rec.sum(),
               width=0.4, label=name)
    ax.set_xticks(np.arange(len(labels)) + 0.2, labels)
    ax.set_xlabel("Kích thước equivalence class chứa record")
    ax.set_ylabel("% record")
    ax.set_title("Phân bố kích thước equivalence class")
    ax.legend()
    ax.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(out / "class_size_distribution.png", dpi=150)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description="DT097 - demo ẩn danh hóa dữ liệu")
    p.add_argument("--k", type=int, default=5, help="giá trị k của k-anonymity")
    p.add_argument("--l", type=int, default=2, help="giá trị l của l-diversity")
    p.add_argument("--max-suppression", type=float, default=0.05, help="tỉ lệ record tối đa được xóa (Lattice)")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2], help="các seed ngẫu nhiên")
    p.add_argument("--targets", type=int, default=2000, help="số nạn nhân trong mô phỏng tấn công")
    p.add_argument("--k-sweep", type=int, nargs="+", default=[2, 5, 10, 20, 50], help="các giá trị k cần khảo sát")
    p.add_argument("--no-sweep", action="store_true", help="bỏ qua khảo sát nhiều mức k (chạy nhanh)")
    args = p.parse_args()

    RESULTS.mkdir(exist_ok=True)
    sys.stdout = Tee(RESULTS / "run.log")
    t_start = time.perf_counter()

    print("=== DT097 - DEMO ẨN DANH HÓA DỮ LIỆU ===")
    df, stats = load_clean(RAW, PROCESSED / "adult_clean.csv")
    print("Dữ liệu: UCI Adult (adult.data + adult.test)")
    print(f"Số record: {stats['raw_rows']} ban đầu -> {stats['after_dropna']} sau khi bỏ '?' "
          f"-> {stats['after_dedup']} sau khi bỏ trùng")
    print(f"Quasi-identifiers : {', '.join(QI)}")
    print(f"Thuộc tính nhạy cảm: {SENSITIVE}  {df[SENSITIVE].value_counts(normalize=True).round(4).to_dict()}")
    print(f"Cấu hình: k={args.k}, l={args.l}, xóa tối đa={args.max_suppression:.0%}, seeds={args.seeds}")

    # ---- BEFORE
    zero = {c: 0 for c in QI}
    before = generalize(df, zero)
    rows = [evaluate("before", df, before, zero, 0, 0.0, [0.0], args)]

    # ---- AFTER (2 phương pháp)
    methods = {
        "manual": lambda d, k, l: manual_anonymize(d, QI, SENSITIVE, k, l),
        "lattice": lambda d, k, l: lattice_anonymize(d, QI, SENSITIVE, k, l, args.max_suppression),
    }
    results = {}
    for name, fn in methods.items():
        res, rt = run_method(fn, df, args.k, args.l, args, repeats=len(args.seeds))
        results[name] = res
        rows.append(evaluate(name, df, res.released, res.levels, res.n_suppressed,
                             res.info_loss, rt, args))
        print(f"\n[{TEN[name]}] mức tổng quát hóa = {res.levels}, số phương án đã thử = {res.nodes_evaluated}")

    print(f"\n--- TRƯỚC vs SAU ẨN DANH (k={args.k}, l={args.l}; tấn công/hữu ích = TB {len(args.seeds)} seed) ---")
    print_table(rows, MAIN_COLS)

    print("\n--- DEMO ĐỊNH DANH LẠI (RE-IDENTIFICATION) ---")
    reid_demo(df, results)

    pd.DataFrame(rows).to_csv(RESULTS / "metrics.csv", index=False)
    results["lattice"].released.to_csv(RESULTS / "adult_anonymized.csv", index=False)
    results["manual"].released.to_csv(RESULTS / "adult_anonymized_manual.csv", index=False)

    if not args.no_sweep:
        print("\n--- KHẢO SÁT NHIỀU MỨC k (đánh đổi riêng tư - hữu ích) ---")
        sweep = k_sweep(df, args)
        sweep.to_csv(RESULTS / "k_sweep.csv", index=False)
        make_figures(sweep, before.groupby(QI).size(),
                     results["lattice"].released.groupby(QI).size(), RESULTS / "figures")

    import sklearn
    config = {
        "args": vars(args), "qi": QI, "sensitive": SENSITIVE, "preprocessing": stats,
        "data_sha256": {f: sha256(RAW / f) for f in ["adult.data", "adult.test"]},
        "versions": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__, "scikit-learn": sklearn.__version__},
        "platform": platform.platform(), "processor": platform.processor(),
        "total_runtime_s": round(time.perf_counter() - t_start, 2),
    }
    (RESULTS / "run_config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\nĐã lưu kết quả:")
    for f in ["adult_anonymized.csv", "adult_anonymized_manual.csv", "metrics.csv",
              "k_sweep.csv", "figures/", "run_config.json", "run.log"]:
        if (RESULTS / f).exists():
            print(f"  results/{f}")
    print(f"Tổng thời gian: {config['total_runtime_s']}s")


if __name__ == "__main__":
    main()
