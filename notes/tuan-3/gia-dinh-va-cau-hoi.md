# Giả định và câu hỏi (chạy tự động tuần 3, 18/12/2026)

Mỗi mục: quyết định → lý do. Các câu cần người chốt nằm ở cuối file và trong báo cáo chạy tự động.

## Quyết định đã tự chọn

**D1. Dữ liệu.** Có đủ 8 file gốc trong `data/raw/dunnhumby/` và 10 file của Thịnh trong `data/interim/dunnhumby_thinh/`;
không cần tìm trong Downloads/Desktop.

**D2. `hh_campaign.csv` thay vì `hh_campaign_pre112.csv`.** Hai file chỉ khác 6 cột `PRE_*` (cửa sổ 56 ngày so với 112 ngày
trước START_DAY). Đã tái tạo lại từ dữ liệu gốc: mọi cột `PRE_*`, `PRE_RECENCY`, `PAST_REDEMPTIONS` chỉ dùng `DAY < START_DAY`,
nên **cả hai đều không rò rỉ** thông tin sau ngày bắt đầu → theo quy tắc 0.1 dùng `hh_campaign.csv`.
Ghi chú: `OTHER_ACTIVE_CAMPAIGNS` đếm cả chiến dịch bắt đầu *sau* START_DAY nhưng chồng cửa sổ (biết trước lịch gửi
của nhà bán lẻ, không phải hành vi của hộ) → giữ, ghi chú cho Thịnh.

**D3. Chi phí chiến dịch của Thịnh:** dùng `campaign_cost_v2.csv` / `campaign_type_cost_v2.csv` (bản mới nhất) để đối chiếu.
Chi phí trong luồng chính vẫn theo phương pháp mục 3.2–3.3 của task (mệnh giá coupon thật × p_redeem theo hạng).

**D4. Kết quả Y của phần A = `SPEND_PER_WEEK`** (chi tiêu USD/tuần trong cửa sổ chiến dịch). Lý do: `REDEEMED` của nhóm
không được gửi luôn bằng 0, nên không đo được tác động nhân quả; `SPEND` thô phụ thuộc độ dài cửa sổ (33–162 ngày).

**D5. Uplift "mỗi hộ một giá trị".** Mô hình học trên 75.000 cặp (hộ, chiến dịch) với đặc trưng tại START_DAY; sau đó
fit lại trên toàn bộ và dự đoán cho **một chiến dịch giả định bắt đầu ngày ref = DAY lớn nhất + 1 = 712**, đặc trưng tính
tại 712 bằng đúng công thức của Thịnh (đã kiểm tra tái tạo). Đặc trưng riêng của chiến dịch giả định đặt trong config:
loại TypeA, độ dài cửa sổ = trung vị của TypeA, `OTHER_ACTIVE_CAMPAIGNS = 0`.

**D6. Bỏ hai cột phụ thuộc danh sách sản phẩm của từng chiến dịch** khỏi đặc trưng (`PRE_COUPON_PRODUCT_SPEND`) vì không
định nghĩa được cho chiến dịch giả định; `COUPON_PRODUCT_SPEND`, `SPEND`, `BASKETS`, `REDEEMED` là kết quả nên không làm đặc trưng.

**D7. Chia fold theo hộ** (`StratifiedGroupKFold`, nhóm = household_key, phân tầng theo T và Y > 0) thay cho
`StratifiedKFold` theo dòng: mỗi hộ có 30 dòng, chia theo dòng thì cùng hộ nằm ở cả train và test. Thuật toán học giữ nguyên.

**D8. PROMETHEE chạy trên toàn bộ hộ có RFM** (không chỉ hộ uplift > 0); c_i của mọi hộ tính với gói "nếu được gửi"
(hạng Ngủ đông = P10), giống `expected_cost` trong bản tham khảo. LP mới loại hộ uplift ≤ 0.

**D9. Ngân sách mặc định B** = 50% tổng chi phí kỳ vọng nếu gửi mọi hộ có uplift > 0 (gợi ý của task), tính lúc chạy;
`B_TY_LE = 0.5` trong config, có thể ghi đè bằng `--B`.

**D10. Trọng số PROMETHEE mặc định** uplift 0,5 – S 0,25 – c_i 0,25 (tiêu chí nhân quả là chính, giống 0,4/0,2/0,2/0,2 tuần 2
nhưng còn 3 tiêu chí). Hàm ưu tiên: uplift Linear (q = 0,1·σ, p = σ); S Linear (q = 1 điểm, p = 5 điểm = một hạng);
c_i V-shape (p = σ). Đều là đề xuất, chưa có trong tài liệu.

**D11. Vector hóa ma trận quan hệ PROMETHEE I/III** trong `promethee.py` (cùng kết quả, 20 test cũ vẫn pass) vì vòng lặp
Python n² với n ≈ 2.500 quá chậm. Công thức flow, profile, khoảng III giữ nguyên.

**D12. Code X5 tuần 2** chuyển sang `archive/x5_tuan2/` (code + CSV kết quả đã commit). Dữ liệu X5 trong `data/raw/` giữ nguyên trên ổ đĩa.

**D13. Kết quả từng hộ** (có household_key) ghi vào `data/processed/ho/` (gitignore). Chỉ commit CSV tổng hợp theo hạng / kịch bản.

**D14. Loader:** giảm giá đổi sang dương bằng **đổi dấu** (−x), không dùng `abs()` như bản tham khảo: bản gốc có 36 dòng
`RETAIL_DISC > 0`; đổi dấu giữ chúng là số âm, khớp công thức `PRE_DISCOUNT_SHARE` của Thịnh. Với `COUPON_DISC` (luôn ≤ 0) hai cách như nhau.

**D15. Hộ chưa có giao dịch trước START_DAY** (khi tính RFM làm đặc trưng): F = M = 0, recency = số ngày từ đầu dữ liệu,
điểm R = F = M = 1 (S = 5, hạng 1). Ngũ phân vị tính trên các hộ đã có giao dịch tại mốc đó.

**D16. `docs/rfm_ket_qua.md` sinh bằng code** (`src/model_driven/bao_cao_rfm.py`) từ CSV tổng hợp để luôn khớp lần chạy mới nhất.

**D17. Độ nhạy:** B = 10/25/50/75/100% tổng c_i; 6 bộ trọng số (`SENS_WEIGHTS`); mô hình DR. Bỏ α và kiểu σ khỏi độ nhạy
vì chúng chỉ đổi PROMETHEE III, không đổi φ của PROMETHEE II nên không đổi nghiệm LP.

**D18. Dữ liệu X5 trung gian trên máy** (`data/processed/features.parquet`, `predictions.csv`, `client_segments.csv`, đã
gitignore) để nguyên, không xóa, không dùng.

**D19. Kiểm tra cờ ở mục 4 của task:** 1:1:3 đứng **1/25** (đạt); P10/P50/P95 = 0,5 / 1 / 2 USD là **3 mệnh giá phổ biến
nhất** (56%, 16%, 6%; đạt); **k = 5 có 1 lần đảo thứ tự** → ghi vào "Cần quyết định", giữ 5 hạng theo quy tắc 0.1.

## Câu hỏi mở (cần Thịnh hoặc cô)

1. **[Cô/nhóm] k = 5 có 1 lần đảo thứ tự phản hồi**: ở mốc DAY 178, hạng 3 (theo rank S) phản hồi 17,1% < hạng 2 17,7%
   (chênh 0,6 điểm %); hai mốc sau không đảo. k = 3, 4 không đảo. Có chấp nhận 5 hạng không?
2. **[Thịnh] Qini âm** cho X và DR trên dữ liệu quan sát; cần cách đánh giá có hiệu chỉnh (IPW / DR). Có giữ X-learner?
3. **[Thịnh] Y = SPEND_PER_WEEK**, chia fold theo hộ, đặc trưng chiến dịch giả định TypeA 48 ngày, xác nhận công thức PRE_*
   (chi tiết `notes/thay-doi-phan-A-tuan-3.md`).
4. **[Cô/nhóm] Đơn vị mục tiêu:** uplift là doanh thu tăng (USD/tuần), chi phí là mệnh giá coupon kỳ vọng (USD). Cần biên
   lợi nhuận nếu muốn tính ROI hay ràng buộc "uplift > chi phí".
5. **[Nhóm] Ngân sách B** thật là bao nhiêu? Mặc định 50% tổng c_i = 114,77 USD chỉ là đề xuất.
6. **[Nhóm] Trọng số và hàm ưu tiên PROMETHEE** (0,5/0,25/0,25; Linear/Linear/V-shape) là đề xuất của Claude, chưa có nguồn.
7. **[Nhóm] Hộ có φ ≤ 0 không bao giờ được chọn** (Q4 cũ trong `notes/cau-hoi-mo.md`): ở B = 100% chỉ dùng 86% ngân sách.
8. **[Nhóm] Lựa chọn hộ nhạy với mô hình uplift** (Jaccard X vs DR = 0,41) — cần chốt mô hình trước khi báo cáo.
