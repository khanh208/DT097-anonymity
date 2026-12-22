"""DT097 - Phần CUỐI KỲ: cải tiến ẩn danh hóa so với bản giữa kỳ.

Ba cải tiến được so sánh với Lattice giữa kỳ (k=5, l=2, xóa <= 5%):
  1. Lattice + ràng buộc t-closeness   (chặn rò rỉ de dicto: nhóm 99% <=50K)
  2. Lattice + LM có trọng số          (trọng số theo mức quan trọng của cột
                                        đối với bài toán dự đoán income)
  3. Mondrian                          (làm mờ cục bộ đa chiều, không xóa record)
     Mondrian + ràng buộc t-closeness

Chạy:  python cuoi_ky.py              (đầy đủ: bảng chính + khảo sát t + khảo sát k)
       python cuoi_ky.py --no-sweep   (chỉ bảng chính, nhanh hơn)
Kết quả: results/cuoi_ky/
"""
import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from main import PROCESSED, RAW, RESULTS, Tee, mean_std, sha256
from src.anonymization import generalize, information_loss, lattice_anonymize
from src.evaluation import column_importance, linkage_attack, utility_task
from src.metrics import privacy_report
from src.mondrian import mondrian_anonymize
from src.preprocessing import QI, SENSITIVE, load_clean

OUT = RESULTS / "cuoi_ky"

TEN = {"before": "Trước", "lattice": "Lattice (GK)", "lattice_w": "Lattice+TS",
       "lattice_t": "Lattice+t", "mondrian": "Mondrian", "mondrian_t": "Mondrian+t"}

COLS = [
    ("records", "Số record được công bố", "d"),
    ("equivalence_classes", "Số equivalence class", "d"),
    ("k_anonymity", "k-anonymity", "d"),
    ("unique_records_pct", "Record duy nhất (%)", ".2f"),
    ("avg_reid_risk", "Rủi ro định danh trung bình", ".4f"),
    ("l_diversity_min", "l-diversity (min)", "d"),
    ("t_closeness_max", "t-closeness (max)", ".3f"),
    ("t_closeness_weighted_mean", "t-closeness (TB có trọng số)", ".3f"),
    ("suppression_pct", "Tỉ lệ record bị xóa (%)", ".2f"),
    ("info_loss_LM", "Mất mát thông tin LM", ".3f"),
    ("info_loss_LM_weighted", "Mất mát LM có trọng số", ".3f"),
    ("attack_avg_reid_success_prob", "Tấn công: xác suất định danh TB", ".4f"),
    ("attack_attr_inference_acc_pct", "Tấn công: đoán đúng income (%)", ".2f"),
    ("attack_attr_certain_pct", "Tấn công: biết chắc income (%)", ".2f"),
    ("util_accuracy", "Hữu ích: độ chính xác", ".4f"),
    ("util_f1_gt50k", "Hữu ích: F1 (>50K)", ".4f"),
    ("util_roc_auc", "Hữu ích: ROC-AUC", ".4f"),
    ("runtime_s", "Thời gian ẩn danh (giây)", ".3f"),
]


# ------------------------------------------------------------------ chạy & đánh giá
def lm_pair(df, res, weights):
    """(LM thường, LM có trọng số) — tính cùng một cách cho mọi phương pháp."""
    if "loss_cols" in res.extra:                       # Mondrian: LM theo vùng
        lc = res.extra["loss_cols"]
        w = [weights[c] for c in QI]
        return float(lc.mean()), float(np.average(lc, axis=1, weights=w).mean())
    kept = df.loc[res.kept_index]
    return (information_loss(kept, QI, res.levels, df, res.n_suppressed),
            information_loss(kept, QI, res.levels, df, res.n_suppressed, weights))


def target_mapper(res):
    """Cách kẻ tấn công làm mờ QI gốc của nạn nhân để dò trong bảng công bố."""
    if res.method == "mondrian":
        return lambda tg: res.released.loc[tg.index]   # vùng chứa nạn nhân
    return res.levels


def danh_gia(name, df, res, runtimes, args, weights):
    rep = privacy_report(res.released, QI, SENSITIVE)
    attack = mean_std([linkage_attack(df, res.released, target_mapper(res), QI, SENSITIVE,
                                      args.targets, s) for s in args.seeds])
    util = mean_std([utility_task(df, res.released, QI, SENSITIVE, s) for s in args.seeds])
    lm, lm_w = lm_pair(df, res, weights)
    return {"scenario": name, **rep,
            "suppressed_records": res.n_suppressed,
            "suppression_pct": 100 * res.n_suppressed / len(df),
            "info_loss_LM": lm, "info_loss_LM_weighted": lm_w,
            "runtime_s": float(np.mean(runtimes)),
            **{f"attack_{k}": v for k, v in attack.items()},
            **{f"util_{k}": v for k, v in util.items()},
            "levels": json.dumps(res.levels) if res.levels else f"{res.nodes_evaluated} vùng"}


def chay(fn, repeats):
    """Chạy `repeats` lần (thuật toán tất định) để đo thời gian ổn định."""
    results = [fn() for _ in range(repeats)]
    return results[0], [r.runtime_s for r in results]


def phuong_an(df, args, weights, k=None, l=None, t="mac_dinh"):
    """Các kịch bản cuối kỳ; trả về {tên: hàm chạy}."""
    k = args.k if k is None else k
    l = args.l if l is None else l
    t = args.t if t == "mac_dinh" else t
    sup = args.max_suppression
    return {
        "lattice": lambda: lattice_anonymize(df, QI, SENSITIVE, k, l, sup),
        "lattice_w": lambda: lattice_anonymize(df, QI, SENSITIVE, k, l, sup, weights=weights),
        "lattice_t": lambda: lattice_anonymize(df, QI, SENSITIVE, k, l, sup, t=t),
        "mondrian": lambda: mondrian_anonymize(df, QI, SENSITIVE, k, l),
        "mondrian_t": lambda: mondrian_anonymize(df, QI, SENSITIVE, k, l, t=t),
    }


def in_bang(rows):
    names = [TEN.get(r["scenario"], r["scenario"]) for r in rows]
    w = max(len(n) for n in names) + 3
    print(f"{'Chỉ số':<36}" + "".join(f"{n:>{w}}" for n in names))
    for key, label, fmt in COLS:
        print(f"{label:<36}" + "".join(f"{format(r[key], fmt):>{w}}" for r in rows))


def demo_nan_nhan(df, results, args):
    """Cùng nạn nhân như demo giữa kỳ (record duy nhất đầu tiên còn giữ sau Thủ công
    và Lattice giữa kỳ): nhóm khớp và phân phối income ở từng phương án."""
    from src.anonymization import manual_anonymize
    gk = [manual_anonymize(df, QI, SENSITIVE, args.k, args.l), results["lattice"]]
    sizes = df.groupby(QI).size()
    key_of = df[QI].apply(tuple, axis=1)
    for key in sizes[sizes == 1].index:
        idx = key_of.index[key_of == key][0]
        if all(idx in r.kept_index for r in gk):
            break
    target = df.loc[[idx]]
    print("Kẻ tấn công biết: " + ", ".join(f"{c}={target.iloc[0][c]}" for c in QI)
          + f"  (income thật: {target.iloc[0][SENSITIVE]})")
    overall = df[SENSITIVE].value_counts(normalize=True).mul(100).round(1).to_dict()
    print(f"  Phân phối income toàn bảng: {overall}")
    for name, res in results.items():
        g = target_mapper(res)
        g = g(target) if callable(g) else generalize(target, g)
        g = g.iloc[0]
        print(f"  [{TEN[name]:<12}] " + ", ".join(f"{c}={g[c]}" for c in QI))
        if idx not in res.kept_index:
            print(f"  {'':<14} record của nạn nhân ĐÃ BỊ XÓA: nhóm của họ vi phạm ràng buộc "
                  f"(k, l hoặc t) -> kẻ tấn công không tìm thấy, không suy ra được income")
            continue
        m = res.released[(res.released[QI] == g[QI]).all(axis=1)]
        dist = m[SENSITIVE].value_counts(normalize=True).mul(100).round(1).to_dict()
        print(f"  {'':<14} khớp {len(m)} record -> định danh đúng {1/len(m):.4f}; income trong nhóm: {dist}")


# ------------------------------------------------------------------ khảo sát
def khao_sat_t(df, args, weights):
    rows = []
    for t in [None] + args.t_sweep:
        for name in ["lattice_t", "mondrian_t"]:
            fn = phuong_an(df, args, weights, t=t)[name]
            try:
                res, rt = chay(fn, 1)
            except ValueError:
                print(f"  t={t}  {TEN[name]:<12}: không có phương án thỏa (xóa <= {args.max_suppression:.0%})")
                continue
            row = danh_gia(f"{name}_t{t}", df, res, rt, args, weights)
            row.update(method=name.removesuffix("_t"), t=t if t is not None else np.nan)
            rows.append(row)
            print(f"  t={str(t):<5} {TEN[name]:<12}: t_max={row['t_closeness_max']:.3f} "
                  f"xóa={row['suppression_pct']:5.2f}% LM={row['info_loss_LM']:.3f} "
                  f"độ CX={row['util_accuracy']:.4f} đoán income={row['attack_attr_inference_acc_pct']:.1f}%")
    return pd.DataFrame(rows)


def khao_sat_k(df, args, weights):
    rows = []
    for k in args.k_sweep:
        for name in ["lattice", "lattice_w", "mondrian"]:
            fn = phuong_an(df, args, weights, k=k)[name]
            try:
                res, rt = chay(fn, 1)
            except ValueError:
                print(f"  k={k:<3} {TEN[name]:<12}: không có phương án thỏa")
                continue
            row = danh_gia(f"{name}_k{k}", df, res, rt, args, weights)
            row.update(method=name, k=k)
            rows.append(row)
            print(f"  k={k:<3} {TEN[name]:<12}: rủi ro TB={row['avg_reid_risk']:.4f} "
                  f"xóa={row['suppression_pct']:5.2f}% LM={row['info_loss_LM']:.3f} "
                  f"độ CX={row['util_accuracy']:.4f} tg={row['runtime_s']:.2f}s")
    return pd.DataFrame(rows)


def ve_hinh(ts: pd.DataFrame, ks: pd.DataFrame, base_acc: float, guess_pct: float, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)
    mau = {"lattice": "#2B5E9E", "lattice_w": "#7A9CC6", "mondrian": "#D9772B"}

    if len(ts):
        ticks = ["không"] + [str(t) for t in sorted(ts["t"].dropna().unique(), reverse=True)]
        pos = {lab: i for i, lab in enumerate(ticks)}
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
        for method, g in ts.groupby("method"):
            x = [pos["không" if np.isnan(t) else str(t)] for t in g["t"]]
            lbl = TEN[method if method != "lattice" else "lattice_t"].replace("+t", "")
            for ax, col in zip(axes, ["info_loss_LM", "util_accuracy", "attack_attr_inference_acc_pct"]):
                ax.plot(x, g[col], marker="o", color=mau[method], label=lbl)
        axes[1].axhline(base_acc, ls=":", color="gray", label="dữ liệu gốc")
        axes[2].axhline(guess_pct, ls="--", color="gray", label="đoán bừa <=50K")
        for ax, title in zip(axes, ["Mất mát thông tin (LM)", "Độ chính xác mô hình",
                                    "Kẻ tấn công đoán đúng income (%)"]):
            ax.set_xticks(range(len(ticks)), ticks)
            ax.set_xlabel("ngưỡng t (càng nhỏ càng chặt)")
            ax.set_title(title)
            ax.grid(alpha=.3)
            ax.legend()
        fig.suptitle("Ảnh hưởng của ràng buộc t-closeness (k=5, l=2)")
        fig.tight_layout()
        fig.savefig(out / "t_sweep.png", dpi=150)
        plt.close(fig)

    if len(ks):
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
        for method, g in ks.groupby("method"):
            for ax, col in zip(axes, ["info_loss_LM", "util_accuracy", "avg_reid_risk"]):
                ax.plot(g["k"], g[col], marker="o", color=mau[method], label=TEN[method])
        for ax, title in zip(axes, ["Mất mát thông tin (LM)", "Độ chính xác mô hình",
                                    "Rủi ro định danh trung bình"]):
            ax.set_xscale("log")
            ax.set_xticks(sorted(ks["k"].unique()))
            ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
            ax.get_xaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
            ax.set_xlabel("k")
            ax.set_title(title)
            ax.grid(alpha=.3)
        axes[0].legend()
        fig.suptitle("Lattice, Lattice + LM trọng số và Mondrian theo k (l=2)")
        fig.tight_layout()
        fig.savefig(out / "k_sweep_mondrian.png", dpi=150)
        plt.close(fig)


# ------------------------------------------------------------------ main
def main():
    p = argparse.ArgumentParser(description="DT097 - phần cuối kỳ: t-closeness, LM trọng số, Mondrian")
    p.add_argument("--k", type=int, default=5, help="giá trị k của k-anonymity")
    p.add_argument("--l", type=int, default=2, help="giá trị l của l-diversity")
    p.add_argument("--t", type=float, default=0.2, help="ngưỡng t-closeness")
    p.add_argument("--max-suppression", type=float, default=0.05, help="tỉ lệ record tối đa được xóa (Lattice)")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2], help="các seed ngẫu nhiên")
    p.add_argument("--targets", type=int, default=2000, help="số nạn nhân trong mô phỏng tấn công")
    p.add_argument("--t-sweep", type=float, nargs="+", default=[0.5, 0.4, 0.3, 0.2, 0.15, 0.1],
                   help="các ngưỡng t cần khảo sát")
    p.add_argument("--k-sweep", type=int, nargs="+", default=[2, 5, 10, 20, 50], help="các giá trị k cần khảo sát")
    p.add_argument("--no-sweep", action="store_true", help="bỏ qua khảo sát t và k (chạy nhanh)")
    args = p.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    sys.stdout = Tee(OUT / "run_cuoi_ky.log")
    t_start = time.perf_counter()

    print("=== DT097 - PHẦN CUỐI KỲ: CẢI TIẾN ẨN DANH HÓA ===")
    df, stats = load_clean(RAW, PROCESSED / "adult_clean.csv")
    guess_pct = 100 * df[SENSITIVE].value_counts(normalize=True).max()
    print(f"Dữ liệu: {len(df)} record; cấu hình k={args.k}, l={args.l}, t={args.t}, "
          f"xóa tối đa={args.max_suppression:.0%}, seeds={args.seeds}")

    # ---- Bước 1: trọng số cột theo mục đích sử dụng
    print("\n--- BƯỚC 1: TRỌNG SỐ CỘT CHO LM (mức giảm độ chính xác khi bỏ từng cột) ---")
    weights, acc_drop = column_importance(df, QI, SENSITIVE, args.seeds)
    print(f"  Độ chính xác dùng đủ 6 QI: {acc_drop['base']:.4f}")
    for c in sorted(QI, key=lambda c: -weights[c]):
        print(f"  bỏ {c:<15} -> {acc_drop[c]:.4f} (giảm {acc_drop['base'] - acc_drop[c]:+.4f})"
              f"  trọng số = {weights[c]:.3f}")

    # ---- Bước 2: các phương án
    print("\n--- BƯỚC 2: CHẠY CÁC PHƯƠNG ÁN ---")
    zero = {c: 0 for c in QI}
    from src.anonymization import AnonResult
    before = AnonResult("before", zero, generalize(df, zero), df.index, 0, 0.0, 0.0)
    rows = [danh_gia("before", df, before, [0.0], args, weights)]
    results = {}
    for name, fn in phuong_an(df, args, weights).items():
        res, rt = chay(fn, len(args.seeds))
        results[name] = res
        rows.append(danh_gia(name, df, res, rt, args, weights))
        mo_ta = (f"mức tổng quát hóa = {res.levels}" if res.levels
                 else f"{res.nodes_evaluated} vùng, không xóa record")
        print(f"  [{TEN[name]}] {mo_ta}")

    print(f"\n--- BƯỚC 3: SO SÁNH (k={args.k}, l={args.l}, t={args.t}; "
          f"tấn công/hữu ích = TB {len(args.seeds)} seed) ---")
    print("  (TS = LM có trọng số; LM thường dùng để so sánh công bằng giữa các phương án)")
    in_bang(rows)
    print(f"  Mốc so sánh: đoán bừa '<=50K' cho mọi người đúng {guess_pct:.2f}%")

    print("\n--- BƯỚC 4: CÙNG NẠN NHÂN NHƯ DEMO GIỮA KỲ ---")
    demo_nan_nhan(df, results, args)

    pd.DataFrame(rows).to_csv(OUT / "metrics_cuoi_ky.csv", index=False)
    for name in ["lattice_w", "lattice_t", "mondrian", "mondrian_t"]:
        results[name].released.to_csv(OUT / f"adult_{name}.csv", index=False)

    ts = ks = pd.DataFrame()
    if not args.no_sweep:
        print("\n--- BƯỚC 5: KHẢO SÁT NGƯỠNG t ---")
        ts = khao_sat_t(df, args, weights)
        ts.to_csv(OUT / "t_sweep.csv", index=False)
        print("\n--- BƯỚC 6: KHẢO SÁT k (l=2) ---")
        ks = khao_sat_k(df, args, weights)
        ks.to_csv(OUT / "k_sweep_cuoi_ky.csv", index=False)
        ve_hinh(ts, ks, acc_drop["base"], guess_pct, OUT / "figures")

    import sklearn
    config = {
        "args": vars(args), "qi": QI, "sensitive": SENSITIVE, "preprocessing": stats,
        "weights": weights, "accuracy_without_column": acc_drop,
        "data_sha256": {f: sha256(RAW / f) for f in ["adult.data", "adult.test"]},
        "versions": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__, "scikit-learn": sklearn.__version__},
        "platform": platform.platform(),
        "total_runtime_s": round(time.perf_counter() - t_start, 2),
    }
    (OUT / "run_config_cuoi_ky.json").write_text(json.dumps(config, indent=2, ensure_ascii=False),
                                                 encoding="utf-8")
    print("\nĐã lưu kết quả trong results/cuoi_ky/:")
    for f in sorted(OUT.rglob("*")):
        if f.is_file():
            print(f"  {f.relative_to(RESULTS.parent).as_posix()}")
    print(f"Tổng thời gian: {config['total_runtime_s']}s")


if __name__ == "__main__":
    main()
