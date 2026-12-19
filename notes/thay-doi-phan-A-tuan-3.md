# Thay đổi phần A (`src/data_driven/`) ở tuần 3 — để Thịnh review

> Sinh (qua Claude, chạy tự động 18/12/2026), nhánh `tuan-3-dunnhumby`. Bản X5 gốc của Thịnh: commit `8aa9d31`,
> bản sao ở `archive/x5_tuan2/src/data_driven/`. Xem diff: `git diff 8aa9d31 -- src/data_driven/`.
> Nguyên tắc: **chỉ đổi đầu vào và đầu ra sang Dunnhumby, giữ nguyên thuật toán.**

## 1. `features.py` — viết lại phần đọc dữ liệu

| Trước (X5) | Sau (Dunnhumby) |
| --- | --- |
| Đọc `purchases.csv` (polars streaming), `clients.csv`, `uplift_train.csv`; 1 dòng / `client_id` | Đọc **`hh_campaign.csv` của Thịnh** (75.000 cặp hộ × chiến dịch); `TREATED` → `T`, `SPEND_PER_WEEK` → `Y` |
| 15 đặc trưng mua hàng + hồ sơ | Giữ các cột đặc trưng của Thịnh: `WINDOW_DAYS, OTHER_ACTIVE_CAMPAIGNS, PRE_SPEND, PRE_BASKETS, PRE_AVG_BASKET, PRE_DISTINCT_PRODUCTS, PRE_DISCOUNT_SHARE, PRE_RECENCY, PAST_CAMPAIGNS, PAST_REDEMPTIONS, HAS_DEMO` + one-hot `CAMPAIGN_TYPE` và 7 cột `DEMO_*` |
| — | **Thêm** 8 cột RFM tính tại `START_DAY` (chỉ giao dịch `DAY < START_DAY`): `RFM_recency_days, RFM_frequency, RFM_monetary, RFM_R, RFM_F, RFM_M, RFM_S, RFM_tier` (hàm `rfm_tai_ngay` trong `src/model_driven/rfm.py`). Hộ chưa mua trước START_DAY: F = M = 0, điểm 1/1/1 |
| — | **Bỏ** `PRE_COUPON_PRODUCT_SPEND` (phụ thuộc danh sách sản phẩm của từng chiến dịch, không có cho chiến dịch giả định). Các cột kết quả (`SPEND, BASKETS, COUPON_PRODUCT_SPEND, REDEEMED`) không làm đặc trưng |
| Điền thiếu: tuổi, recency | `PRE_AVG_BASKET`, `PRE_DISCOUNT_SHARE` thiếu (không mua trong 56 ngày) → 0; `PRE_RECENCY` thiếu (chưa từng mua, 70 dòng) → số ngày từ đầu dữ liệu |
| Ghi `data/processed/features.parquet` | Ghi `data/processed/ho/features_train.parquet` (75.000 dòng) và **`ho/features_score.parquet`** (2.500 hộ) — local, gitignore |

**Bảng chấm điểm (mới).** Để có **một uplift cho mỗi hộ**, tính đặc trưng của từng hộ tại `ref = 712` (DAY lớn nhất + 1)
cho một chiến dịch giả định: loại `TypeA`, `WINDOW_DAYS` = trung vị của TypeA (48 ngày), `OTHER_ACTIVE_CAMPAIGNS = 0`
(cả ba trong `src/config.py`). Hàm `dac_trung_truoc()` **tái tạo công thức của Thịnh** (suy ra từ dữ liệu, chưa có
tài liệu mô tả):

- `PRE_*` trên cửa sổ `[ref − 56, ref)`; `PRE_AVG_BASKET = PRE_SPEND / PRE_BASKETS`;
- `PRE_DISCOUNT_SHARE = giảm / (doanh thu + giảm)`, giảm = RETAIL_DISC + COUPON_DISC + COUPON_MATCH_DISC (đã đổi dấu);
- `PRE_RECENCY = ref − DAY mua cuối`; `PAST_CAMPAIGNS` = số chiến dịch được gửi có `START_DAY < ref`;
  `PAST_REDEMPTIONS` = số lượt đổi có `DAY < ref`.

`kiem_tra_tai_tao()` so công thức này với `hh_campaign.csv` trên **cả 75.000 dòng**: khớp hết (sai lệch lớn nhất
0,009 ở `PRE_DISCOUNT_SHARE`, 0,005 ở `PRE_AVG_BASKET` — do làm tròn / float32; 0 dòng lệch quá 0,011).
**Nhờ Thịnh xác nhận** đây đúng là cách anh tính.

## 2. `run.py` — đổi đầu vào/ra, thuật toán giữ nguyên

Giữ nguyên: `lgbm()`, `logreg()`, X-learner, DR-learner (`min_propensity=0.02, cv=5`), response model, xếp ngẫu nhiên,
5 fold, thứ hạng % trong fold, Qini, uplift top 30%, bootstrap 500 lần, ma trận PROMETHEE chọn mô hình, đồ thị Qini.

Đổi:

1. `load_data()`: đọc `ho/features_train.parquet`, `ho/features_score.parquet`; `assert len(df) == 75_000`.
2. **Fold chia theo hộ**: `StratifiedGroupKFold(groups=household_key)` thay cho `StratifiedKFold` theo dòng.
   Lý do: mỗi hộ có 30 dòng; chia theo dòng thì cùng một hộ ở cả train và test (rò rỉ). Phân tầng `2T + (Y > 0)`
   thay cho `2T + Y` vì Y giờ liên tục.
3. Đơn vị: Y là USD/tuần → bỏ nhân 100 trong đồ thị, nhãn trục, đơn vị `promethee_criteria.csv` = USD/tuần.
4. `predictions.csv` (có id) → `ho/predictions_pairs.csv` (local; thêm cột `CAMPAIGN`, `fold`).
5. **Thêm Bước 4b `fit_full_predict()`**: fit X-learner và DR-learner (cùng cấu hình) trên toàn bộ 75.000 cặp, dự đoán
   cho bảng chấm điểm → `ho/hh_uplift.csv` (`household_key, uplift_x, uplift_dr`). Đây là đầu vào của phần B, C.

Kết quả lần chạy 18/12/2026 (≈ 45 giây):

| | X-learner | DR-learner | Response | Ngẫu nhiên |
| --- | --- | --- | --- | --- |
| Qini (USD/tuần) [KTC 95%] | −1,39 [−1,90; −0,84] | −1,40 [−1,96; −0,82] | −1,56 | +0,34 |
| Uplift từng hộ (Bước 4b): TB / trung vị / % > 0 | +0,42 / +0,09 / 51,3% | +1,69 / +0,66 / 89,8% | | |

Chênh lệch thô T1 − T0 = +34,8 USD/tuần (chưa hiệu chỉnh) trong khi uplift ước lượng chỉ ~0,4–1,7: phần lớn chênh lệch
là do **chọn hộ để gửi** (TypeA gửi 32% hộ, chủ yếu hộ chi tiêu cao), không phải tác động của chiến dịch.

## 3. Câu hỏi cho Thịnh

1. **Qini âm cho cả X và DR** (thấp hơn xếp ngẫu nhiên). Dunnhumby là dữ liệu quan sát: Qini so sánh nhóm T và C trong
   từng phần được nhắm mà không hiệu chỉnh propensity, nên bị nhiễu bởi việc chọn hộ. Có nên đổi sang Qini có trọng số
   IPW / AUUC dựa trên điểm DR (doubly robust) để đánh giá? Trong lúc chờ, luồng vẫn dùng X-learner (`MODEL = "x"`).
2. Y = `SPEND_PER_WEEK` có hợp lý không, hay anh muốn Y = `SPEND` / `BASKETS` / chi tiêu sản phẩm có coupon?
3. Nhóm chứng của chiến dịch c gồm cả hộ đang nhận chiến dịch khác (`OTHER_ACTIVE_CAMPAIGNS` > 0). Có nên loại các
   dòng này, hay giữ và coi là đặc trưng như hiện tại? `OTHER_ACTIVE_CAMPAIGNS` đếm cả chiến dịch bắt đầu sau START_DAY.
4. Bootstrap đang lấy mẫu theo dòng; với dữ liệu bảng (30 dòng / hộ) có nên bootstrap theo hộ?
5. Đặc trưng chiến dịch giả định (TypeA, 48 ngày) để chấm uplift từng hộ: anh có cách khác không (ví dụ trung bình
   uplift của hộ qua 3 loại chiến dịch)?
6. Ngoài `hh_campaign.csv`, các file `campaign_cost*_v2`, `unmatched_diagnosis.csv`, `priceProduct.csv` chỉ dùng để đối
   chiếu; `hh_campaign_pre112.csv` không dùng (cả hai bản đều không rò rỉ, theo quy tắc chọn `hh_campaign.csv`).

## 4. Qini hiệu chỉnh AIPW (19/12/2026, trả lời câu hỏi 1)

`run.py` có thêm bản Qini hiệu chỉnh. Trong mỗi fold, học thêm các mô hình phụ $e(x)$ (LogReg, cắt về [0,02; 0,98]),
$\mu_1(x)$ và $\mu_0(x)$ (LGBM) trên 4 fold còn lại. Pseudo-outcome:
$\Gamma = \mu_1 - \mu_0 + T(Y-\mu_1)/e - (1-T)(Y-\mu_0)/(1-e)$. Sau đó tính đường Qini bằng tổng $\Gamma$ trong phần
được nhắm. Qini thô vẫn giữ trong `results.csv` để tham khảo. Các tiêu chí trong `promethee_matrix.csv` đổi sang bản
hiệu chỉnh (cột `*_dr`). Hình mới: `outputs/figures/qini_dr.png`. Đã kiểm tra trên dữ liệu giả lập có nhiễu chọn mẫu:
xếp theo CATE thật cho Qini hiệu chỉnh > 0; xếp theo biến gây nhiễu cho Qini thô −1,7 và Qini hiệu chỉnh ≈ 0.

Kết quả trên Dunnhumby (USD/tuần, KTC 95% bootstrap):

| Mô hình | Qini thô | Qini hiệu chỉnh | Uplift top 30% hiệu chỉnh |
|---|---|---|---|
| X-learner | −1,39 [−1,90; −0,84] | −0,31 [−0,52; −0,06] | +0,67 [−0,85; +2,33] |
| DR-learner | −1,40 [−1,96; −0,82] | −0,26 [−0,49; +0,01] | +0,61 [−0,98; +2,18] |
| Response model | −1,56 [−2,08; −1,11] | −0,40 [−0,60; −0,20] | +1,10 [−0,61; +2,86] |
| Ngẫu nhiên | +0,34 [−0,07; +0,76] | +0,05 [−0,17; +0,25] | +1,95 [+0,79; +3,20] |

- ATE: chênh lệch thô +34,77 USD/tuần, còn hiệu chỉnh AIPW chỉ +2,35. Phần lớn chênh lệch thô là do chọn hộ để gửi.
- Sau hiệu chỉnh, Qini vẫn âm, dù nhỏ hơn khoảng 4 lần. Chưa mô hình nào xếp hạng tốt hơn ngẫu nhiên. DR − X = +0,06
  [−0,18; +0,29], tức không phân biệt được hai mô hình.
- **Cảnh báo về overlap:** 47,3% số cặp có propensity ngoài [0,02; 0,98] (p1 ≈ 0). Gần một nửa nhóm chứng gần như
  không thể được gửi chiến dịch, nên cả CATE lẫn Qini hiệu chỉnh trên phần này đều dựa vào ngoại suy. Hướng xử lý
  tiếp theo (đề xuất): giới hạn đánh giá trong vùng overlap (ví dụ 0,05 ≤ e ≤ 0,95), hoặc đổi cách chọn nhóm chứng.

## 5. Phương án chính: TypeA + vùng overlap + bootstrap theo hộ (19/12/2026)

Tham số nằm trong `src/config.py` (`UPLIFT_LOAI_CD`, `UPLIFT_CAT_E`, `UPLIFT_MIN_PROPENSITY`, `BOOTSTRAP_THEO_HO`).
`run.py` mặc định chạy phương án chính và ghi `results.csv`, `hh_uplift.csv`, `promethee_matrix.csv`, `qini*.png`.
Lệnh `run.py --toan-bo` chạy mốc cũ (mọi chiến dịch, không cắt, min_propensity 0,02) và chỉ ghi `results_toan_bo.csv`
cùng `qini*_toan_bo.png`.

Lý do chọn (quyết định trước khi xem kết quả của phương án này):
1. Chiến dịch chấm điểm là TypeA; B/C chỉ gửi cho 0,5–11% số hộ, nên 53–61% số cặp có propensity < 0,02.
2. Muốn ước lượng nhân quả thì phải có overlap.
3. Mỗi hộ có nhiều dòng, nên bootstrap theo dòng cho khoảng tin cậy hẹp sai.

Mẫu: 12.500 cặp TypeA (5 chiến dịch) → bỏ 4.246 cặp ngoài [0,05; 0,95] (nhóm T bỏ 17,5%, nhóm C bỏ 41,7%)
→ **8.254 cặp, 2.116 hộ**, T=1 39,8%.

| Qini hiệu chỉnh AIPW [KTC 95%, bootstrap theo hộ] | Mốc (75.000 cặp) | Phương án chính (8.254 cặp) |
|---|---|---|
| X-learner | −0,31 [−0,57; −0,06] | +0,49 [−0,37; +1,42] |
| DR-learner | −0,26 [−0,54; +0,02] | **+1,08 [+0,05; +2,15]** |
| Response model | −0,40 | −0,55 |
| Ngẫu nhiên | +0,05 | +0,25 [−0,47; +0,98] |
| DR − X | +0,06 [−0,21; +0,36] | +0,59 [−0,05; +1,35]; 96% mẫu bootstrap DR > X |

- DR-learner là mô hình duy nhất có Qini hiệu chỉnh > 0 với KTC không chứa 0, và dương ở cả 5 fold
  (+0,43 / +0,36 / +1,06 / +2,39 / +1,15). X-learner có fold âm.
- Uplift top 30% hiệu chỉnh của DR: +2,79 [−0,04; +5,71] USD/tuần.

Hạn chế:
- Mẫu nhỏ (KTC rộng khoảng 2 USD/tuần). Cận dưới của DR chỉ vừa qua 0.
- ATE AIPW trong mẫu là −0,61 USD/tuần và dao động mạnh giữa các fold (−3,4 đến +0,9): chưa thấy tác động trung bình
  dương của TypeA.
- Mô hình phụ của chỉ số cùng họ với DR-learner. Kết luận chỉ đúng cho các hộ "có thể được gửi".
- Có 1.371 / 2.500 hộ (54,8%) có propensity với chiến dịch giả định nằm trong [0,05; 0,95] (cột `trong_overlap` trong
  `hh_uplift.csv`). Phần B, C **chưa dùng** cột này; uplift của các hộ còn lại là ngoại suy.
- Uplift từng hộ đổi nhiều so với trước: X trung bình −1,80, 40,1% hộ > 0; DR trung bình −3,83, 42,6% hộ > 0.

## 6. Đổi sang DR-learner, chỉ dùng hộ trong vùng overlap cho phần B, C (19/12/2026)

- `MODEL = "dr"`, `CHI_HO_OVERLAP = True` (`src/config.py`). `alternatives.build` bỏ hộ có `trong_overlap = False`.
  RFM, hạng, gói, p_redeem vẫn tính trên 2.500 hộ. App đọc `trong_overlap` từ `households.parquet`.
- Phương án: 1.371 hộ (786 có uplift > 0). Theo hạng 5→1: 68 / 416 / 575 / 306 / 6 hộ. Hạng Kim cương gần như luôn
  được gửi (propensity TB 0,97), hạng Ngủ đông gần như không bao giờ (0,015), nên cả hai hạng hầu như không có
  nhóm so sánh.
- LP ở B mặc định 43,18 USD: gửi 378 hộ (6 / 126 / 200 / 46 / 0), uplift kỳ vọng 4.301 USD/tuần.

| | X, mọi hộ (18/12) | DR, mọi hộ | DR, chỉ overlap |
|---|---|---|---|
| Phương án | 2.500 | 2.500 | 1.371 |
| Uplift > 0 | 1.283 | 1.064 | 786 |
| B mặc định (USD) | 114,77 | 62,59 | 43,18 |
| Số hộ gửi | 723 | 654 | 378 |

Lưu ý: uplift kỳ vọng (tổng CATE dự đoán của hộ được chọn) quá lớn so với chi phí. CATE từng hộ còn nhiễu, ATE AIPW
của mẫu TypeA ≈ −0,6 USD/tuần, và LP chọn đúng những hộ có dự đoán cao (winner's curse). Không nên báo cáo con số
này như lợi ích thật.
