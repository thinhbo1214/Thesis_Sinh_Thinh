# Báo cáo chạy tự động tuần 3 (18/12/2026)

Nhánh `tuan-3-dunnhumby` (từ `main` 8aa9d31). **Chưa push, chưa merge.** Đủ 7 giai đoạn, không giai đoạn nào bị kẹt.

## 1. Trạng thái các giai đoạn

| GĐ | Nội dung | Trạng thái | Commit |
| --- | --- | --- | --- |
| 0 | `.gitignore` + khảo sát + kế hoạch (`ke-hoach.md`) | Xong | `99925a0`, `0a4185f` |
| 1 | Loader `src/dunnhumby.py`, `paths.py`, `config.py`; X5 chuyển vào `archive/x5_tuan2/` | Xong | `0b16cce` |
| 2 | `src/model_driven/rfm.py` + `tests/test_rfm.py` | Xong | `d109743` |
| 3 | Phần A sang Dunnhumby + `notes/thay-doi-phan-A-tuan-3.md` | Xong (code của Thịnh chạy được, **không** cần T-learner tạm) | `a2df877` |
| 4 | PROMETHEE trên từng hộ, LP, độ nhạy | Xong | `927fe7c` |
| 5 | Kiểm chứng + `docs/rfm_ket_qua.md` | Xong | `d830a8e` |
| 6 | `src/run_all.py`, chạy lại từ đầu, cập nhật docs/CLAUDE.md/requirements | Xong | `d344056`, `616ab7b` + commit báo cáo này |

## 2. Kiểm tra

- `pytest`: **57 passed, 0 failed** (20 test PROMETHEE cũ + 25 `test_rfm.py` + 12 `test_phan_bo.py`).
- Chạy lại cả luồng từ dữ liệu gốc (đã dời `data/processed/ho/` đi trước khi chạy): `.venv\Scripts\python -m src.run_all`
  → xong sau **80 giây**; kết quả **giống hệt** lần chạy trước (trừ cột thời gian `fit_seconds_per_fold`).
- `git status` sạch; không file nào trong `data/raw/dunnhumby/`, `data/interim/`, `data/processed/ho/` bị theo dõi; mọi
  CSV đã commit là số tổng hợp (theo hạng / kịch bản / mô hình).
- Grep `src/`: không còn `client_id`, KMeans, 10 nhóm, 5k/10k/20k (chỉ còn chú thích nhắc lịch sử "X5").

## 3. Kết quả chính (chi tiết: `docs/rfm_ket_qua.md`)

- 2.500 hộ, 276.484 giỏ, DAY 1–711. Hạng 5→1: 384 / 601 / 587 / 535 / 393 hộ; p_redeem 17,6% / 10,4% / 7,0% / 3,9% / 0%.
- Mệnh giá thật: khớp 1.277/2.318 lượt (55%, phần không khớp trùng đúng 1.041 của `unmatched_diagnosis.csv`);
  P10/P50/P95 = **0,5 / 1 / 2 USD**; gói hạng 5→1 = **2 / 2 / 1 / 0,5 / 0** (trùng bản 84.51°).
- Kiểm chứng: **1:1:3 đứng 1/25**, 3:2:1 xếp 24/25. Đảo thứ tự k = 3..10: 0, 0, **1**, 2, 4, 5, 6, 6.
- Phần A: X-learner, 51% hộ có uplift > 0; **Qini âm** (−1,39 USD/tuần) cho cả X và DR.
- LP ở B = 114,77 USD: **gửi 723 hộ** (hạng 5→1: 111 / 261 / 294 / 56 / 1), uplift kỳ vọng 2.295 USD/tuần.

## 4. Quyết định đã tự chọn (đầy đủ: `gia-dinh-va-cau-hoi.md`, D1–D19)

- Dùng `hh_campaign.csv` (không phải `pre112`): cả hai đều không rò rỉ (đã tái tạo công thức từ dữ liệu gốc, khớp 100%
  trên 75.000 dòng), chỉ khác cửa sổ 56 / 112 ngày → theo quy tắc chọn bản không hậu tố. Chi phí đối chiếu dùng bản `_v2`.
- Y của phần A = `SPEND_PER_WEEK` (`REDEEMED` của nhóm chứng luôn 0 nên không đo được tác động).
- Uplift mỗi hộ = dự đoán cho một chiến dịch TypeA giả định (48 ngày) bắt đầu ngày 712, đặc trưng tính tại ngày đó.
- Phần A: chia fold theo hộ (mỗi hộ 30 dòng); bỏ `PRE_COUPON_PRODUCT_SPEND`; thuật toán giữ nguyên.
- PROMETHEE trên cả 2.500 hộ; trọng số 0,5/0,25/0,25; uplift Linear (q = 0,1σ, p = σ), S Linear (q = 1, p = 5), c_i V-shape (p = σ).
- `promethee.py`: chỉ vector hóa ma trận quan hệ I/III (kết quả như cũ, có test so với bản vòng lặp).
- B mặc định = 50% tổng c_i của hộ uplift > 0; LP liên tục (scipy `linprog`).
- Loader đổi dấu giảm giá bằng −x (không `abs`) vì có 36 dòng `RETAIL_DISC > 0`.
- X5: code, CSV, tài liệu tuần 2 chuyển vào `archive/x5_tuan2/`; dữ liệu X5 trên ổ đĩa giữ nguyên.

## 5. Cần quyết định

**Hỏi cô / cả nhóm**
1. **k = 5 có 1 lần đảo thứ tự phản hồi** (cờ ở mục 4 của task): mốc DAY 178, hạng 3 phản hồi 17,1% < hạng 2 17,7%
   (chênh 0,6 điểm %); hai mốc sau không đảo; k = 3, 4 không đảo. Đã giữ 5 hạng theo phương pháp cố định.
2. Uplift là doanh thu tăng, chi phí là mệnh giá coupon kỳ vọng → khác bản chất; có cần biên lợi nhuận để tính ROI không?
3. Ngân sách B thật; trọng số và hàm ưu tiên PROMETHEE (đang là đề xuất, chưa có nguồn).
4. LP không bao giờ chọn hộ có φ ≤ 0 (Q4 cũ): ở B = 100% chỉ dùng 86% ngân sách. Chấp nhận hay đổi mục tiêu?

**Hỏi Thịnh** (chi tiết `notes/thay-doi-phan-A-tuan-3.md` mục 3)
5. Qini âm trên dữ liệu quan sát: đổi sang đánh giá có hiệu chỉnh (IPW/DR)? Giữ X-learner? (Jaccard tập hộ được gửi
   X vs DR chỉ 0,41 — kết quả phân bổ nhạy với mô hình.)
6. Xác nhận công thức PRE_* đã tái tạo, Y = `SPEND_PER_WEEK`, chia fold theo hộ, chiến dịch giả định TypeA 48 ngày,
   cách xử lý nhóm chứng đang nhận chiến dịch khác.

## 6. Việc còn lại (theo thứ tự ưu tiên)

1. Đọc `docs/rfm_ket_qua.md` và trả lời mục 5 ở trên (đặc biệt câu 1, 2, 5).
2. Thịnh review `git diff 8aa9d31 -- src/data_driven/` và `notes/thay-doi-phan-A-tuan-3.md`.
3. Nếu đổi đánh giá / mô hình uplift: sửa `run.py`, chạy lại `python -m src.run_all`.
4. Xem lại `docs/luong_he_thong.md` trước khi đưa vào báo cáo gửi cô; khi ổn thì merge nhánh vào `main` (chưa làm).
5. Thiết kế giao diện web cho PROMETHEE trên 2.500 hộ (lọc theo hạng, xem φ, chỉnh trọng số, chỉnh B).
