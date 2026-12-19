# Task tuần 3: chuyển sang dữ liệu Dunnhumby và phân bổ ưu đãi theo RFM

File đi kèm: `notes/tuan-3/rfm_segmentation_tham_khao.py` là bản cài đặt tham khảo phương pháp RFM ở mục 3, đã chạy và kiểm tra trên bản 84.51° của bộ dữ liệu. Port logic của nó vào `src/`, không import trực tiếp từ `notes/`.

## 0. Chế độ chạy tự động

Mình giao task này rồi đi ngủ, **không có ai trả lời câu hỏi** cho đến sáng. Vì vậy:

- **Làm liền một mạch Giai đoạn 0 → 6** ở mục 5. Không dừng chờ duyệt, không dùng công cụ hỏi người dùng (AskUserQuestion), không kết thúc lượt chỉ để hỏi.
- Gặp chỗ cần quyết định: chọn theo các quy tắc ở mục 0.1, ghi quyết định và lý do vào `notes/tuan-3/gia-dinh-va-cau-hoi.md`, rồi làm tiếp.
- Một giai đoạn bị kẹt (thử sửa 3 lần vẫn lỗi): commit phần đã chạy được, ghi rõ lỗi vào báo cáo, làm tiếp các giai đoạn không phụ thuộc vào nó.
- Cuối cùng **luôn** viết `notes/tuan-3/bao-cao-chay-tu-dong.md` (mục 7), kể cả khi chưa xong hết. Đây là file mình đọc đầu tiên buổi sáng.

An toàn (bắt buộc):

- Làm trên nhánh mới `tuan-3-dunnhumby` tạo từ `main` (mốc trước tuần 3 là commit `8aa9d31`). Commit sau mỗi giai đoạn, message tiếng Việt ngắn. **Không push, không merge vào `main`.**
- **Việc đầu tiên trước mọi commit:** cập nhật `.gitignore` để bỏ qua `data/raw/dunnhumby/` và `data/interim/`, rồi kiểm tra bằng `git check-ignore` và `git status`. Không dùng `git add -A` hay `git add .`; chỉ add đúng đường dẫn file code/tài liệu.
- Repo đang public: không commit dữ liệu gốc Dunnhumby, file của Thịnh, hay bất kỳ file nào có `household_key` của từng hộ (cùng quy tắc với `client_id` trước đây).
- Không xóa file X5 khỏi ổ đĩa; chỉ đưa X5 ra khỏi luồng chính. Không dùng `git reset --hard`, `git clean`, `git checkout -- .`.
- `src/data_driven/` (phần A) là code của Thịnh: chỉ đổi đầu vào và đầu ra sang Dunnhumby, giữ nguyên thuật toán. Ghi mọi thay đổi ở phần này vào `notes/thay-doi-phan-A-tuan-3.md` để Thịnh review.
- Dùng `src/paths.py` cho đường dẫn và `src/config.py` cho mọi tham số. Máy Windows: dùng `pathlib`. Lệnh chạy lâu thì chạy ở foreground và chờ xong.

### 0.1 Quy tắc tự quyết định

- **Phương pháp ở mục 3 là cố định.** Nếu kiểm chứng ở mục 4 cho kết quả trái với nó, vẫn giữ phương pháp, chỉ ghi kết quả và câu hỏi vào báo cáo.
- **File của Thịnh có nhiều phiên bản:** cùng một loại thì dùng bản mới nhất (`_v2` trước `_simple` trước bản không hậu tố), sau khi kiểm tra cột và số dòng hợp lý. Với `hh_campaign.csv` và `hh_campaign_pre112.csv`: đọc cả hai, chọn bản không làm rò rỉ thông tin sau ngày bắt đầu chiến dịch; không phân biệt được thì dùng `hh_campaign.csv`. Ghi lý do.
- **Phần A không chạy được trên Dunnhumby:** giữ nguyên code của Thịnh trên nhánh, thêm một mô hình uplift tạm (T-learner bằng scikit-learn, đặc trưng ở mục 3.4) ghi rõ "TẠM — chờ Thịnh thay", để luồng chạy được từ đầu đến cuối.
- **Thiếu tham số** (ví dụ ngân sách `B`): chọn giá trị hợp lý, đặt trong `config.py`, ghi lại. Ngân sách mặc định gợi ý: 50% tổng chi phí kỳ vọng nếu gửi cho mọi hộ có uplift > 0.
- **Không tìm thấy dữ liệu ở mục 2:** tìm thư mục tên `dunnhumby_The-Complete-Journey CSV` và thư mục `output` chứa `hh_campaign.csv` trong Downloads, Desktop, Documents của người dùng; tìm thấy thì chép vào đúng chỗ ở mục 2. Không thấy thì làm các phần không cần dữ liệu (code, test với dữ liệu giả) và ghi rõ trong báo cáo.

## 1. Bối cảnh

Cô không chấp nhận bản tuần 2 vì **chia 10 nhóm khách hàng** và **gán gói 5k/10k/20k** mà không có căn cứ. Yêu cầu tuần 3:

1. Thay dữ liệu X5 bằng Dunnhumby "The Complete Journey". X5 chỉ có cờ gửi SMS có/không, không có chi phí; Dunnhumby có chiến dịch, coupon, lượt đổi và số tiền giảm.
2. Phân khúc và phân bổ ưu đãi dựa trên RFM (bài Miglautsch 2000, "Thoughts on RFM scoring", đã có trong `references/`).
3. Giữ luồng DSS lai: học máy nhân quả (data-driven) → PROMETHEE (model-driven) → quy hoạch tuyến tính (bắt buộc).

## 2. Dữ liệu

Mình đã chép sẵn dữ liệu vào repo (cả hai thư mục phải nằm trong `.gitignore`):

- 8 file CSV gốc Dunnhumby → `data/raw/dunnhumby/`
- 10 file trong `output/` của Thịnh → `data/interim/dunnhumby_thinh/`

Bảng gốc Dunnhumby (giảm giá ghi bằng **số âm**, thời gian là số thứ tự ngày `DAY`):

| File | Cột chính | Dùng cho |
| --- | --- | --- |
| transaction_data.csv (135 MB) | household_key, BASKET_ID, DAY, PRODUCT_ID, QUANTITY, SALES_VALUE, STORE_ID, RETAIL_DISC, TRANS_TIME, WEEK_NO, COUPON_DISC, COUPON_MATCH_DISC | R, F, M; mệnh giá coupon |
| campaign_table.csv | DESCRIPTION, household_key, CAMPAIGN | ai được gửi chiến dịch |
| campaign_desc.csv | DESCRIPTION, CAMPAIGN, START_DAY, END_DAY | mốc thời gian chiến dịch |
| coupon.csv | COUPON_UPC, PRODUCT_ID, CAMPAIGN | coupon áp cho sản phẩm nào |
| coupon_redempt.csv | household_key, DAY, COUPON_UPC, CAMPAIGN | ai đổi coupon |
| hh_demographic.csv | household_key + nhân khẩu học (chỉ một phần hộ) | đặc trưng phụ |
| product.csv | PRODUCT_ID + ngành hàng | không bắt buộc |
| causal_data.csv (663 MB) | trưng bày, tờ rơi | **không đọc** trong task này |

File của Thịnh trong `output/`: `campaign_cost.csv`, `campaign_cost_simple.csv`, `campaign_cost_v2.csv`, `campaign_type_cost.csv`, `campaign_type_cost_simple.csv`, `campaign_type_cost_v2.csv`, `hh_campaign.csv`, `hh_campaign_pre112.csv`, `priceProduct.csv`, `unmatched_diagnosis.csv`. Chưa có mô tả: ở Giai đoạn 0, đọc từng file (cột, số dòng, khóa, vài dòng mẫu), suy ra nó là gì và dùng vào đâu. Có nhiều phiên bản (`simple`, `v2`, `pre112`) thì chọn theo mục 0.1 và ghi lại khác biệt giữa các bản.

Khi đọc `transaction_data.csv`, khai báo dtypes gọn (int32/float32) và chỉ đọc cột cần dùng.

## 3. Phương pháp đã chốt (không tự đổi)

### 3.1 Chấm điểm RFM và xếp hạng

- Ngày tính `ref`: mặc định = `DAY` lớn nhất + 1. Khi tạo đặc trưng cho mô hình nhân quả, `ref` = `START_DAY` của chiến dịch, chỉ dùng giao dịch **trước** ngày đó để không rò rỉ thông tin.
- R = `ref` − `DAY` mua gần nhất; F = số `BASKET_ID` khác nhau; M = tổng `SALES_VALUE`. Tính trên toàn bộ lịch sử trước `ref`.
- Chấm 1–5 theo ngũ phân vị, **giá trị bằng nhau luôn cùng điểm**: `cuts = x.quantile([.2, .4, .6, .8])`, `điểm = 1 + np.searchsorted(cuts, x, side="left")`. Với R (càng ít ngày càng tốt) lấy `6 − điểm`.
- Điểm tổng `S = R + F + 3M`, tức `WEIGHTS = (1, 1, 3)` trong config.
- Hạng = `floor(S / 5 + 0.5)`:

| Hạng | Tên | S |
| --- | --- | --- |
| 5 | Kim cương | 23–25 |
| 4 | Vàng | 18–22 |
| 3 | Bạc | 13–17 |
| 2 | Đồng | 8–12 |
| 1 | Ngủ đông | 5–7 |

- Bỏ phân khúc 10 nhóm (K-Means / 15 đặc trưng hay cách chia nào đang có) khỏi luồng chính.

### 3.2 Mức ưu đãi rút từ coupon thật

- Nối `coupon_redempt` → `coupon` (theo COUPON_UPC, CAMPAIGN) → `transaction_data` cùng `household_key`, `DAY`, `PRODUCT_ID` và `COUPON_DISC < 0`. Bỏ trùng theo (household_key, COUPON_UPC, CAMPAIGN, DAY). Mệnh giá = `abs(COUPON_DISC)` làm tròn 2 chữ số.
- Ba mức = P10 (thấp), P50 (chuẩn), P95 (cao, cũng là trần) của mệnh giá, `quantile(..., interpolation="nearest")`. Xóa hẳn 5k/10k/20k khỏi code và config.
- Báo tỷ lệ khớp được (bản 84.51° khớp 986/2.102 = 47%) và đối chiếu với `unmatched_diagnosis.csv` của Thịnh.

### 3.3 Phân bổ gói theo hạng

- Giá trị mục tiêu của hạng t = `P50 × median(M của hạng t) / median(M của hạng 3)`.
- Làm tròn về mức gần nhất trong {P10, P50, P95} theo thang log; mục tiêu < `P10 / 2` → 0 (không gửi); lớn hơn P95 → P95.
- `p_redeem(t)` = tỷ lệ cặp (hộ, chiến dịch) trong `campaign_table` mà hộ đã đổi ≥ 1 coupon của chiến dịch đó. Hạng có < 50 cặp thì `p_redeem_cost` mượn tỷ lệ của hạng liền trên (để chi phí không bằng 0).
- Gói của hộ = gói của hạng. Hạng có gói 0 (Ngủ đông) chỉ nhận mức P10 khi uplift > 0.
- Chi phí kỳ vọng `c_i = gói_i × p_redeem_cost(hạng của i)`.

### 3.4 Ghép với nhân quả, PROMETHEE và quy hoạch tuyến tính

- **Nhân quả (phần A):** dùng bảng hộ–chiến dịch của Thịnh nếu hợp lý; can thiệp = hộ được gửi chiến dịch, kết quả = chi tiêu hoặc đổi coupon sau chiến dịch. Thêm R, F, M, S, hạng tính tại `START_DAY` làm đặc trưng. Đầu ra bắt buộc: mỗi `household_key` một giá trị `uplift`.
- **PROMETHEE:** phương án = từng hộ. Tiêu chí: `uplift` (max), `S` (max), `c_i` (min). Trọng số và hàm ưu tiên đặt trong config; giữ nguyên phần cài PROMETHEE I/II/III hiện có. Nếu code hiện tại đang xếp hạng nhóm hoặc gói thay vì từng hộ, nêu cách chuyển trong kế hoạch.
- **Quy hoạch tuyến tính:** `max Σ φ_i x_i` với `Σ c_i x_i ≤ B`, `0 ≤ x_i ≤ 1`, `x_i = 0` nếu `uplift_i ≤ 0`. φ_i là dòng vượt trội ròng PROMETHEE II. Ngân sách `B` đặt trong config; giữ phân tích độ nhạy theo `B` và trọng số tiêu chí.
- Bảng phân bổ cuối (chỉ để local): household_key, hạng, gói, uplift, φ, x, chi phí.

## 4. Kiểm chứng (chạy trên bản gốc Dunnhumby)

- Ba mốc cắt ở 25%, 50%, 67% khoảng `DAY`. Ở mỗi mốc: RFM tính bằng giao dịch trước mốc; đo sau mốc ba kết quả:
  - phản hồi: trong các hộ được gửi chiến dịch bắt đầu sau mốc, hộ có đổi coupon không (AUC);
  - còn hoạt động: có mua trong 30 ngày cuối dữ liệu (AUC);
  - chi tiêu sau mốc (Spearman).
- Lưới trọng số (1..3)³, bỏ bộ là bội số của bộ khác → 25 bộ; xếp theo trung bình ba chỉ số qua ba mốc.
- Số hạng k = 3..10 (chia S thành k nhóm bằng nhau theo rank): đếm số cặp hạng liền kề có tỷ lệ phản hồi không tăng, cộng qua ba mốc.
- **Ghi vào mục "Cần quyết định" của báo cáo** (không dừng lại) nếu: 1:1:3 không nằm trong top 3; hoặc k = 5 có đảo thứ tự; hoặc ba mức P10/P50/P95 không nằm trong các mệnh giá phổ biến nhất.

Số tham chiếu trên bản 84.51° (để đối chiếu, **không** ép bản gốc phải trùng):

- 2.469 hộ, 155.848 giỏ; 1,3% hộ chỉ mua 1 lần.
- Ngưỡng ngũ phân vị: R 2/5/11/26 ngày; F 16/32/55/95 giỏ; M 357/872/1.628/2.986 USD.
- Hạng 5→1: 383/598/557/521/410 hộ; p_redeem 17,1% / 10,9% / 6,4% / 3,2% / 0%.
- Mệnh giá: 1,00 USD (57%), 0,50 USD (17%); P10/P50/P95 = 0,5 / 1 / 2 USD; gói theo hạng 2 / 2 / 1 / 0,5 / 0.
- Trọng số: 1:1:3 đứng đầu, 3:2:1 xếp 24/25. Đảo thứ tự k = 3..10: 0, 0, 0, 1, 1, 1, 6, 5.

## 5. Các giai đoạn

0. **Khảo sát và kế hoạch** (không dừng lại):
   - Tạo nhánh, sửa `.gitignore` và kiểm tra như mục 0 trước tiên.
   - Đọc `CLAUDE.md`, `docs/luong_he_thong.md`, `notes/cau-hoi-mo.md`, toàn bộ `src/`, `tests/`.
   - Liệt kê mọi chỗ dùng X5 (`client_id`, `uplift_train`, `clients.csv`...), mọi chỗ tạo 10 nhóm và mọi chỗ có 5k/10k/20k (grep `5000`, `10000`, `20000`, `n_clusters`, `KMeans`, `client_segments`).
   - Mô tả 10 file của Thịnh như mục 2.
   - Ghi kế hoạch (file thêm, sửa, chuyển ra khỏi luồng chính; cách PROMETHEE chuyển sang phương án = từng hộ) vào `notes/tuan-3/ke-hoach.md`, rồi làm tiếp ngay.
1. **Dữ liệu:** loader Dunnhumby trong `src/` (đổi dấu giảm giá sang dương, dtypes gọn), cập nhật `paths.py`, `config.py`, `.gitignore`.
2. **RFM:** `src/model_driven/rfm.py` (chấm điểm, xếp hạng, mức ưu đãi, phân bổ, kiểm chứng) và `tests/test_rfm.py`, tối thiểu gồm:
   - giá trị bằng nhau cùng điểm; R đảo chiều;
   - (5,5,5) → hạng 5, (1,1,1) → hạng 1; biên S = 7/8, 12/13, 17/18, 22/23; S/5 không bao giờ ra x,5 với 1:1:3;
   - ánh xạ gói: làm tròn theo log, dưới P10/2 → 0, trần P95; hạng < 50 cặp mượn tỷ lệ hạng trên;
   - loader đổi COUPON_DISC âm thành dương.
3. **Phần A sang Dunnhumby** theo mục 3.4, ghi `notes/thay-doi-phan-A-tuan-3.md`.
4. **PROMETHEE và quy hoạch tuyến tính** với hạng, gói, chi phí mới; cập nhật các file kết quả (allocation, ranking, bang_danh_gia, sensitivity); 20 test trong `tests/test_promethee.py` vẫn pass.
5. **Kiểm chứng** theo mục 4 và viết `docs/rfm_ket_qua.md` (mục 6).
6. **Chạy lại toàn bộ từ đầu** bằng một lệnh, `pytest`, cập nhật `docs/luong_he_thong.md`, `CLAUDE.md`, `requirements.txt`, rồi tóm tắt thay đổi.

## 6. `docs/rfm_ket_qua.md` (mình sẽ dùng để cập nhật báo cáo gửi cô)

Chỉ số tổng hợp, không có dữ liệu từng hộ:

1. Dữ liệu: số hộ, số giỏ, khoảng DAY, số dòng mỗi bảng dùng.
2. Ngưỡng ngũ phân vị của R, F, M.
3. Bảng trọng số: R, F, M riêng; 1:1:3; 1:1:1; 3:2:1; thứ hạng của 3:2:1 trong 25 bộ.
4. Số lần đảo thứ tự với k = 3..10.
5. Bảng 5 hạng: số hộ, % hộ, % doanh thu, R/F/M trung vị, số cặp được gửi, p_redeem.
6. Mệnh giá coupon: số lượt khớp/tổng, 6 mệnh giá phổ biến nhất kèm %, P10/P50/P95, % lượt đổi trên P95.
7. Phân bổ: giá trị mục tiêu, gói, p_redeem_cost, chi phí kỳ vọng mỗi hạng.
8. Kết quả quy hoạch tuyến tính ở ngân sách mặc định: số hộ được gửi theo hạng, tổng chi phí, tổng uplift.
9. Khác biệt so với số tham chiếu 84.51° và các câu hỏi còn mở.

## 7. `notes/tuan-3/bao-cao-chay-tu-dong.md` (viết cuối cùng, luôn có)

Ngắn gọn, đọc trong 5 phút:

1. Trạng thái từng giai đoạn 0–6: xong / xong một phần / kẹt, kèm commit hash.
2. Kết quả `pytest` (số test pass/fail) và lệnh chạy lại toàn bộ luồng.
3. Các quyết định đã tự chọn (tóm từ `gia-dinh-va-cau-hoi.md`).
4. Mục "Cần quyết định": những gì mình cần hỏi Thịnh hoặc cô.
5. Việc còn lại, theo thứ tự ưu tiên.

## 8. Tiêu chí hoàn thành

- `pytest` pass toàn bộ (test cũ + test mới).
- Một lệnh chạy lại cả luồng từ dữ liệu gốc đến bảng phân bổ.
- Grep trong `src/` không còn X5, 10 nhóm hay 5k/10k/20k trong luồng chính.
- `git status` không có file dữ liệu hay file có `household_key` bị theo dõi.
- Đã viết `docs/rfm_ket_qua.md` và `notes/tuan-3/bao-cao-chay-tu-dong.md`.
