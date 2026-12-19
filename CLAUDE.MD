# Khóa luận: DSS phân bổ ưu đãi khách hàng

## Đề tài
"Xây dựng hệ thống hỗ trợ ra quyết định phân bổ ưu đãi khách hàng dựa trên học máy nhân quả và phương pháp vượt trội đa tiêu chí"

- Nhóm 2 người: **Sinh** và **Thịnh**. Khi chia việc, ghi rõ tên người làm.
- Thời hạn: khoảng 5 tháng, tính từ cuối 11/2026.
- Giai đoạn hiện tại (18/12/2026, nhánh `tuan-3-dunnhumby`, chưa merge vào `main`): đã chuyển toàn luồng A → B → C sang
  **Dunnhumby "The Complete Journey"** với phân khúc và mức ưu đãi theo **RFM**. Luồng X5 tuần 2 nằm ở `archive/x5_tuan2/`.
  Còn mở: xem `notes/tuan-3/bao-cao-chay-tu-dong.md` (mục "Cần quyết định"); chưa làm GAIA, PROMETHEE V.
  Giao diện bản cơ bản (Streamlit + Plotly, localhost) đã có trong `app/`: xem `notes/tuan-3/bao-cao-giao-dien.md`.

## Các quyết định đã chốt
- Hybrid DSS: **data-driven** (causal ML / uplift modeling) chạy trước, sau đó đến **model-driven** (PROMETHEE),
  cuối cùng **quy hoạch tuyến tính** (bắt buộc).
- Hệ thống làm dưới dạng **web app**.
- Tuần 3 (yêu cầu của cô): dữ liệu **Dunnhumby**; phân khúc = **5 hạng RFM** (Miglautsch 2000), $S = R + F + 3M$,
  hạng = ⌊S/5 + 0,5⌋; mức ưu đãi = **P10 / P50 / P95 mệnh giá coupon thật đã đổi** (0,5 / 1 / 2 USD); gói theo hạng
  2 / 2 / 1 / 0,5 / 0 USD. Đã bỏ KMeans 10 nhóm và gói 5k/10k/20k. Phương pháp cố định theo `notes/tuan-3/task-tuan-3.md` mục 3.
- Mô hình uplift cho phần B, C: **DR-learner** (`MODEL = "dr"` trong `src/config.py`), đổi 19/12/2026 (X5 tuần 2 chốt X).
  Phần A phương án chính: chỉ học trên chiến dịch TypeA, bỏ cặp propensity ngoài [0,05; 0,95], bootstrap theo hộ,
  đánh giá bằng Qini hiệu chỉnh AIPW (`notes/thay-doi-phan-A-tuan-3.md` mục 4-5). X-learner chạy trong phân tích độ nhạy.
- PROMETHEE: phương án = **từng hộ**, tiêu chí uplift (max), S (max), chi phí kỳ vọng c_i (min); trọng số, hàm ưu tiên
  trong `src/config.py` (đề xuất, chưa có trong tài liệu).
- PROMETHEE III mặc định: tâm khoảng = φ, σ tính trên n−1 phương án kia (`kieu_sigma="n-1"`);
  có tùy chọn `kieu_sigma="n"` theo `notes/promethee.md`. Chưa đối chiếu bài gốc (xem `notes/cau-hoi-mo.md` Q10).

## Yêu cầu của giảng viên hướng dẫn (cô)
- Phần model-driven phải dùng **PROMETHEE I / II / III**.
- Cần trình bày cụ thể:
  1. Cách áp dụng PROMETHEE trên giao diện (người dùng nhập gì, xem gì).
  2. Các kiểu dữ liệu cần dùng (đầu vào, đầu ra, trọng số, hàm ưu tiên).
  3. Kiến trúc phần mềm và nền tảng đã chọn (web), kèm lý do chọn.
- Tuần 3: dùng Dunnhumby thay X5; phân khúc và phân bổ ưu đãi phải có căn cứ (RFM, coupon thật).

## Cấu trúc thư mục
```
references/pdf/        PDF gốc (sách, bài báo cô gửi). KHÔNG commit.
references/md/         Bản markdown chuyển từ PDF. Ưu tiên đọc ở đây. Toàn văn *.md KHÔNG commit
                       (bản quyền), chỉ commit mục lục *.toc.md. Tạo lại: python references/pdf_to_md.py
                       Có "Thoughts on RFM scoring" (Miglautsch 2000): tr. 68 customer quintiles, tr. 71 weighting.
references/INDEX.md    Mục lục tài liệu: tài liệu nào, chương/trang nào liên quan.
notes/                 Kiến thức nhóm, mỗi chủ đề một file; câu hỏi mở ở notes/cau-hoi-mo.md.
notes/tuan-3/          Task, kế hoạch, giả định / câu hỏi, báo cáo chạy tự động tuần 3.
notes/thay-doi-phan-A-tuan-3.md  Thay đổi trong src/data_driven/ ở tuần 3 (chờ Thịnh review).
docs/                  Bản thảo báo cáo: luong_he_thong.md (luồng tuần 3), rfm_ket_qua.md (sinh tự động).
archive/x5_tuan2/      Code, kết quả và tài liệu luồng X5 tuần 2 (không còn trong luồng chính).
src/paths.py           Đường dẫn dùng chung: ROOT, DATA_RAW, DATA_DUNNHUMBY, DATA_THINH, DATA_PROCESSED, DATA_HO, FIGURES.
src/config.py          [Sinh] MỌI tham số: SEED, WEIGHTS RFM, mức ưu đãi, kiểm chứng, uplift, PROMETHEE, LP, độ nhạy.
src/dunnhumby.py       Loader Dunnhumby: dtypes gọn, chỉ đọc cột cần, đổi dấu giảm giá (âm -> dương).
src/run_all.py         Một lệnh chạy cả luồng.
src/data_driven/       [Thịnh] Causal ML / uplift (EconML, LightGBM). Tuần 3 Sinh chỉ đổi đầu vào/ra sang Dunnhumby.
  features.py            Bước 2: hh_campaign.csv (Thịnh) + RFM tại START_DAY -> ho/features_train.parquet;
                         bảng chấm điểm mỗi hộ tại ngày 712 -> ho/features_score.parquet
  run.py                 Bước 3-4: X-learner, DR-learner, response, ngẫu nhiên; 5 fold theo hộ; Qini, bootstrap;
                         fit toàn bộ -> ho/hh_uplift.csv (uplift mỗi hộ); results.csv, promethee_matrix.csv, qini.png
src/model_driven/      [Sinh] Phần B (PROMETHEE) và C (phân bổ).
  rfm.py                 Bước 5: RFM, hạng, mức ưu đãi từ coupon thật, gói theo hạng, c_i, kiểm chứng (--validate)
  promethee.py           Thư viện PROMETHEE I/II/III thuần (numpy); web gọi chay_promethee(X, huong, w, ham, alpha, kieu_sigma).
  alternatives.py        Bước 6: phương án = từng hộ (uplift, S, chi_phi)
  rank_households.py     Bước 7: PROMETHEE trên từng hộ -> ho/ranking.csv, promethee_*.csv tổng hợp
  allocate.py            Bước 8: LP (scipy linprog) max Σφx, Σcx <= B -> ho/allocation.csv, allocation_summary.csv
  sensitivity.py         Bước 9: độ nhạy theo B, trọng số, mô hình DR -> sensitivity*.csv
  bao_cao_rfm.py         Sinh docs/rfm_ket_qua.md từ các CSV tổng hợp
  app_data.py            Xuất dữ liệu cho giao diện -> data/processed/app/ (households.parquet... KHÔNG commit)
app/                   [Sinh] Giao diện Streamlit: streamlit_app.py (thanh bên + st.navigation), common.py (đọc dữ liệu,
                       tham số, gọi hàm src/ có cache), trang/1..7 (KHÔNG đặt tên thư mục "pages": Streamlit sẽ
                       bật chế độ đa trang cũ và bỏ qua file chính khi chạy lại). App không viết lại thuật toán.
tests/                 [Sinh] test_promethee.py (20 test ví dụ tay), test_rfm.py, test_phan_bo.py,
                       test_app.py (AppTest, 200 hộ giả; đổi thư mục dữ liệu bằng biến môi trường DSS_APP_DATA).
data/raw/dunnhumby/    8 CSV gốc Dunnhumby. KHÔNG commit. (data/raw/ còn dữ liệu X5 cũ, không dùng.)
data/interim/dunnhumby_thinh/  10 file trung gian của Thịnh (hh_campaign.csv...). KHÔNG commit.
data/processed/        CSV TỔNG HỢP (theo hạng / kịch bản / mô hình) - có commit.
data/processed/ho/     Kết quả TỪNG HỘ (có household_key). KHÔNG commit (repo public).
outputs/figures/       Hình do code sinh ra (qini.png).
```
- Code phải dùng đường dẫn từ `src/paths.py` và tham số từ `src/config.py`.
- Repo public: không commit dữ liệu gốc, file của Thịnh, hay file có `household_key` của từng hộ. Không `git add -A`.
- Chỗ nối A → B: `data/processed/ho/hh_uplift.csv` (household_key, uplift_x, uplift_dr).
  `promethee_matrix.csv` / `promethee_criteria.csv` của Thịnh là PROMETHEE để **chọn mô hình**, không phải đầu vào Bước 6–8.
- Không sửa thuật toán trong `src/data_driven/` khi làm phần B, C; thay đổi đầu vào/ra ghi vào notes cho Thịnh review.

## Phân công
- **Thịnh:** phần data-driven: `src/data_driven/`, `data/interim/dunnhumby_thinh/`, kết quả của `run.py`.
- **Sinh:** RFM, phần model-driven và phân bổ: `src/model_driven/`, `src/config.py`, `src/dunnhumby.py`, `tests/`;
  thiết kế giao diện PROMETHEE.
- **Cả hai:** kiến trúc web, `notes/`, `docs/`.

## Cài đặt và chạy (từ gốc repo)
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

.venv\Scripts\python -m src.run_all                    # cả luồng, ~80 giây (cần data/raw/dunnhumby, data/interim)

# hoặc từng bước:
.venv\Scripts\python -m src.model_driven.rfm --validate
.venv\Scripts\python -m src.data_driven.features
.venv\Scripts\python -m src.data_driven.run             # ~45 giây
.venv\Scripts\python -m src.model_driven.alternatives   # [--model x|dr]
.venv\Scripts\python -m src.model_driven.rank_households # [--w 0.5 0.25 0.25] [--alpha 0.15] [--kieu-sigma n-1|n]
.venv\Scripts\python -m src.model_driven.allocate       # [--B 114.77]  (USD; mặc định 50% tổng c_i của hộ uplift > 0)
.venv\Scripts\python -m src.model_driven.sensitivity
.venv\Scripts\python -m src.model_driven.bao_cao_rfm
.venv\Scripts\python -m src.model_driven.app_data       # dữ liệu cho giao diện

# Giao diện (http://localhost:8501), hoặc bấm đúp run_app.bat
.venv\Scripts\streamlit run app/streamlit_app.py

# Kiểm tra
.venv\Scripts\python -m pytest tests -v                 # 93 test (57 + 36 test giao diện)
.venv\Scripts\python -m src.model_driven.promethee      # in ví dụ tính tay
```
- Đã chạy trên Python 3.13.2 (Windows). Mọi bước dùng seed cố định (42): chạy lại cho kết quả giống hệt,
  trừ cột thời gian `fit_seconds_per_fold`.

## Kết quả hiện tại (19/12/2026) và vấn đề còn mở
- RFM: 1:1:3 đứng đầu 25 bộ trọng số (3:2:1 xếp 24); hạng 5→1: 384 / 601 / 587 / 535 / 393 hộ; p_redeem 17,6% → 0%.
- Mệnh giá thật P10/P50/P95 = 0,5 / 1 / 2 USD; gói 2 / 2 / 1 / 0,5 / 0; chi phí kỳ vọng 0,352 → 0,019 USD/hộ.
- Phần A (19/12/2026, 8.254 cặp TypeA trong vùng overlap): Qini hiệu chỉnh DR +1,08 [+0,05; +2,15], X +0,49, ngẫu nhiên +0,25.
- Phương án PROMETHEE/LP = 1.371 hộ trong vùng overlap (`CHI_HO_OVERLAP = True`); 786 hộ uplift > 0. Hạng 5→1 còn
  68 / 416 / 575 / 306 / 6 hộ (RFM vẫn tính trên 2.500 hộ). LP (DR) ở B = 43,18 USD: gửi 378 hộ, dùng 100% ngân sách.
  Chi tiết: `docs/rfm_ket_qua.md`, `notes/thay-doi-phan-A-tuan-3.md` mục 6.
- Vấn đề còn mở: hạng Kim cương (82%) và Ngủ đông (98%) phần lớn nằm ngoài vùng overlap nên gần như không được xét;
  uplift kỳ vọng 4.301 USD/tuần so với 43,18 USD chi phí là quá lớn (CATE từng hộ nhiễu, ATE AIPW ≈ −0,6, chọn hộ uplift
  cao nên lạc quan); k = 5 có 1 lần đảo thứ tự phản hồi; uplift (doanh thu) và chi phí khác đơn vị, chưa có biên lợi
  nhuận; LP bỏ qua hộ φ ≤ 0 (Q4); lựa chọn hộ nhạy với mô hình uplift (xem `sensitivity_summary.csv`).

## Quy tắc làm việc
- Trả lời bằng tiếng Việt. Giữ thuật ngữ chuyên môn bằng tiếng Anh khi cần, ví dụ: preference function, net flow, uplift, CATE.
- Trước khi trả lời về lý thuyết, xem `notes/` và `references/INDEX.md` trước.
- Khi nêu kiến thức từ tài liệu, ghi nguồn theo dạng `(tên file, tr. X)`. Không bịa nguồn hay số trang.
- Tách rõ nội dung **lấy từ tài liệu** và nội dung **đề xuất hoặc suy luận** của Claude.
- Công thức viết bằng LaTeX (`$...$`). Ví dụ số dùng dữ liệu nhỏ, tính tay được, để kiểm tra lại.
- Phép tính PROMETHEE (flow, ranking) phải chạy bằng code để kiểm tra. Không tính nhẩm.
- Kết quả đã chốt thì lưu vào `notes/` hoặc `docs/` để buổi sau dùng tiếp.
