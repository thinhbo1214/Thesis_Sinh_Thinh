# Báo cáo chạy tự động: giao diện bản cơ bản (18/12/2026)

Task: `notes/tuan-3/task-giao-dien.md`. Làm trên nhánh `tuan-3-dunnhumby`, **chưa push, chưa merge**.
Commit: `eeeec35` (hàm src nhận tham số từ ngoài, xuất dữ liệu cho app) và `85848d6` (app 7 trang, test, run_app.bat,
README), kèm commit cuối gồm báo cáo này.

**Tóm tắt:** app Streamlit + Plotly chạy localhost, có 7 trang và thanh bên tham số dùng chung. App gọi lại đúng các
hàm của bước 5–9 trong `src/`, không viết lại thuật toán. `pytest`: **93 passed** (57 test cũ và 36 test giao diện mới).
Chạy thật ở chế độ headless thì `/_stcore/health` trả `ok`. **Chưa có ai mở app bằng trình duyệt để xem giao diện**
(mình không có công cụ chụp màn hình), nên bạn cần mở một lần để kiểm tra bố cục.

---

## 1. Cách mở app

```
.venv\Scripts\python -m pip install -r requirements.txt     # lần đầu: thêm streamlit 1.68.0, plotly 7.2.0
.venv\Scripts\python -m src.run_all                         # nếu chưa có data/processed/app/ (bước cuối của run_all)
run_app.bat                                                 # hoặc: .venv\Scripts\streamlit run app/streamlit_app.py
```

Trình duyệt mở `http://localhost:8501`. Đã có dữ liệu ở các bước trước thì chỉ cần
`.venv\Scripts\python -m src.model_driven.app_data` (khoảng 10 giây).

Dữ liệu app đọc nằm trong `data/processed/app/`. Thư mục này nằm trong `.gitignore` vì có `household_key`:
- `households.parquet`: 2.500 hộ; R/F/M thô, số cặp hộ–chiến dịch được gửi / có phản hồi, uplift X và DR;
- `coupon_face_values.parquet`: 1.277 mệnh giá, không có `household_key`;
- 3 file `rfm_validation_*.csv` và `meta.json`.

Thiếu file nào thì trang tương ứng báo **"Chưa có dữ liệu"** kèm lệnh cần chạy. App không tự sinh số liệu thay thế.

## 2. Các trang

| Trang | Người dùng xem gì |
|---|---|
| 1. Tổng quan | Sơ đồ luồng RFM → uplift → PROMETHEE → LP có số liệu theo tham số hiện tại; 5 chỉ số (số hộ, hộ đủ điều kiện, hộ được chọn, chi phí / B, uplift kỳ vọng); cột số hộ theo hạng; bảng theo hạng. |
| 2. Phân khúc RFM | Bảng 5 hạng (số hộ, % hộ, % doanh thu, trung vị M, p_redeem); biểu đồ % hộ so với % doanh thu; p_redeem theo hạng; ngưỡng ngũ phân vị của R/F/M; tra cứu một hộ theo `household_key` (giá trị thô → điểm → S → hạng → gói → c_i). |
| 3. Mức ưu đãi | Histogram mệnh giá coupon thật đã đổi, có vạch P10 / P50 / P95; số lượt đổi khớp được (1.277 / 2.318); bảng hạng → giá trị mục tiêu → gói → p_redeem → chi phí kỳ vọng. |
| 4. PROMETHEE | Cấu hình đang dùng (trọng số sau chuẩn hóa, loại hàm, q/p/s đã quy ra số); bảng xếp hạng PROMETHEE II, lọc được theo hạng, Top N và "chỉ hộ đủ điều kiện"; scatter φ+ / φ− (PROMETHEE I); hộp φ theo hạng; khoảng PROMETHEE III cho N hộ đứng đầu. |
| 5. Phân bổ | 4 chỉ số (số hộ được chọn, chi phí, uplift, Σφx); cột chồng theo hạng; **so sánh LP với (a) chọn theo hạng RFM và (b) chọn theo uplift**, cùng ngân sách B; danh sách hộ được chọn, có nút **tải CSV**. |
| 6. Độ nhạy | Uplift kỳ vọng và số hộ được chọn theo 10–20 mức B (từ 0 đến tổng chi phí của các hộ đủ điều kiện), có vạch đánh dấu B hiện tại; với mỗi trọng số ±0,1: số hộ trong top N thay đổi, Jaccard tập hộ LP chọn, uplift. |
| 7. Kiểm chứng RFM | Điểm của 25 bộ trọng số (tô màu 1:1:3, 1:1:1, 3:2:1); bảng AUC / Spearman, gồm cả "chỉ R / F / M"; số lần đảo thứ tự theo k = 3..10. Đọc từ file kiểm chứng, không tính lại vì cần cả bảng giao dịch, mất vài phút. |

Số liệu thật ở tham số mặc định, lấy từ bảng trên trang 5 (B = 114,77 USD):

| Cách chọn | Số hộ gửi (Σx) | Chi phí (USD) | Uplift kỳ vọng (USD/tuần) | Σφx | Hộ gửi có uplift ≤ 0 |
|---|---:|---:|---:|---:|---:|
| Quy hoạch tuyến tính (max Σφx) | 722,03 | 114,77 | 2.294,9 | 187,82 | 0 |
| (a) Theo hạng RFM từ cao xuống | 328 | 114,76 | 10,8 | 15,51 | 103 |
| (b) Theo uplift từ cao xuống | 538 | 114,77 | 2.154,2 | 169,76 | 0 |

Cách (a) gần như không tạo uplift vì hạng cao có nhiều hộ uplift âm. Đây là lập luận cho phần data-driven, nhưng
phụ thuộc vào chất lượng uplift (Qini đang âm).

## 3. Tham số chỉnh được (thanh bên, dùng chung cho mọi trang)

| Tham số | Mặc định (từ `src/config.py`) | Ghi chú |
|---|---|---|
| Trọng số PROMETHEE: uplift, S, chi phí | 0,5 / 0,25 / 0,25 | 3 slider 0–1, bước 0,05; hiện trọng số đã chuẩn hóa (tổng = 1); tổng = 0 thì báo lỗi |
| Ngân sách B (USD) | 114,77 = 50% tổng c_i của hộ uplift > 0 | Bên dưới ghi B bằng bao nhiêu % chi phí gửi mọi hộ có uplift > ngưỡng |
| Ngưỡng uplift tối thiểu (USD/tuần) | 0 | Hộ chỉ được xét khi uplift > ngưỡng |
| Trọng số RFM R : F : M | 1 : 1 : 3 | Mỗi ô chọn 1..3; có ghi chú "phương pháp đã chốt là 1:1:3; đổi để xem độ nhạy" |
| Mô hình uplift | X-learner | Đổi sang DR-learner |
| Hàm ưu tiên (mục "Nâng cao") | uplift Linear (q = 0,1σ, p = 1σ); S Linear (q = 1, p = 5); chi phí V-shape (p = 1σ) | Chọn 1 trong 6 loại; chỉ hiện các tham số mà loại đó cần |
| Nút "Khôi phục mặc định" | | Đưa mọi tham số về mặc định |

Thời gian tính lại, đo bằng AppTest trên 2.500 hộ thật:
- đổi trọng số PROMETHEE, trọng số RFM, ngưỡng hoặc mô hình: khoảng **1,1 giây** (PROMETHEE trên 2.500 hộ là phần lâu nhất);
- đổi B: khoảng 0,1 giây (chỉ giải lại LP);
- mở app lần đầu: khoảng 3,4 giây;
- trang Độ nhạy lần đầu với mỗi bộ tham số: khoảng **8 giây** (15 lần LP và 6 lần PROMETHEE), có spinner; các lần sau lấy từ cache.

## 4. Kết quả kiểm tra

- `.venv\Scripts\python -m pytest tests -q` → **93 passed** (16,8 giây).
- `tests/test_app.py` có 36 test, chạy trên 200 hộ giả tạo trong fixture. Biến môi trường `DSS_APP_DATA` trỏ app sang
  `tmp_path`, nên test không đọc dữ liệu thật:
  - cả 7 trang chạy không có exception, không có lỗi, có tiêu đề và có thanh bên;
  - thiếu dữ liệu thì cả 7 trang báo "Chưa có dữ liệu" kèm lệnh; có dữ liệu hộ nhưng chưa có uplift thì trang 4–6 báo thiếu uplift;
  - đổi trọng số PROMETHEE thì bảng xếp hạng đổi; tổng trọng số = 0 thì báo lỗi, không văng;
  - trọng số sau chuẩn hóa có tổng bằng 1, kiểm tra trên chú thích ở thanh bên và trên hàm `trong_so_chuan_hoa`;
  - B = 0 thì không chọn hộ nào;
  - B rất lớn (10⁶ USD) thì LP chọn **đúng** tập hộ có uplift > ngưỡng và φ > 0, mỗi hộ x = 1 (thử với ngưỡng 0 và 0,5). Xem quyết định Q2;
  - tổng chi phí không vượt B ở 4 mức B, kể cả 2 cách chọn đơn giản;
  - nút khôi phục mặc định hoạt động; B mặc định bằng 50%;
  - hàm src mới: `rfm.tinh_tu_bang_ho`, ngưỡng trong `alternatives.build`, `allocate.chon_tham_lam`.
- Chạy thật: `streamlit run app/streamlit_app.py --server.headless true` → `http://localhost:8501/_stcore/health` trả
  `ok`, trang chính trả HTTP 200. Sau đó chỉ tắt tiến trình streamlit đó (PID tìm theo cổng 8501); cổng đã được giải phóng.
- Kết quả của luồng không đổi: `tier_summary.csv` giống từng byte. Từ `households.parquet`, `tinh_tu_bang_ho` cho
  đúng bảng theo hạng như `rfm.py`. Ở tham số mặc định, app cho 723 hộ, chi phí 114,77 USD, uplift 2.294,9 USD/tuần,
  khớp `allocation_summary.csv`.

## 5. Quyết định tự đưa ra (cần hai bạn xem lại)

| # | Quyết định | Lý do |
|---|---|---|
| Q1 | Nền tảng: **Streamlit 1.68 + Plotly 7.2**, chạy localhost, coi là **bản mẫu**. Kiến trúc web cuối cùng vẫn để cả hai quyết định. | Task yêu cầu Streamlit; viết hoàn toàn bằng Python nên gọi thẳng `src/`. |
| Q2 | Test "B rất lớn thì mọi hộ uplift > ngưỡng được chọn" được hiểu là: chọn mọi hộ uplift > ngưỡng **và φ > 0**. | LP đã chốt là max Σφx, nên hộ φ ≤ 0 không bao giờ được chọn (đây là vấn đề Q4 đã ghi). Mình **không** sửa LP; test kiểm tra đúng tập hộ đó. Nếu muốn gửi cả hộ φ ≤ 0 khi dư ngân sách thì phải đổi mô hình LP, cần cả nhóm quyết định. |
| Q3 | Không có cột khoảng tin cậy (CI) của uplift. | X-learner / DR-learner trong `run.py` chỉ xuất ước lượng điểm. Muốn có CI thì Thịnh phải thêm vào phần A (ví dụ bootstrap theo hộ); app sẽ hiện khi `hh_uplift.csv` có cột này. |
| Q4 | Hai cách chọn đơn giản để so sánh viết thành `allocate.chon_tham_lam`: (a) sắp theo hạng, rồi S, rồi M giảm dần, **gồm cả hộ uplift ≤ ngưỡng**; (b) sắp theo uplift giảm dần, chỉ hộ đủ điều kiện. Hộ nào làm vượt B thì bỏ qua và xét hộ sau. | (a) mô phỏng cách làm chỉ dựa vào RFM, không có uplift; (b) mô phỏng cách chỉ dựa vào uplift, không có PROMETHEE. |
| Q5 | Ngưỡng hàm ưu tiên của uplift và chi phí nhập theo **bội số σ**; của S nhập theo **điểm**. | Giữ đúng cách viết trong `config.py` (`"0.1_std"`); S là số nguyên 5–25 nên nhập điểm dễ hiểu hơn. |
| Q6 | Đổi trọng số RFM thì tính lại hạng, gói, c_i, PROMETHEE, LP, nhưng **giữ nguyên uplift** (không huấn luyện lại). | Huấn luyện lại mất khoảng 45 giây, vượt mức 3 giây. Ghi chú trên thanh bên đã nói rõ. |
| Q7 | Đổi ngưỡng, mô hình hay trọng số RFM thì **B không tự đổi**. Chú thích cho biết B bằng bao nhiêu % chi phí mới; nút khôi phục đưa B về 50%. | Người dùng thường muốn giữ ngân sách cố định khi so sánh. |
| Q8 | PROMETHEE chạy trên **toàn bộ 2.500 hộ** mỗi lần đổi tham số (khoảng 1 giây), có cache theo bộ tham số. | Không cần lấy mẫu; kết quả giống hệt `rank_households.py`. |
| Q9 | Các trang nằm trong `app/trang/`, **không** đặt tên `app/pages/`. | Nếu có thư mục `pages/`, Streamlit tự bật chế độ đa trang cũ và lồng với `st.navigation`: khi chạy lại, nó chạy thẳng trang mà bỏ qua file chính, nên thanh bên biến mất và tham số mất. Lỗi này được phát hiện khi test bằng AppTest. |
| Q10 | Trang 7 chỉ đọc file kiểm chứng đã tính sẵn, không tính lại theo trọng số RFM ở thanh bên. | Kiểm chứng cần toàn bộ bảng giao dịch và mất vài phút. |
| Q11 | Thay đổi nhỏ trong `src/` (commit `eeeec35`): thêm tham số với mặc định vẫn lấy từ config (`nguong`, `ham_cfg`, `B`) và một số hàm mới (`diem_rfm`, `cap_theo_ho`, `tier_summary_tu_ho`, `tinh_tu_bang_ho`, `chon_tham_lam`, `duong_ngan_sach`, `do_nhay_trong_so`). Không sửa thuật toán, không đụng `src/data_driven/`. | Task yêu cầu app gọi hàm src. 57 test cũ vẫn đạt và các CSV kết quả không đổi. |

## 6. Còn thiếu

1. **Chưa kiểm tra giao diện bằng mắt** trong trình duyệt: màu, độ rộng cột, chữ tiếng Việt trong biểu đồ. Test chỉ
   chứng minh các trang chạy không lỗi và đúng số liệu.
2. Chưa có mặt phẳng GAIA và PROMETHEE V. PROMETHEE I mới thể hiện bằng scatter φ+ / φ−, chưa có đồ thị quan hệ
   (ai vượt trội ai, cặp nào không so sánh được) cho một nhóm hộ nhỏ.
3. Chưa có CI của uplift (Q3), chưa có biên lợi nhuận / ROI (uplift là doanh thu, chi phí là mệnh giá coupon).
4. Chưa có tải dữ liệu mới lên qua giao diện, đăng nhập, hay triển khai lên máy chủ. App chỉ chạy localhost.
5. Trang Độ nhạy lần đầu mất khoảng 8 giây, quá mức 3 giây. Có thể giảm số mức B mặc định hoặc chạy nền nếu cần.
6. Trang Độ nhạy chưa có phần "đổi mô hình X → DR". Có thể chuyển mô hình ở thanh bên rồi xem lại, hoặc đọc kết quả
   của kịch bản DR trong `data/processed/sensitivity_summary.csv` (cột `model` = dr).

## 7. Gợi ý 3–4 ảnh chụp màn hình cho khóa luận

1. **Trang PROMETHEE**, mở mục "Nâng cao" ở thanh bên: cho thấy người dùng nhập gì (trọng số, loại hàm, q/p/s) và
   xem gì (bảng xếp hạng φ, scatter φ+/φ−). Ảnh này trả lời trực tiếp yêu cầu 1 và 2 của cô.
2. **Trang Phân bổ**: bảng so sánh LP với (a) / (b) cùng ngân sách, và cột chồng theo hạng. Cho thấy giá trị của
   cách kết hợp data-driven + model-driven + LP.
3. **Trang Độ nhạy**: đường uplift theo B có vạch B hiện tại, và cột "số hộ top N thay đổi" khi trọng số ±0,1.
4. **Trang Tổng quan**: sơ đồ luồng có số liệu, minh họa kiến trúc hybrid DSS (yêu cầu 3 của cô).
   Nếu cần thêm thì chụp trang Kiểm chứng RFM (1:1:3 đứng đầu 25 bộ).
