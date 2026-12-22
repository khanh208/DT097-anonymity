"""DT097 - Demo CHI TIẾT từng bước, dùng khi thuyết trình.

Chạy:  python demo_chi_tiet.py           (chạy liền một mạch)
       python demo_chi_tiet.py --dung    (dừng sau mỗi bước, nhấn Enter để tiếp)

Toàn bộ nội dung in ra được lưu vào results/demo_chi_tiet.log.
"""
import argparse
import sys
import textwrap
import time

import numpy as np
import pandas as pd

from main import MAIN_COLS, PROCESSED, RAW, RESULTS, TEN, Tee, evaluate, print_table
from src.anonymization import (MANUAL_LEVELS, generalize, generalize_column,
                               lattice_anonymize, manual_anonymize)
from src.evaluation import linkage_attack, utility_task
from src.metrics import privacy_report
from src.preprocessing import QI, SENSITIVE, clean, load_raw

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

# Tên các nấc tổng quát hóa của từng QI (để in dễ hiểu)
NAC = {
    "age": ["giữ nguyên", "khoảng 5 năm", "khoảng 10 năm", "khoảng 20 năm", "ẩn (*)"],
    "sex": ["giữ nguyên", "ẩn (*)"],
    "education": ["giữ nguyên", "nhóm nhỏ", "nhóm lớn", "ẩn (*)"],
    "marital_status": ["giữ nguyên", "nhóm", "ẩn (*)"],
    "occupation": ["giữ nguyên", "nhóm nghề", "ẩn (*)"],
    "native_country": ["giữ nguyên", "châu lục", "Bắc Mỹ / Khác", "ẩn (*)"],
}
Y_NGHIA_QI = {
    "age": "tuổi",
    "sex": "giới tính",
    "education": "trình độ học vấn",
    "marital_status": "tình trạng hôn nhân",
    "occupation": "nghề nghiệp",
    "native_country": "quốc gia",
}

ARGS = None
BUOC = 0


# ------------------------------------------------------------------ in ấn
def buoc(tieu_de: str):
    global BUOC
    BUOC += 1
    print("\n" + "=" * 100)
    print(f"  BƯỚC {BUOC}. {tieu_de.upper()}")
    print("=" * 100)


def muc(tieu_de: str):
    print(f"\n--- {tieu_de} ---")


def giai_thich(text: str):
    """In đoạn giải thích, có thụt lề và xuống dòng tự động."""
    for para in textwrap.dedent(text).strip().split("\n"):
        wrapped = textwrap.fill(para, width=96, initial_indent="  >> ", subsequent_indent="     ")
        print(wrapped if para.strip() else "")


def bang(df: pd.DataFrame, index=False):
    print(textwrap.indent(df.to_string(index=index), "    "))


def dung():
    if ARGS.dung:
        input("\n[Nhấn Enter để sang bước tiếp theo...]")


def mo_ta_levels(levels: dict) -> str:
    return ", ".join(f"{c}: {NAC[c][lvl]}" for c, lvl in levels.items())


def bang_kich_thuoc(sizes: pd.Series) -> pd.DataFrame:
    bins = [1, 2, 5, 10, 50, 100, 1000, 10**7]
    labels = ["1 người", "2-4", "5-9", "10-49", "50-99", "100-999", ">= 1000"]
    cat = pd.cut(sizes, bins=bins, right=False, labels=labels)
    t = pd.DataFrame({
        "Số nhóm": sizes.groupby(cat, observed=False).size(),
        "Số người": sizes.groupby(cat, observed=False).sum(),
    })
    t["% người"] = (100 * t["Số người"] / sizes.sum()).round(2)
    t.index.name = "Kích thước nhóm"
    return t.reset_index()


# ------------------------------------------------------------------ các bước
def buoc_du_lieu():
    buoc("Đọc dữ liệu gốc")
    giai_thich("""
        Dữ liệu UCI Adult là kết quả điều tra dân số Mỹ năm 1994, công khai miễn phí.
        Mỗi dòng là một người, gồm 15 cột. Dữ liệu KHÔNG có tên hay số CCCD, tức là
        theo cách nghĩ thông thường thì nó đã "ẩn danh". Đề tài sẽ chỉ ra điều đó chưa đủ.
    """)
    raw = load_raw(RAW)
    print(f"\n    Số dòng ban đầu : {len(raw):,}  (adult.data + adult.test)")
    print(f"    Số cột          : {raw.shape[1]}")
    muc("5 dòng đầu tiên (một số cột)")
    bang(raw[["age", "sex", "education", "marital_status", "occupation",
              "native_country", "workclass", "hours_per_week", "income"]].head(5))

    muc("Làm sạch dữ liệu")
    thieu = raw.isna().sum()
    thieu = thieu[thieu > 0]
    giai_thich("Một số ô có giá trị '?' (không rõ). Số ô thiếu theo từng cột:")
    bang(thieu.rename("Số ô '?'").to_frame(), index=True)
    df, stats = clean(raw)
    print(f"\n    {stats['raw_rows']:,} dòng  -> bỏ dòng có '?'  -> {stats['after_dropna']:,} dòng"
          f"  -> bỏ dòng trùng hoàn toàn  -> {stats['after_dedup']:,} dòng")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "adult_clean.csv", index=False)
    dung()
    return df


def buoc_chon_cot(df):
    buoc("Chọn quasi-identifier (QI) và thuộc tính nhạy cảm")
    giai_thich("""
        Quasi-identifier (QI) là các cột KHÔNG chỉ ra trực tiếp một người, nhưng khi
        KẾT HỢP lại thì có thể khoanh vùng đến đúng một người. Đây là những thông tin
        mà người ngoài (hàng xóm, đồng nghiệp) dễ dàng biết về một ai đó.
    """)
    muc("6 QI được chọn")
    for c in QI:
        print(f"    - {c:<16} ({Y_NGHIA_QI[c]}): {df[c].nunique()} giá trị khác nhau")
    muc("Thuộc tính nhạy cảm")
    giai_thich("income (thu nhập/năm) là thông tin cần bảo vệ. Phân phối trên toàn bảng:")
    dist = df[SENSITIVE].value_counts()
    bang(pd.DataFrame({"income": dist.index, "Số người": dist.values,
                       "Tỉ lệ (%)": (100 * dist.values / len(df)).round(2)}))
    dung()


def buoc_do_truoc(df):
    buoc("Đo mức độ riêng tư TRƯỚC khi ẩn danh")
    giai_thich("""
        Gom những người có CÙNG giá trị ở cả 6 QI vào một nhóm, gọi là equivalence class.
        Kẻ tấn công chỉ dựa vào QI thì không phân biệt được những người trong cùng một nhóm.
        Nhóm càng nhỏ, càng dễ bị nhận diện. Nhóm chỉ có 1 người nghĩa là bị lộ hoàn toàn.
    """)
    sizes = df.groupby(QI).size()
    print(f"\n    {len(df):,} người được chia thành {len(sizes):,} equivalence class.")
    muc("Phân bố kích thước nhóm")
    bang(bang_kich_thuoc(sizes))

    muc("Ví dụ 1: một người DUY NHẤT trong bảng (k = 1)")
    key = sizes[sizes == 1].index[0]
    nguoi = df[(df[QI] == pd.Series(key, index=QI)).all(axis=1)]
    bang(nguoi[QI + [SENSITIVE]])
    giai_thich("""
        Chỉ có đúng 1 người có tổ hợp QI này. Ai biết 6 thông tin trên về người đó
        sẽ tìm ra ngay dòng của họ và biết luôn thu nhập. Trong bài báo, đây là
        trường hợp dữ liệu "truy vết được" (traceable, ký hiệu !X).
    """)

    muc("Ví dụ 2: một nhóm ĐỒNG NHẤT về thu nhập (l = 1)")
    g = df.groupby(QI)[SENSITIVE].agg(["size", "nunique"])
    dong_nhat = g[(g["size"] >= 5) & (g["nunique"] == 1)].sort_values("size", ascending=False)
    key = dong_nhat.index[0]
    nhom = df[(df[QI] == pd.Series(key, index=QI)).all(axis=1)]
    print(f"    Nhóm này có {len(nhom)} người (in 6 người đầu):")
    bang(nhom[QI + [SENSITIVE]].head(6))
    giai_thich(f"""
        Nhóm có {len(nhom)} người nên kẻ tấn công KHÔNG biết ai là nạn nhân, nhưng TẤT CẢ
        đều có income = {nhom[SENSITIVE].iloc[0]}. Vì vậy chỉ cần biết nạn nhân thuộc nhóm này
        là biết chắc thu nhập. Đây là tri thức "de dicto" trong bài báo ("ai có các đặc
        điểm này cũng có thu nhập như vậy"), và là lý do cần l-diversity.
        Toàn bảng có {len(dong_nhat):,} nhóm (>= 5 người) đồng nhất như vậy.
    """)

    muc("Ví dụ 3: cách tính t-closeness")
    p_all = (df[SENSITIVE] == ">50K").mean()
    lon_nhat = sizes.idxmax()
    nhom_ln = df[(df[QI] == pd.Series(lon_nhat, index=QI)).all(axis=1)]
    p_g = (nhom_ln[SENSITIVE] == ">50K").mean()
    print(f"    Tỉ lệ >50K trên TOÀN bảng                    : {p_all:.3f}")
    print(f"    Nhóm lớn nhất ({len(nhom_ln)} người): {', '.join(map(str, lon_nhat))}")
    print(f"    Tỉ lệ >50K trong nhóm này                    : {p_g:.3f}")
    print(f"    t = |{p_g:.3f} - {p_all:.3f}| = {abs(p_g - p_all):.3f}")
    giai_thich("""
        t-closeness đo phân phối thu nhập trong nhóm LỆCH bao nhiêu so với toàn bảng.
        t = 0: nhóm giống hệt toàn bảng, kẻ tấn công không học thêm được gì.
        t lớn: nhóm "tiết lộ" nhiều về thu nhập. Nhóm 1 người có >50K cho t lớn nhất:
        |1 - 0.248| = 0.752.
    """)

    muc("Tổng hợp chỉ số TRƯỚC ẩn danh")
    r = privacy_report(df, QI, SENSITIVE)
    print(f"    k-anonymity                 : {r['k_anonymity']}   (nhóm nhỏ nhất có {r['k_anonymity']} người)")
    print(f"    Người duy nhất              : {r['unique_records_pct']:.2f}%")
    print(f"    Rủi ro định danh trung bình : {r['avg_reid_risk']:.4f}  (= số nhóm / số người)")
    print(f"    l-diversity (min)           : {r['l_diversity_min']}")
    print(f"    Người nằm trong nhóm l = 1  : {r['records_in_l1_classes_pct']:.2f}%")
    print(f"    t-closeness (max)           : {r['t_closeness_max']:.3f}")
    giai_thich("Kết luận: dù không có tên, dữ liệu này KHÔNG an toàn để công bố.")
    dung()


def buoc_cay_phan_cap(df):
    buoc("Cây phân cấp tổng quát hóa (cách làm mờ từng cột)")
    giai_thich("""
        Để các nhóm to hơn, ta thay giá trị cụ thể bằng giá trị khái quát hơn
        (generalization). Mỗi QI có nhiều "nấc" làm mờ, nấc càng cao càng mờ.
    """)
    muc("age (tuổi) - ví dụ với người 37 tuổi")
    s = pd.Series([37])
    for lvl, ten in enumerate(NAC["age"]):
        print(f"    nấc {lvl} ({ten:<14}): {generalize_column(s, 'age', lvl).iloc[0]}")
    print("\n    sex (giới tính):  nấc 0 = Male / Female,  nấc 1 = *")
    for c in ["education", "marital_status", "occupation", "native_country"]:
        muc(f"{c} ({Y_NGHIA_QI[c]})")
        dom = pd.Series(sorted(df[c].unique()))
        for lvl in range(1, len(NAC[c]) - 1):
            print(f"    nấc {lvl} ({NAC[c][lvl]}):")
            gen = generalize_column(dom, c, lvl)
            for grp, members in dom.groupby(gen):
                prefix = f"      {grp:<22} <- "
                print(textwrap.fill(", ".join(members), width=100, initial_indent=prefix,
                                    subsequent_indent=" " * len(prefix), break_on_hyphens=False))
        print(f"    nấc {len(NAC[c]) - 1} (ẩn): *")
    dung()


def buoc_thu_cong(df):
    buoc("Ẩn danh hóa bằng phương pháp THỦ CÔNG")
    giai_thich(f"""
        Chọn sẵn một nấc cố định cho mỗi cột (theo ví dụ trong Project Brief), sau đó
        XÓA những nhóm vẫn chưa đạt k = {ARGS.k} người hoặc chưa đủ l = {ARGS.l} giá trị thu nhập.
    """)
    print(f"\n    Mức đã chọn: {mo_ta_levels(MANUAL_LEVELS)}")

    gen = generalize(df, MANUAL_LEVELS)
    g = gen.groupby(QI)[SENSITIVE].agg(["size", "nunique"])
    vi_pham_k = g[g["size"] < ARGS.k]
    vi_pham_l = g[(g["size"] >= ARGS.k) & (g["nunique"] < ARGS.l)]
    muc("Sau khi làm mờ (chưa xóa)")
    print(f"    Số nhóm                                  : {len(g):,}")
    print(f"    Nhóm có < {ARGS.k} người (vi phạm k)            : {len(vi_pham_k):,} nhóm, "
          f"{int(vi_pham_k['size'].sum()):,} người")
    print(f"    Nhóm đủ {ARGS.k} người nhưng < {ARGS.l} mức thu nhập   : {len(vi_pham_l):,} nhóm, "
          f"{int(vi_pham_l['size'].sum()):,} người")

    t0 = time.perf_counter()
    res = manual_anonymize(df, QI, SENSITIVE, ARGS.k, ARGS.l)
    res.runtime_s = time.perf_counter() - t0
    print(f"\n    => Xóa {res.n_suppressed:,} người ({100 * res.n_suppressed / len(df):.2f}%), "
          f"còn lại {len(res.released):,} người trong {res.released.groupby(QI).ngroups} nhóm.")

    muc("Ví dụ một người bị xóa")
    idx = df.index.difference(res.kept_index)[0]
    print("    Dữ liệu gốc  :", ", ".join(f"{c}={df.at[idx, c]}" for c in QI))
    print("    Sau làm mờ   :", ", ".join(f"{c}={gen.at[idx, c]}" for c in QI))
    key = tuple(gen.loc[idx, QI])
    print(f"    Nhóm của người này có {int(g.loc[key, 'size'])} người, "
          f"{int(g.loc[key, 'nunique'])} mức thu nhập -> không đạt, phải xóa.")

    r = privacy_report(res.released, QI, SENSITIVE)
    muc("Kết quả")
    print(f"    k = {r['k_anonymity']},  l (min) = {r['l_diversity_min']},  "
          f"t (max) = {r['t_closeness_max']:.3f},  mất mát thông tin LM = {res.info_loss:.3f}")
    giai_thich(f"""
        Đạt yêu cầu an toàn, nhưng phải xóa {100 * res.n_suppressed / len(df):.1f}% số người, khá nhiều.
        Mức làm mờ chọn theo cảm tính nên chưa chắc là tốt nhất. Bước sau dùng Lattice
        để máy tự tìm phương án tốt hơn.
    """)
    dung()
    return res


def buoc_lattice(df):
    buoc("Ẩn danh hóa bằng phương pháp LATTICE (tự động tìm phương án tốt nhất)")
    so_pa = np.prod([len(NAC[c]) for c in QI])
    giai_thich(f"""
        Mỗi cột có vài nấc làm mờ: {' x '.join(str(len(NAC[c])) for c in QI)} = {so_pa:,} cách kết hợp.
        Lattice THỬ TẤT CẢ các cách. Với mỗi cách, máy kiểm tra:
          (1) phải xóa bao nhiêu người để đạt k = {ARGS.k}, l = {ARGS.l}?
              Nếu xóa quá {ARGS.max_suppression:.0%} thì LOẠI.
          (2) mất bao nhiêu thông tin (điểm LM, từ 0 đến 1, càng thấp càng tốt)?
        Cuối cùng chọn cách có LM thấp nhất trong các cách hợp lệ.
    """)
    print(f"\n    Đang thử {so_pa:,} phương án...")
    res = lattice_anonymize(df, QI, SENSITIVE, ARGS.k, ARGS.l, ARGS.max_suppression,
                            record_nodes=True)
    print(f"    Xong sau {res.runtime_s:.1f} giây.")

    nodes = pd.DataFrame([{**{c: NAC[c][lv[c]] for c in QI},
                           "Xóa (%)": round(100 * sup / len(df), 2),
                           "LM": round(loss, 3), "Hợp lệ": ok}
                          for lv, sup, loss, ok in res.extra["nodes"]])
    hop_le = nodes[nodes["Hợp lệ"]].sort_values("LM")
    loai = nodes[~nodes["Hợp lệ"]].sort_values("LM")

    muc("Thống kê quá trình thử")
    print(f"    Hợp lệ (xóa <= {ARGS.max_suppression:.0%})  : {len(hop_le):,} phương án")
    print(f"    Bị loại (xóa quá nhiều): {len(loai):,} phương án")

    muc("Hai trường hợp cực đoan")
    khong_mo = nodes.iloc[0]
    mo_het = nodes.iloc[-1]
    print(f"    Không làm mờ gì : phải xóa {khong_mo['Xóa (%)']}% người, LM = {khong_mo['LM']}")
    print(f"    Làm mờ tất cả   : xóa {mo_het['Xóa (%)']}% người, LM = {mo_het['LM']}  (an toàn nhưng vô dụng)")

    muc("5 phương án hợp lệ tốt nhất (LM thấp nhất)")
    bang(hop_le.head(5).drop(columns="Hợp lệ"))
    muc("Vài phương án LM thấp hơn nhưng BỊ LOẠI vì phải xóa quá nhiều người")
    bang(loai[loai["LM"] < hop_le["LM"].iloc[0]].head(3).drop(columns="Hợp lệ"))

    r = privacy_report(res.released, QI, SENSITIVE)
    muc("Phương án được chọn")
    print(f"    {mo_ta_levels(res.levels)}")
    print(f"    Xóa {res.n_suppressed:,} người ({100 * res.n_suppressed / len(df):.2f}%), "
          f"còn {len(res.released):,} người trong {r['equivalence_classes']} nhóm")
    print(f"    k = {r['k_anonymity']},  l (min) = {r['l_diversity_min']},  "
          f"t (max) = {r['t_closeness_max']:.3f},  LM = {res.info_loss:.3f}")
    an = [c for c, lv in res.levels.items() if lv == len(NAC[c]) - 1]
    giu = [c for c, lv in res.levels.items() if lv == 0]
    giai_thich(f"""
        Lattice chọn ẩn hẳn: {', '.join(an) or '(không cột nào)'}; giữ nguyên: {', '.join(giu) or '(không cột nào)'}.
        Tức là máy chấp nhận hy sinh hoàn toàn một vài cột để giữ chi tiết ở các cột khác,
        một lựa chọn người làm bằng tay khó nghĩ ra. Các cột còn lại được làm mờ vừa phải.
    """)
    dung()
    return res


def buoc_so_sanh_dong(df, results):
    buoc("So sánh trực tiếp một số dòng dữ liệu trước và sau")
    con_lai = df.index.intersection(results["manual"].kept_index).intersection(
        results["lattice"].kept_index)
    mau = pd.Index(np.random.default_rng(0).choice(con_lai, size=4, replace=False)).sort_values()
    for idx in mau:
        rows = [("Gốc", df.loc[idx])] + [
            (TEN[n], r.released.loc[idx]) for n, r in results.items()]
        t = pd.DataFrame({ten: row[QI + [SENSITIVE]] for ten, row in rows}).T
        print(f"\n    Người #{idx}:")
        bang(t, index=True)
    giai_thich("Cột income giữ nguyên để dữ liệu vẫn dùng được cho phân tích; chỉ các QI bị làm mờ.")
    dung()


def buoc_tan_cong(df, results, before):
    buoc("Mô phỏng tấn công định danh lại (re-identification)")
    giai_thich("""
        Giả sử kẻ tấn công biết 6 thông tin QI thật của nạn nhân (ví dụ hàng xóm) và
        biết cách làm mờ (thường được công bố kèm dữ liệu). Họ dò trong bảng đã công bố
        xem có bao nhiêu người khớp.
    """)
    sizes = df.groupby(QI).size()
    key_of = df[QI].apply(tuple, axis=1)
    for key in sizes[sizes == 1].index:
        idx = key_of.index[key_of == key][0]
        if all(idx in r.kept_index for r in results.values()):
            break
    nan_nhan = df.loc[[idx]]
    muc("Một nạn nhân cụ thể")
    print("    Kẻ tấn công biết:", ", ".join(f"{c}={nan_nhan.iloc[0][c]}" for c in QI))
    print(f"\n    [Trước] khớp 1 người -> định danh chắc chắn, biết income = {nan_nhan.iloc[0][SENSITIVE]}")
    for name, res in results.items():
        g = generalize(nan_nhan, res.levels).iloc[0]
        m = res.released[(res.released[QI] == g[QI]).all(axis=1)]
        dist = m[SENSITIVE].value_counts()
        print(f"\n    [{TEN[name]}] kẻ tấn công làm mờ thông tin theo cùng cách:")
        print("      ", ", ".join(f"{c}={g[c]}" for c in QI))
        print(f"       -> khớp {len(m)} người -> xác suất đoán trúng nạn nhân = 1/{len(m)} = {1 / len(m):.4f}")
        print("       -> thu nhập trong nhóm: " + ", ".join(
            f"{v}: {n} người ({100 * n / len(m):.1f}%)" for v, n in dist.items()))
    giai_thich("""
        Danh tính đã được bảo vệ. Nhưng hãy để ý phân phối thu nhập trong nhóm: nếu một mức
        thu nhập chiếm gần hết nhóm, thì dù nhóm đạt l = 2 (có cả 2 mức thu nhập), kẻ tấn công
        vẫn đoán đúng thu nhập với xác suất rất cao. Đây là điểm yếu của l-diversity mà
        t-closeness đo được.
    """)

    muc(f"Tấn công trên diện rộng: {ARGS.targets:,} nạn nhân ngẫu nhiên x {len(ARGS.seeds)} lần (seed)")
    rows = []
    for name, rel, lv in [("before", before, {c: 0 for c in QI})] + [
            (n, r.released, r.levels) for n, r in results.items()]:
        for s in ARGS.seeds:
            a = linkage_attack(df, rel, lv, QI, SENSITIVE, ARGS.targets, s)
            rows.append({"Kịch bản": TEN[name], "Seed": s,
                         "Định danh chắc chắn (%)": round(a["unique_reid_pct"], 2),
                         "XS đoán trúng TB": round(a["avg_reid_success_prob"], 4),
                         "Biết chắc income (%)": round(a["attr_certain_pct"], 2),
                         "Đoán đúng income (%)": round(a["attr_inference_acc_pct"], 2)})
    t = pd.DataFrame(rows)
    bang(t)
    doan = t.groupby("Kịch bản")["Đoán đúng income (%)"].mean()
    co_so = 100 * (df[SENSITIVE] == df[SENSITIVE].mode().iloc[0]).mean()
    giai_thich(f"""
        "Đoán đúng income" là khi kẻ tấn công đoán theo giá trị chiếm đa số trong nhóm khớp.
        Mốc so sánh: đoán bừa "<=50K" cho tất cả mọi người đã đúng {co_so:.0f}%. Trước ẩn danh kẻ
        tấn công đoán đúng {doan['Trước']:.0f}%, sau ẩn danh (Lattice) còn {doan['Lattice']:.0f}%.
        Phần lợi thế còn lại là thông tin thống kê
        (ví dụ người trẻ thường thu nhập thấp) mà dữ liệu vẫn giữ. Đây cũng chính là thứ làm
        dữ liệu còn hữu ích, và là rủi ro mà t-closeness dùng để đo.
    """)
    dung()


def buoc_huu_ich(df, results, before):
    buoc("Đo tính hữu ích: dữ liệu sau ẩn danh còn dùng được không?")
    giai_thich("""
        Huấn luyện mô hình Logistic Regression dự đoán income CHỈ từ 6 QI, chia 70% để
        học / 30% để kiểm tra, lặp lại với 3 seed. So độ chính xác trên dữ liệu gốc và
        dữ liệu đã ẩn danh: chênh lệch càng nhỏ, dữ liệu càng giữ được giá trị.
    """)
    rows = []
    for name, rel in [("before", before)] + [(n, r.released) for n, r in results.items()]:
        for s in ARGS.seeds:
            u = utility_task(df, rel, QI, SENSITIVE, s)
            rows.append({"Kịch bản": TEN[name], "Seed": s, "Số dòng học": u["train_rows"],
                         "Số dòng kiểm tra": u["test_rows"], "Độ chính xác": round(u["accuracy"], 4),
                         "F1 (>50K)": round(u["f1_gt50k"], 4), "ROC-AUC": round(u["roc_auc"], 4)})
    t = pd.DataFrame(rows)
    bang(t)
    muc("Trung bình 3 seed")
    tb = t.groupby("Kịch bản", sort=False)[["Độ chính xác", "F1 (>50K)", "ROC-AUC"]].mean().round(4)
    bang(tb.reset_index())
    dung()


def buoc_tong_ket(df, results, before):
    buoc("Bảng tổng kết và kết luận")
    rows = [evaluate("before", df, before, {c: 0 for c in QI}, 0, 0.0, [0.0], ARGS)]
    for name, res in results.items():
        rows.append(evaluate(name, df, res.released, res.levels, res.n_suppressed,
                             res.info_loss, [res.runtime_s], ARGS))
    print()
    print_table(rows, MAIN_COLS)
    b, m, la = rows
    muc("Kết luận")
    giai_thich(f"""
        1. Dữ liệu "không có tên" vẫn KHÔNG an toàn: {b['unique_records_pct']:.1f}% người là duy nhất,
           kẻ tấn công biết chắc thu nhập của {b['attack_attr_certain_pct']:.0f}% nạn nhân.
        2. Sau ẩn danh (k = {ARGS.k}, l = {ARGS.l}): không ai bị định danh chắc chắn, không ai bị lộ chắc
           chắn thu nhập.
        3. Cái giá: Lattice xóa {la['suppression_pct']:.1f}% người, độ chính xác mô hình giảm từ
           {b['util_accuracy']:.3f} xuống {la['util_accuracy']:.3f}. Dữ liệu vẫn hữu ích.
        4. Lattice tốt hơn Thủ công: xóa ít hơn ({la['suppression_pct']:.1f}% so với {m['suppression_pct']:.1f}%),
           độ chính xác cao hơn ({la['util_accuracy']:.3f} so với {m['util_accuracy']:.3f}).
        5. k-anonymity chỉ che DANH TÍNH; phải thêm l-diversity để không lộ chắc chắn thu nhập,
           và t-closeness cho thấy vẫn còn rủi ro suy luận xác suất (t max = {la['t_closeness_max']:.3f}).
           Điều này khớp với ý bài báo: ẩn được danh tính chưa đủ, phải xét loại tri thức
           mà dữ liệu cho phép suy ra.
    """)


def main():
    global ARGS
    p = argparse.ArgumentParser(description="DT097 - demo chi tiết từng bước")
    p.add_argument("--dung", action="store_true", help="dừng sau mỗi bước, nhấn Enter để tiếp")
    p.add_argument("--k", type=int, default=5, help="giá trị k của k-anonymity")
    p.add_argument("--l", type=int, default=2, help="giá trị l của l-diversity")
    p.add_argument("--max-suppression", type=float, default=0.05, help="tỉ lệ record tối đa được xóa")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2], help="các seed ngẫu nhiên")
    p.add_argument("--targets", type=int, default=2000, help="số nạn nhân trong mô phỏng tấn công")
    ARGS = p.parse_args()

    RESULTS.mkdir(exist_ok=True)
    sys.stdout = Tee(RESULTS / "demo_chi_tiet.log")
    print("#" * 100)
    print("#  DT097 - ĐÁNH GIÁ k-ANONYMITY, l-DIVERSITY VÀ t-CLOSENESS  -  DEMO CHI TIẾT")
    print(f"#  Cấu hình: k = {ARGS.k}, l = {ARGS.l}, xóa tối đa {ARGS.max_suppression:.0%}, seeds = {ARGS.seeds}")
    print("#" * 100)

    df = buoc_du_lieu()
    buoc_chon_cot(df)
    buoc_do_truoc(df)
    buoc_cay_phan_cap(df)
    results = {"manual": buoc_thu_cong(df), "lattice": buoc_lattice(df)}
    before = generalize(df, {c: 0 for c in QI})
    buoc_so_sanh_dong(df, results)
    buoc_tan_cong(df, results, before)
    buoc_huu_ich(df, results, before)
    buoc_tong_ket(df, results, before)
    print(f"\nToàn bộ nội dung đã lưu vào results/demo_chi_tiet.log")


if __name__ == "__main__":
    main()
