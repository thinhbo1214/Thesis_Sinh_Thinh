# Luồng hệ thống (tuần 3): từ dữ liệu Dunnhumby đến kế hoạch phân bổ ưu đãi

> Nhóm: Sinh, Thịnh · Cập nhật 18/12/2026 (nhánh `tuan-3-dunnhumby`).
> Mọi con số lấy từ lần chạy thật `python -m src.run_all` ngày 18/12/2026. Số tổng hợp chi tiết: [rfm_ket_qua.md](rfm_ket_qua.md).
> Bản luồng X5 tuần 2 (10 phân khúc KMeans, gói 5k/10k/20k giả định): `archive/x5_tuan2/luong_he_thong_x5.md`.

---

## 0. Tổng quan

**Bài toán.** Có ngân sách $B$ (USD) cho coupon. Chọn **hộ nào** nhận ưu đãi, với **mệnh giá** rút ra từ coupon thật,
để vừa có tác động nhân quả (uplift) cao, vừa là khách giá trị (RFM), vừa rẻ.

**Thay đổi so với tuần 2** (cô không chấp nhận 10 nhóm và gói 5k/10k/20k không có căn cứ):

| | Tuần 2 (X5) | Tuần 3 (Dunnhumby) |
| --- | --- | --- |
| Dữ liệu | X5: chỉ cờ gửi SMS, không có chi phí | Dunnhumby: chiến dịch, coupon, lượt đổi, số tiền giảm |
| Phân khúc | KMeans 10 cụm | **5 hạng RFM** (Miglautsch 2000), trọng số 1:1:3 đã kiểm chứng |
| Mức ưu đãi | 5.000 / 10.000 / 20.000đ giả định | **P10 / P50 / P95 mệnh giá coupon thật đã đổi** = 0,5 / 1 / 2 USD |
| Phương án PROMETHEE | 30 (phân khúc × gói) | **2.500 hộ** (gói đã do hạng RFM quyết định) |
| Phân bổ | MILP 0/1 theo phân khúc, max Σ uplift | **LP** theo hộ, max Σ φ (luồng ròng PROMETHEE II) |

```
 Dunnhumby gốc ─► [Bước 5] rfm.py ─────────── hạng, gói, c_i ───────────────┐
      │                                                                     ▼
 hh_campaign.csv ─► [Bước 2] features.py ─► [Bước 3-4] run.py ─► uplift ─► [Bước 6] alternatives.py
 (Thịnh)            (+ RFM tại START_DAY)    (X-learner, DR)    từng hộ     (uplift, S, c_i của từng hộ)
                                                                            ▼
                         [Bước 9] sensitivity.py ◄── [Bước 8] allocate.py ◄── [Bước 7] rank_households.py
                         (B, trọng số, mô hình)      (LP, ngân sách B)        (PROMETHEE I/II/III, φ)
```

| # | Lệnh (`python -m ...`) | Bước | Người phụ trách |
| --- | --- | --- | --- |
| 1 | `src.model_driven.rfm --validate` | 5: RFM, mức ưu đãi, gói, kiểm chứng | Sinh |
| 2 | `src.data_driven.features` | 2: đặc trưng hộ–chiến dịch | Thịnh (Sinh chuyển sang Dunnhumby, chờ Thịnh review) |
| 3 | `src.data_driven.run` | 3–4: mô hình uplift, uplift từng hộ | Thịnh (như trên) |
| 4 | `src.model_driven.alternatives` | 6: phương án = từng hộ | Sinh |
| 5 | `src.model_driven.rank_households` | 7: PROMETHEE | Sinh |
| 6 | `src.model_driven.allocate` | 8: quy hoạch tuyến tính | Sinh |
| 7 | `src.model_driven.sensitivity` | 9: độ nhạy | Sinh |
| 8 | `src.model_driven.bao_cao_rfm` | sinh `docs/rfm_ket_qua.md` | Sinh |

Một lệnh chạy cả 8 bước: `python -m src.run_all` (≈ 80 giây). File hỗ trợ: `src/paths.py`, `src/config.py`
(mọi tham số), `src/dunnhumby.py` (loader: dtypes gọn, đổi dấu giảm giá sang dương).

**Quy tắc dữ liệu (repo public):** dữ liệu gốc (`data/raw/dunnhumby/`), file của Thịnh (`data/interim/`) và mọi kết quả
từng hộ (`data/processed/ho/`, có `household_key`) đều trong `.gitignore`. Chỉ commit CSV tổng hợp.

---

## 1. Bước 5 — `rfm.py`: hạng RFM và mức ưu đãi (Sinh)

**Đầu vào:** `transaction_data`, `campaign_table`, `campaign_desc`, `coupon`, `coupon_redempt`.

**Tính gì** (nguồn: Thoughts on RFM scoring.md, tr. 68 "Customer quintiles", tr. 71 "Weighting"):
1. Tại ngày `ref` = 712 (DAY lớn nhất + 1): $R$ = `ref` − DAY mua gần nhất, $F$ = số giỏ, $M$ = tổng `SALES_VALUE`.
2. Điểm 1–5 theo ngũ phân vị, giá trị bằng nhau cùng điểm; $R$ đảo chiều. Ngưỡng: R 2/5/10/28 ngày, F 32/59/99/163 giỏ,
   M 761/1.635/2.767/5.084 USD.
3. $S = R + F + 3M$; hạng $= \lfloor S/5 + 0{,}5 \rfloor$: 5 Kim cương (384 hộ), 4 Vàng (601), 3 Bạc (587), 2 Đồng (535), 1 Ngủ đông (393).
4. **Mệnh giá thật:** nối lượt đổi → sản phẩm của coupon → dòng giao dịch có `COUPON_DISC`. Khớp 1.277/2.318 lượt (55%).
   P10 / P50 / P95 = **0,5 / 1 / 2 USD** (1 USD chiếm 56% lượt đổi).
5. **Gói theo hạng:** mục tiêu $= P50 \cdot \tilde M_t / \tilde M_3$, làm tròn log về {0,5; 1; 2}, dưới 0,25 → 0:
   gói hạng 5→1 = **2 / 2 / 1 / 0,5 / 0** USD; Ngủ đông nhận 0,5 nếu uplift > 0.
6. **Chi phí kỳ vọng** $c_i = \text{gói}_i \times p_{\text{redeem}}(\text{hạng})$; $p_{\text{redeem}}$ hạng 5→1 = 17,6% / 10,4% / 7,0% / 3,9% / 0%
   (Ngủ đông chỉ 22 cặp < 50 nên mượn 3,9% của hạng 2). $c$ = 0,352 / 0,208 / 0,070 / 0,019 / 0,019 USD.
7. **Kiểm chứng** (3 mốc DAY 178 / 356 / 476): trong 25 bộ trọng số, 1:1:3 đứng đầu, 3:2:1 xếp 24; với k = 5 hạng có
   1 lần đảo thứ tự phản hồi (cộng 3 mốc).

**Đầu ra:** `tier_summary.csv`, `offer_levels.csv`, `face_values.csv`, `rfm_cuts.csv`, `rfm_validation_*.csv`; `ho/rfm.csv` (local).

## 2. Bước 2 — `features.py`: đặc trưng cho mô hình uplift (phần A)

**Đầu vào:** `hh_campaign.csv` của Thịnh — 2.500 hộ × 30 chiến dịch = 75.000 cặp; `TREATED` (T, 9,6% cặp được gửi),
`SPEND_PER_WEEK` (Y, chi tiêu USD/tuần trong cửa sổ chiến dịch), đặc trưng 56 ngày trước `START_DAY`.

**Tính gì:** thêm R, F, M, S, hạng tại `START_DAY` (chỉ giao dịch trước ngày đó); one-hot loại chiến dịch và nhân khẩu học
→ 63 đặc trưng. Tạo thêm **bảng chấm điểm** mỗi hộ một dòng tại ngày 712 cho một chiến dịch TypeA giả định (48 ngày),
bằng đúng công thức của Thịnh (tái tạo khớp trên cả 75.000 dòng).

**Đầu ra:** `ho/features_train.parquet`, `ho/features_score.parquet` (local).

## 3. Bước 3–4 — `run.py`: uplift từng hộ (phần A)

Thuật toán của Thịnh giữ nguyên: X-learner, DR-learner (LightGBM + hồi quy logistic), response model, ngẫu nhiên;
5 fold (chia theo **hộ**), Qini, bootstrap 500 lần. Thêm bước fit toàn bộ và dự đoán cho bảng chấm điểm.

| Mô hình | Qini (USD/tuần) [KTC 95%] | Uplift từng hộ: TB / % > 0 |
| --- | --- | --- |
| X-learner (mặc định) | −1,39 [−1,90; −0,84] | +0,42 / 51,3% |
| DR-learner | −1,40 [−1,96; −0,82] | +1,69 / 89,8% |
| Ngẫu nhiên | +0,34 | |

Qini âm vì dữ liệu **quan sát**: việc gửi chiến dịch không ngẫu nhiên (TypeA nhắm hộ chi tiêu cao), Qini không hiệu chỉnh
propensity. Chênh lệch thô T1 − T0 = +34,8 USD/tuần, trong khi uplift ước lượng chỉ ~0,4–1,7: phần lớn chênh lệch là do
chọn hộ. Chi tiết và câu hỏi cho Thịnh: `notes/thay-doi-phan-A-tuan-3.md`.

**Đầu ra:** `results.csv`, `promethee_matrix.csv` (chọn mô hình), `outputs/figures/qini.png`; `ho/hh_uplift.csv` (local).

## 4. Bước 6 — `alternatives.py`: phương án = từng hộ

Mỗi hộ một phương án với 3 tiêu chí: **uplift** (max, USD/tuần), **S** (max, 5–25), **c_i** (min, USD).
1.283/2.500 hộ có uplift > 0; theo hạng 5→1: 71% / 84% / 62% / 23% / 5%.

## 5. Bước 7 — `rank_households.py`: PROMETHEE I/II/III (Sinh)

Thư viện `promethee.py` giữ nguyên công thức (6 hàm ưu tiên, I/II/III, hai kiểu σ); chỉ vector hóa ma trận quan hệ để chạy
được với 2.500 phương án. Cấu hình (`src/config.py`, đề xuất của Sinh, chưa có trong tài liệu):

| Tiêu chí | Hướng | Trọng số | Hàm ưu tiên | q | p |
| --- | --- | --- | --- | --- | --- |
| uplift | max | 0,50 | Linear | 0,1σ = 0,41 | 1σ = 4,09 |
| S | max | 0,25 | Linear | 1 điểm | 5 điểm (1 hạng) |
| c_i | min | 0,25 | V-shape | | 1σ = 0,12 |

φ trung bình theo hạng 5→1: +0,059 / +0,101 / +0,080 / −0,088 / −0,212. Hạng Vàng có φ cao nhất vì uplift trung bình cao
nhất (1,59 USD/tuần) với chi phí thấp hơn Kim cương. PROMETHEE I/III: không ghi 3,1 triệu cặp ra file, chỉ đếm số cặp
P / I / R theo cặp hạng (`promethee_relations_by_tier.csv`).

**Đầu ra:** `promethee_config.csv`, `promethee_tier_summary.csv`, `promethee_relations_by_tier.csv`;
`ho/ranking.csv`, `ho/bang_danh_gia.csv` (local).

## 6. Bước 8 — `allocate.py`: quy hoạch tuyến tính (Sinh)

$$\max \sum_i \phi_i x_i \quad \text{s.t.} \quad \sum_i c_i x_i \le B,\; 0 \le x_i \le 1,\; x_i = 0 \text{ nếu } \text{uplift}_i \le 0$$

$B$ mặc định = 50% tổng $c_i$ của hộ có uplift > 0 = **114,77 USD**. Nghiệm: **gửi 723 hộ** (hạng 5→1: 111 / 261 / 294 / 56 / 1),
dùng 100% ngân sách, 1 hộ có $x$ phân số; uplift kỳ vọng 2.295 USD/tuần.

**Đầu ra:** `allocation_summary.csv`; `ho/allocation.csv` (household_key, hạng, gói, uplift, φ, x, chi phí — local).

## 7. Bước 9 — `sensitivity.py`: độ nhạy

- Theo $B$ (10%–100% tổng $c_i$): 278 → 1.069 hộ; ở 100% chỉ dùng 86% ngân sách vì LP không chọn hộ có φ ≤ 0.
- Theo trọng số: Jaccard với mặc định 0,60–0,88; trọng số chi phí 0,5 làm nhiều hộ có φ < 0 nên chỉ dùng 60% ngân sách.
- DR-learner thay X-learner: Jaccard 0,41 — lựa chọn hộ **nhạy với mô hình uplift**.

## 8. Hạn chế và việc còn mở

1. Qini âm trên dữ liệu quan sát; cần đánh giá có hiệu chỉnh (Thịnh).
2. k = 5 hạng có 1 lần đảo thứ tự phản hồi ở mốc đầu (chênh 0,6 điểm %).
3. Uplift là doanh thu, chi phí là mệnh giá coupon kỳ vọng — chưa có biên lợi nhuận để tính ROI.
4. LP bỏ qua hộ có φ ≤ 0 (giống Q4 trong `notes/cau-hoi-mo.md`).
5. Chưa làm GAIA, PROMETHEE V. Giao diện mới ở bản cơ bản (Streamlit, localhost; xem mục 9).

## 9. Giao diện (bản cơ bản) — `app/`

Streamlit + Plotly chạy localhost, làm **bản mẫu** để trình bày cách dùng PROMETHEE trên giao diện; kiến trúc web cuối
cùng (cả hai) chưa chốt. App đọc `data/processed/app/` (do `src.model_driven.app_data` xuất, bước cuối của `run_all`)
và gọi lại đúng các hàm của bước 5–9 (`rfm.tinh_tu_bang_ho`, `alternatives.build`, `rank_households.run`,
`allocate.run`, `sensitivity.*`), không viết lại thuật toán. Thanh bên: trọng số PROMETHEE (chuẩn hóa tổng = 1),
hàm ưu tiên + q/p/s, ngân sách B, ngưỡng uplift, trọng số RFM, mô hình uplift. 7 trang: Tổng quan, Phân khúc RFM,
Mức ưu đãi, PROMETHEE, Phân bổ (LP so với 2 cách chọn đơn giản), Độ nhạy, Kiểm chứng RFM.
Mỗi lần đổi tham số tính lại khoảng 1,1 giây trên 2.500 hộ. Hướng dẫn: `notes/tuan-3/bao-cao-giao-dien.md`.

## Phụ lục: lệnh chạy (từ gốc repo, Windows)

```
.venv\Scripts\python -m src.run_all          # cả luồng, ~80 giây
.venv\Scripts\python -m pytest tests -v      # 93 test
.venv\Scripts\streamlit run app/streamlit_app.py   # giao diện
```
