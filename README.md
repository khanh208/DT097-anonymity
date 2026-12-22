# DT097 — Đánh giá k-anonymity, l-diversity và t-closeness

Môn: An toàn và bảo mật hệ thống thông tin · GVHD: ThS. Phạm Trọng Huynh  
Sinh viên: Nguyễn Quốc Khánh (1150080057, 11_ĐH_CNPM1)

Bài báo nền: Jiang & Naumov, *De re/de dicto distinction: a logicians' perspective on data anonymity*,
Journal of Cybersecurity 11(1), 2025, DOI [10.1093/cybsec/tyae025](https://doi.org/10.1093/cybsec/tyae025).
Tóm tắt & dịch: [`docs/Tom_tat_va_dich_bai_bao.md`](docs/Tom_tat_va_dich_bai_bao.md).

Bài báo là lý thuyết logic, **không có bộ dữ liệu đi kèm** ("No mandatory dataset").
Phần thực nghiệm dùng **UCI Adult** (dữ liệu công khai, giấy phép CC BY 4.0) làm dữ liệu thay thế.

## Cách chạy

```bash
pip install -r requirements.txt
python download_data.py        # tải UCI Adult + kiểm tra mã băm SHA-256
python main.py                 # demo đầy đủ (~2 phút, gồm khảo sát nhiều mức k)
python main.py --no-sweep      # chỉ demo chính (~30 giây)
python demo_chi_tiet.py        # demo CHI TIẾT 10 bước, có giải thích (dùng khi thuyết trình)
python demo_chi_tiet.py --dung # như trên, dừng sau mỗi bước, nhấn Enter để tiếp
python cuoi_ky.py              # PHẦN CUỐI KỲ đầy đủ (~5 phút, gồm khảo sát t và k)
python cuoi_ky.py --no-sweep   # phần cuối kỳ, chỉ bảng so sánh chính (~1 phút)
python -m pytest tests         # 16 bài kiểm thử (11 giữa kỳ + 5 cuối kỳ)
```

Tham số: `--k 5 --l 2 --max-suppression 0.05 --seeds 0 1 2 --targets 2000 --k-sweep 2 5 10 20 50`.
Xem giải thích từng tham số: `python main.py --help`.

## Quy trình thực hiện

```
UCI Adult (48.842) -> làm sạch (bỏ '?', bỏ trùng) = 45.175 record
  -> QI = age, sex, education, marital_status, occupation, native_country ; thuộc tính nhạy cảm = income
  -> TRƯỚC: đo k / l / t / rủi ro định danh lại
  -> ẨN DANH:  Thủ công (mức tổng quát hóa cố định theo brief + xóa record vi phạm)
               Lattice  (thử 1.440 phương án tổng quát hóa, chọn phương án mất ít
                         thông tin nhất mà vẫn thỏa k, l và xóa <= 5% record)
  -> SAU: đo lại + mô phỏng tấn công (2.000 nạn nhân) + đo tính hữu ích (Logistic Regression)
  -> khảo sát k ∈ {2, 5, 10, 20, 50} × l ∈ {1, 2}
```

## Kết quả chính (k = 5, l = 2; tấn công/hữu ích lấy trung bình 3 seed)

| Chỉ số | Trước | Thủ công | Lattice |
|---|---:|---:|---:|
| Số record được công bố | 45.175 | 39.940 | 43.000 |
| Số equivalence class | 17.071 | 304 | 187 |
| k-anonymity | 1 | 5 | 5 |
| Record duy nhất (%) | 24,46 | 0,00 | 0,00 |
| Rủi ro định danh trung bình | 0,3779 | 0,0076 | 0,0043 |
| l-diversity (min) | 1 | 2 | 2 |
| Record trong nhóm l=1 (%) | 60,81 | 0,00 | 0,00 |
| t-closeness (max) | 0,752 | 0,636 | 0,593 |
| Tỉ lệ record bị xóa (%) | 0,00 | 11,59 | 4,81 |
| Mất mát thông tin (LM) | 0,000 | 0,255 | 0,287 |
| Tấn công: định danh chắc chắn (%) | 23,13 | 0,00 | 0,00 |
| Tấn công: biết chắc income (%) | 60,08 | 0,00 | 0,00 |
| Hữu ích: độ chính xác | 0,8317 | 0,8023 | 0,8126 |
| Hữu ích: ROC-AUC | 0,8829 | 0,8535 | 0,8560 |
| Thời gian ẩn danh (giây) | — | ~0,1 | ~7 |

Nhận xét rút ra từ số liệu trên:
- Trước ẩn danh, **24,5% record là duy nhất** theo 6 QI, và kẻ tấn công biết chắc income của **60%** nạn nhân.
- Sau ẩn danh (k=5, l=2), cả hai tỉ lệ về **0%**. Độ chính xác của mô hình dự đoán income giảm khoảng 2–3 điểm phần trăm.
- **Lattice** tuân thủ giới hạn xóa ≤5%, nên giữ lại nhiều record hơn và hữu ích hơn phương pháp thủ công. Phương pháp thủ công phải xóa 11,6%.
- **l-diversity (dạng đếm giá trị khác nhau) yếu với thuộc tính chỉ có 2 giá trị.** Ở demo định danh lại, nhóm của nạn nhân vẫn có 99,7% `<=50K`. Đây là lý do cần **t-closeness**: t lớn nhất vẫn khoảng 0,6.

Số liệu đầy đủ nằm trong `results/metrics.csv` và `results/k_sweep.csv`. Biểu đồ nằm trong `results/figures/`.

## Phần cuối kỳ (`cuoi_ky.py`)

Ba cải tiến, so với Lattice giữa kỳ (k = 5, l = 2, xóa ≤ 5%):

1. **Lattice + ràng buộc t-closeness** (`lattice_anonymize(..., t=0.2)`): nhóm nào lệch phân phối income quá t so với toàn bảng sẽ bị xóa; phương án phải xóa > 5% bị loại.
2. **Lattice + LM có trọng số** (`weights=`): trọng số cột = mức giảm độ chính xác khi bỏ cột đó (hôn nhân 0,463; học vấn 0,168; nghề 0,166; tuổi 0,110; giới, quốc gia 0,046 — tối thiểu 5%/cột).
3. **Mondrian** (`src/mondrian.py`): chia đôi dữ liệu đệ quy tại trung vị, chỉ cắt khi cả hai nửa còn thỏa k, l (và t). Làm mờ cục bộ, **không xóa record**.

| Chỉ số (TB 3 seed) | Lattice GK | Lattice+TS | Lattice+t | Mondrian | Mondrian+t |
|---|---:|---:|---:|---:|---:|
| Tỉ lệ xóa (%) | 4,81 | 4,81 | 1,78 | 0 | 0 |
| Số equivalence class | 187 | 187 | 61 | 2.664 | 507 |
| Rủi ro định danh TB | 0,0043 | 0,0043 | 0,0014 | 0,0590 | 0,0112 |
| t-closeness max | 0,593 | 0,593 | **0,200** | 0,733 | **0,200** |
| Mất mát LM | 0,287 | 0,287 | 0,673 | **0,066** | 0,415 |
| Kẻ tấn công đoán đúng income (%) | 82,53 | 82,53 | **75,33** | 83,78 | **75,33** |
| Độ chính xác | 0,8126 | 0,8126 | 0,7509 | **0,8273** | 0,7506 |
| Thời gian (giây) | ~8 | ~8 | ~8 | ~1,4 | ~0,5 |

(Đoán bừa "≤50K" cho mọi người đúng 75,20%. Dữ liệu gốc: độ chính xác 0,8317, đoán đúng income 87,58%.)

Nhận xét:
- **t-closeness chặn được rò rỉ de dicto**: với t = 0,2, kẻ tấn công chỉ đoán đúng income ngang mức đoán bừa (75,3%). Cô gái trong demo giữa kỳ (nhóm 99% ≤50K) nay nằm trong nhóm 13.457 người với 88,5% ≤50K.
- **Cái giá**: bài toán hữu ích ở đây chính là dự đoán income từ QI — đúng thứ t-closeness cố ý chặn — nên độ chính xác về ≈ 0,75 (F1 ≈ 0). Đây là xung đột bản chất, không phải lỗi cài đặt.
- **Mondrian** giữ dữ liệu chi tiết hơn nhiều (LM 0,066 so với 0,287), không xóa ai, chính xác hơn và nhanh hơn Lattice; đổi lại nhóm nhỏ hơn nên rủi ro định danh TB cao hơn (vẫn ≤ 1/k = 0,2).
- **LM có trọng số** cho cùng phương án ở k = 5; khác biệt xuất hiện ở k lớn: k = 50 độ chính xác 0,8181 so với 0,8084.
- Khảo sát t: chặn được rò rỉ income khi t ≤ 0,3; Mondrian luôn mất ít thông tin hơn Lattice ở mọi t ≥ 0,2.

Kết quả: `results/cuoi_ky/` (metrics_cuoi_ky.csv, t_sweep.csv, k_sweep_cuoi_ky.csv, figures/t_sweep.png, figures/k_sweep_mondrian.png, run_cuoi_ky.log, run_config_cuoi_ky.json).

## Cấu trúc thư mục

```
DT097/
├── data/raw/                 adult.data, adult.test (dữ liệu gốc UCI)
├── data/processed/           adult_clean.csv (dữ liệu đã làm sạch)
├── src/preprocessing.py      đọc, làm sạch, chọn QI / thuộc tính nhạy cảm
├── src/anonymization.py      cây phân cấp, tổng quát hóa, xóa record, Thủ công & Lattice (+ t, trọng số)
├── src/mondrian.py           Mondrian - làm mờ cục bộ đa chiều (cuối kỳ)
├── cuoi_ky.py                chạy các thí nghiệm cuối kỳ -> results/cuoi_ky/
├── src/metrics.py            k, l, t, rủi ro theo equivalence class
├── src/evaluation.py         mô phỏng tấn công, đo tính hữu ích
├── tests/test_pipeline.py    kiểm thử đơn vị và kiểm thử trường hợp lỗi
├── results/                  CSV, biểu đồ, run.log, run_config.json (seed, phiên bản, mã băm)
├── docs/                     bài báo gốc, tóm tắt & bản dịch, slide
├── HinhVe_drawio/            sơ đồ trong báo cáo (.drawio + .png + links.txt)
├── HinhAnh/                  ảnh chụp màn hình và hình dùng trong báo cáo
├── BangBieu/                 các bảng trong báo cáo (CSV)
├── download_data.py
└── main.py
```

Các tệp lớn sinh lại được không đưa lên repository (xem `.gitignore`): `data/processed/`,
`data/raw/adult.zip` và các bảng dữ liệu đã ẩn danh `results/**/adult_*.csv`.
Chạy `python main.py` và `python cuoi_ky.py` để tạo lại.

## Định nghĩa các chỉ số

- **k-anonymity:** kích thước nhỏ nhất của equivalence class, tức nhóm record trùng giá trị QI.
- **Rủi ro định danh lại** (mô hình *prosecutor*, kẻ tấn công biết nạn nhân có trong bảng):
  - rủi ro của một record = 1 / kích thước nhóm;
  - rủi ro tối đa = 1/k;
  - rủi ro trung bình = số nhóm / số record.
- **l-diversity:** số giá trị income khác nhau trong mỗi nhóm.
- **t-closeness:** khoảng cách EMD giữa phân phối income trong nhóm và phân phối của toàn bảng. Với thuộc tính phân loại, mọi cặp giá trị khác nhau có khoảng cách bằng nhau, nên EMD = ½·Σ|pᵢ − qᵢ|.
- **Mất mát thông tin (Loss Metric — LM, Iyengar 2002):**
  - tuổi: (độ rộng khoảng − 1) / (tuổi lớn nhất − tuổi nhỏ nhất);
  - thuộc tính phân loại: (số giá trị gốc bị gộp − 1) / (tổng số giá trị − 1);
  - record bị xóa tính mất mát = 1.
- **Mô phỏng tấn công liên kết:** kẻ tấn công biết QI gốc của nạn nhân và biết cây phân cấp.
  - Xác suất đoán đúng = 1 / số record khớp; bằng 0 nếu nạn nhân đã bị xóa.
  - "Biết chắc income" nghĩa là mọi người trong nhóm khớp có cùng income (l = 1).
- **Tính hữu ích:** độ chính xác, F1, ROC-AUC của mô hình Logistic Regression dự đoán income chỉ từ 6 QI.

## Giới hạn

- Không so sánh trực tiếp được với "kết quả của bài báo", vì bài báo không có thực nghiệm.
- Thuật toán ẩn danh cho kết quả cố định, nên thời gian chạy được đo lặp 3 lần. Mô phỏng tấn công và đo tính hữu ích dùng 3 seed; độ lệch chuẩn lưu ở các cột `*_std` trong CSV.
- Khi đo tính hữu ích, tập kiểm tra bỏ các record bị xóa, nên tập kiểm tra của các phương pháp khác nhau một chút.
- Tên cột trong các file CSV giữ tiếng Anh để chương trình khác đọc lại dễ dàng.
