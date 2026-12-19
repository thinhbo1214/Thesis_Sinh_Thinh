# Task: giao diện cơ bản cho hệ thống hỗ trợ ra quyết định

Mục tiêu: một web app chạy trên máy (localhost) để

1. xem trực quan kết quả từng bước của luồng RFM → học máy nhân quả (uplift) → PROMETHEE → quy hoạch tuyến tính;
2. chỉnh trọng số và tham số rồi thấy ngay kết quả phân bổ thay đổi.

App dùng để demo cho cô và chụp màn hình đưa vào khóa luận. Đây là bản cơ bản: chạy đúng, rõ ràng, nhanh; chưa cần đẹp cầu kỳ.

## 0. Chế độ chạy

- Áp dụng nguyên **mục 0 và 0.1 của `notes/tuan-3/task-tuan-3.md`**: chạy tự động một mạch, không hỏi mình, tự quyết theo quy tắc và ghi lại; làm trên nhánh `tuan-3-dunnhumby`, commit theo bước, không push, không commit dữ liệu hay file có `household_key`.
- Đọc `notes/tuan-3/bao-cao-chay-tu-dong.md` trước để biết luồng đã chạy tới đâu. Bước nào của luồng chưa có kết quả thì giao diện vẫn dựng, chỗ đó hiện thông báo "chưa có dữ liệu" kèm lệnh để tạo. **Không bịa số liệu**; dữ liệu giả chỉ dùng trong test.
- Cuối cùng luôn viết `notes/tuan-3/bao-cao-giao-dien.md` (mục 6).

## 1. Công nghệ và cấu trúc

- **Streamlit** (chạy trong trình duyệt, cùng venv Python, gọi thẳng code trong `src/`), biểu đồ **Plotly**. Thêm cả hai vào `requirements.txt` kèm phiên bản. Nếu `docs/luong_he_thong.md` đã chốt kiến trúc web khác cho bản cuối, vẫn làm bản Streamlit này làm bản mẫu và ghi chú trong báo cáo.
- Thư mục `app/`: một file chính và các trang trong `app/pages/` (multipage của Streamlit). Giao diện tiếng Việt; tiền tệ USD, ghi rõ đơn vị trên mọi bảng và trục.
- **App không viết lại thuật toán.** Mọi phép tính RFM, hạng, gói, chi phí, PROMETHEE, quy hoạch tuyến tính đều gọi hàm trong `src/`. Hàm nào chưa nhận trọng số hay tham số từ ngoài thì sửa nhẹ để nhận (mặc định vẫn lấy từ `config.py`); các test cũ phải vẫn pass.

## 2. Dữ liệu cho app

- Thêm một bước vào luồng: xuất `data/processed/app/households.parquet` (chỉ để local, nằm trong `.gitignore`), mỗi `household_key` một dòng:
  - `recency_days`, `frequency`, `monetary` (giá trị thô, để tính lại điểm khi đổi trọng số RFM);
  - `pairs_sent`, `pairs_responded` (số cặp hộ–chiến dịch được gửi và có đổi coupon, để tính lại tỷ lệ đổi theo hạng);
  - `uplift` (và khoảng tin cậy nếu mô hình có).
- Xuất thêm: mệnh giá các coupon đã khớp (`coupon_face_values.parquet`) và các bảng kiểm chứng RFM (trọng số, số lần đảo thứ tự) dạng CSV.
- App đọc các file này một lần (`st.cache_data`); mọi thứ còn lại tính lại trong app khi tham số đổi.

## 3. Thanh bên: tham số điều chỉnh

Mặc định lấy từ `config.py`, có nút **Khôi phục mặc định**.

- **Trọng số PROMETHEE** cho 3 tiêu chí: uplift (max), điểm RFM S (max), chi phí kỳ vọng (min). Ba slider 0–1, bước 0,05; app tự chuẩn hóa tổng bằng 1 và hiện trọng số sau chuẩn hóa.
- **Hàm ưu tiên** cho từng tiêu chí (trong mục "Nâng cao"): loại hàm và ngưỡng q, p (hoặc s), đúng theo những gì code PROMETHEE hiện có hỗ trợ.
- **Ngân sách B** (USD): hiện thêm B bằng bao nhiêu % chi phí nếu gửi cho mọi hộ có uplift > 0.
- **Ngưỡng uplift tối thiểu**: mặc định 0.
- **Trọng số RFM** (R, F, M, mỗi số từ 1 đến 3): mặc định 1:1:3, ghi chú "phương pháp đã chốt là 1:1:3; đổi để xem độ nhạy". Đổi trọng số RFM thì hạng, gói, chi phí, PROMETHEE và phân bổ tính lại; uplift giữ nguyên (không huấn luyện lại).

## 4. Các trang

1. **Tổng quan**: sơ đồ luồng 4 bước; các chỉ số theo tham số hiện tại: tổng số hộ, số hộ đủ điều kiện (uplift > ngưỡng), số hộ được chọn, tổng chi phí kỳ vọng so với B, tổng uplift kỳ vọng; bảng số hộ được chọn theo hạng.
2. **Phân khúc RFM**: bảng 5 hạng (số hộ, % hộ, % doanh thu, R/F/M trung vị, tỷ lệ đổi); biểu đồ % hộ và % doanh thu theo hạng; biểu đồ tỷ lệ đổi theo hạng; bảng ngưỡng ngũ phân vị; ô tra cứu một `household_key` để xem R, F, M, S, hạng, gói.
3. **Mức ưu đãi**: biểu đồ phân phối mệnh giá coupon đã đổi, đánh dấu P10/P50/P95; bảng hạng → giá trị mục tiêu → gói → chi phí kỳ vọng.
4. **PROMETHEE**: bảng xếp hạng (φ+, φ−, φ, thứ hạng, hạng RFM, uplift, chi phí), lọc theo hạng và chọn top N; biểu đồ φ+ theo φ− (đọc kết quả PROMETHEE I); phân phối φ theo hạng; khoảng PROMETHEE III nếu code đã có.
5. **Phân bổ**: kết quả quy hoạch tuyến tính với B hiện tại: số hộ được chọn và không được chọn theo hạng, tổng chi phí so với B, tổng uplift; bảng hộ được chọn và nút tải CSV. So sánh với hai cách đơn giản cùng ngân sách: (a) gửi theo hạng RFM từ cao xuống, (b) gửi theo uplift từ cao xuống; hiện tổng uplift của cả ba cách.
6. **Độ nhạy**: đường tổng uplift theo ngân sách (chạy lại với 10–20 mức B); mức thay đổi của top N khi mỗi trọng số PROMETHEE tăng/giảm 0,1 (dùng code độ nhạy đã có nếu có).
7. **Kiểm chứng RFM**: bảng so sánh trọng số và biểu đồ số lần đảo thứ tự theo số hạng, đọc từ file kiểm chứng.

Hiệu năng: mỗi lần đổi tham số phải ra kết quả trong khoảng 3 giây. PROMETHEE cho khoảng 2.500 hộ là ma trận 2.500 × 2.500: dùng numpy vector hóa, cache theo bộ tham số. Vẫn chậm thì chỉ chạy PROMETHEE trên các hộ đủ điều kiện và ghi lại quyết định.

## 5. Kiểm thử

- `tests/test_app.py` dùng `streamlit.testing.v1.AppTest` với dữ liệu giả nhỏ (khoảng 200 hộ, tạo trong fixture):
  - mọi trang chạy không có exception;
  - đổi trọng số PROMETHEE thì xếp hạng thay đổi; trọng số sau chuẩn hóa có tổng bằng 1;
  - B = 0 thì không hộ nào được chọn; B rất lớn thì mọi hộ có uplift > ngưỡng đều được chọn;
  - tổng chi phí phân bổ không vượt B.
- Chạy thật: `streamlit run` ở chế độ nền với `--server.headless true`, kiểm tra `http://localhost:8501/_stcore/health` trả về `ok`, rồi tắt đúng tiến trình vừa mở.
- Toàn bộ `pytest` pass.

## 6. Bàn giao

- `run_app.bat` để mình bấm đúp là mở app, và hướng dẫn ngắn trong README: cài thư viện, tạo dữ liệu app, chạy app.
- `notes/tuan-3/bao-cao-giao-dien.md`: cách mở app; mỗi trang làm gì; tham số nào chỉnh được; kết quả test; quyết định đã tự chọn; việc còn thiếu; 3–4 màn hình nên chụp đưa vào khóa luận.

## 7. Tiêu chí hoàn thành

- Bấm `run_app.bat` mở được app trên trình duyệt, 7 trang chạy với dữ liệu thật (hoặc báo rõ phần nào chưa có dữ liệu).
- Kéo slider trọng số hay ngân sách thì kết quả phân bổ cập nhật trong khoảng 3 giây.
- `pytest` pass toàn bộ; `git status` không có file dữ liệu bị theo dõi.
