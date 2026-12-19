# DSS / IDSS, Hybrid DSS và kiến trúc web: tổng hợp ghi chú nhóm

> Tổng hợp ngày 11/12/2026 từ `notes/raw/md/`, đã đối chiếu với `references/`. Cách viết tắt và ký hiệu giống [promethee.md](promethee.md):
> **[Sinh]**, **[W1]** = `bao cao week1`, **[KLC]** = kết luận chung (Sinh và Thịnh); **iDSS** = Sànchez-Marrè (2022).
> ✅ khớp · ⚠️ sai/lệch · ➕ thiếu · ❓ chưa có nguồn trong bộ tài liệu · 💡 đề xuất/suy luận của Claude.

---

## 1. Định nghĩa DSS và IDSS

**DSS** ([W1], tr. 1): hệ thống giúp một hoặc nhiều người ra quyết định trong một lĩnh vực cụ thể bằng cách chọn phương án tốt nhất. Đặc điểm: hỗ trợ chứ không thay thế người ra quyết định; dùng cho bài toán bán cấu trúc hoặc phi cấu trúc; có phân tích what-if.
⚠️ Định nghĩa trong ghi chú bị sót chữ: "chọn phương án tốt nhất trong *một* phương án" phải là "trong *nhiều* phương án". Có lỗi chính tả "Descision". ➕ Định nghĩa này chưa ghi số trang nguồn.

**IDSS** ([W1], tr. 1). ✅ Đây là bản dịch sát định nghĩa của Sànchez-Marrè (iDSS, tr. 78): *"a highly reliable and accurate computer-based system that commonly uses several multidisciplinary methods, either data-driven or model-driven, being at least one of them from Artificial Intelligence field, … through analytical, synthetic, and prognosis tasks in an unstructured complex domain, and being able to learn from past decisions."*

## 2. Phân loại

### 2.1 Theo loại tri thức: model-driven và data-driven
*Lấy từ tài liệu:*
- **DSS** (iDSS, tr. 65–69). Model-driven DSS dùng các mô hình: first-principles, decision analysis (AHP, decision matrix, decision tree), optimization (trong đó có **MCDA**), simulation (Monte Carlo). Chất lượng hệ thống phụ thuộc vào chất lượng mô hình. Data-driven DSS gồm reporting, SQL, EIS, OLAP và các data model; chất lượng phụ thuộc vào dữ liệu. Sách viết: *"in practice, any DSS could be a mixture"* (tr. 65).
- **IDSS** (iDSS, tr. 94–96). Model-driven IDSS dùng các mô hình **AI**: agent-based simulation, expert-based models, model-based reasoning, qualitative reasoning. Data-driven IDSS chia thành unsupervised (descriptive, associative) và supervised (discriminant, predictive).

✅ Bảng so sánh của Sinh (tr. 3) và danh sách của W1 (tr. 2–3) khớp với sách. Có hai điểm diễn đạt chưa sát:
- ⚠️ Sinh viết "tác giả nhấn mạnh rằng trong thực tế **hầu hết** DSS là hỗn hợp". Sách chỉ nói một DSS **có thể** là hỗn hợp (tr. 65; với IDSS ở tr. 94).
- ⚠️ W1 trình bày "Hybrid" như loại thứ ba, ngang hàng với model-driven và data-driven. Sách không có loại thứ ba; sách chỉ nhận xét rằng hệ thống có thể trộn hai loại (tr. 94).

💡 **Điểm cần nói rõ trong báo cáo:** sách **không xếp MCDA vào model-driven IDSS**, vì danh sách ở tr. 95 chỉ gồm các mô hình AI. MCDA chỉ xuất hiện ở model-driven **DSS** cổ điển, mục optimization (tr. 65, 67). Cách lập luận nhất quán cho đề tài:
- PROMETHEE là thành phần model-driven theo nghĩa DSS (tr. 65–67). Trong IDSS, nó thuộc thành phần "Decision Analysis / First-Principles Methods" hoặc "Statistical/Numerical" (iDSS, tr. 97–98, Fig. 4.10).
- Tính "intelligent" (yêu cầu có ít nhất một phương pháp AI) đến từ causal ML. Đây là data-driven IDSS theo nghĩa inductive ML (tr. 96).

W1 (tr. 3) đã nêu đúng ý thứ hai. ❓ Lưu ý thêm: định nghĩa MCDA của iDSS (tr. 67) mô tả MCDA như bài toán tối ưu, trong đó *"preferences are modelled through constraints on the objective function"*. Cách nhìn này khác với cách tiếp cận outranking của PROMETHEE. Khi trích cần nói rõ sự khác biệt.

### 2.2 Theo tính chất bài toán: static, dynamic, hard-constrained
*Lấy từ tài liệu* (iDSS, tr. 93–94). **Static IDSS** hỗ trợ từng lần quyết định, thường chạy offline, *"mainly used to support multi-criteria decisions"*. Người dùng phân tích what-if và độ nhạy của phương án khi trọng số thay đổi. Ví dụ trong sách: thiết kế quy trình công nghiệp, đào tạo xử lý khẩn cấp, tung sản phẩm mới.

✅ Bảng của W1 (tr. 2) khớp với sách. ✅ Kết luận **"Static Hybrid IDSS"** của W1 (tr. 3) có căn cứ, vì mô tả static IDSS (đa tiêu chí, độ nhạy theo trọng số) trùng với vai trò của PROMETHEE.

## 3. Thành phần và kiến trúc

**"5 thành phần kinh điển"** ([W1], tr. 1): quản lý dữ liệu, quản lý mô hình, quản lý tri thức, giao diện, người dùng.
❓ **Không tìm thấy trong iDSS.** Sách liệt kê các *conceptual components* khác hẳn (tr. 97–98, Fig. 4.10): AI techniques, statistical/numerical methods, decision analysis/first-principles, ontological, economical cost và complementary systems. 💡 Mô hình 5 thành phần này có lẽ lấy từ các giáo trình DSS khác, ví dụ Turban et al. Cần tìm và ghi nguồn, nếu không thì bỏ. Bảng ánh xạ "Thành phần DSS → Lớp phần mềm" trong [KLC] (tr. 3) cũng dựa trên mô hình này nên đang thiếu nguồn.

**Kiến trúc 6 mức** ([W1], tr. 1), *lấy từ tài liệu* (iDSS, tr. 102–103, Fig. 4.12). Sáu mức là: data interpretation → data mining (thường offline) → analysis/synthesis → decision support (khi không có một phương án duy nhất thì trình bày tập phương án có thứ tự) → planning → actuation.
✅ Ghi chú khớp với sách. ➕ Ghi chú chưa có số trang, và chưa nói rõ kiến trúc này được đề xuất **cho dynamic IDSS**. Với static IDSS, sách chỉ dùng các mức cần thiết và thường bỏ mức actuation (tr. 103). W1 có nhắc ý bỏ actuation.

**Khung 3 lớp Analysis – Synthesis – Prognosis** ([W1], tr. 1; [W1], tr. 8 dùng khung này cho luồng 5 bước): *lấy từ tài liệu* (iDSS, tr. 104–106, Fig. 4.13–4.14). ✅

➕ **Thiếu:**
- Danh sách **yêu cầu của IDSS** (iDSS, tr. 99–101). Có hai yêu cầu nên dẫn: *"Exploring the External Constraints"*, trong đó có ràng buộc ngân sách, và *"Learning from Past Solved Problems"*.
- Thành phần **Economical Cost** (tr. 98). Đây là căn cứ trong sách cho tiêu chí chi phí và ràng buộc ngân sách.
- **Case INTERBOOK**: tập trung ngân sách marketing vào khách trung thành (iDSS, tr. 108–115, theo INDEX). Đây là case gần đề tài nhất trong sách, nên dùng ở phần tổng quan.

## 4. Hybrid DSS của đề tài

### 4.1 Thứ tự data-driven trước, model-driven sau (đã chốt)
Theo [KLC] (tr. 1); [Sinh] (tr. 3–4) và [W1] (tr. 8) cũng thống nhất:
1. Causal ML ước lượng CATE kèm khoảng tin cậy cho từng khách.
2. Gom kết quả theo phân khúc thành giá trị các tiêu chí.
3. PROMETHEE xếp hạng theo trọng số do nhà quản lý đặt.
4. Phân bổ theo ngân sách.

Lý do chọn thứ tự này ([KLC], tr. 1):
- Tên đề tài đặt causal ML trước.
- Tiêu chí quan trọng nhất của PROMETHEE là uplift, mà uplift chỉ có sau khi chạy mô hình nhân quả.
- Máy làm phần khách quan, con người làm phần chủ quan. Điều này đúng tinh thần DSS là hỗ trợ chứ không thay thế người quyết định.

✅ Ý cuối có căn cứ: sách PROMETHEE nói trọng số là *"space of freedom"* của người ra quyết định (PROMETHEE, tr. 168).

### 4.2 Vị trí so với các nghiên cứu khác
[Sinh] (tr. 4) nhận xét đề tài giống AG ở chỗ ước lượng uplift trước, tối ưu dưới ràng buộc ngân sách sau. Điểm khác là đề tài dùng xếp hạng đa tiêu chí để nhà quản lý tham gia vào quyết định. ✅ Khớp với AG (tr. 3, mục 3: *"two-steps approach: an estimation step and an optimization step"*).

💡 INDEX (mục 2.3) ghi nhận chưa có tài liệu nào trong bộ kết hợp uplift với MCDA. Đây là điểm đóng góp chính của đề tài và nên đưa vào phần "đóng góp".

### 4.3 Phương án là gì?
⚠️ **Mâu thuẫn chưa giải quyết**, xem [promethee.md](promethee.md) mục 8 và câu hỏi Q1–Q2:
- [KLC] (tr. 1–2) chọn dữ liệu X5. Phương án là 10–30 phân khúc. Lý do: X5 chỉ có 1 loại treatment; và nếu so sánh từng cặp ở mức khách thì có khoảng $4\times10^{10}$ cặp với 200 nghìn khách.
- [Sinh] (tr. 8–9) và [W1] (tr. 6–7) chọn Starbucks làm chính. Phương án là (phân khúc × ưu đãi). X5 chỉ dùng để đối chiếu phần causal ML.

Về thời gian: theo ngày sửa file thì [W1] (ngày 5/12, 11:17) được viết **sau** [KLC] (ngày 5/12, 10:20). Có thể [W1] là quyết định mới hơn, nhưng cần nhóm xác nhận.

## 5. Kiến trúc phần mềm web (đề xuất của [KLC], tr. 3–4)

| Lớp | Công nghệ |
|---|---|
| Frontend | React (Vite) + Ant Design/MUI; biểu đồ bằng Plotly hoặc Recharts |
| Backend | FastAPI (Python) |
| Causal ML | scikit-uplift, CausalML, EconML |
| Cơ sở dữ liệu | PostgreSQL (dùng SQLite khi phát triển) |

**Lý do chọn FastAPI:** cùng ngôn ngữ Python với các thư viện ML nên không cần cầu nối; tự sinh tài liệu API (Swagger); nhẹ hơn Django. **Phương án dự phòng:** Streamlit, nhanh hơn nhưng kém linh hoạt.

**Các module backend:** `data/`, `causal/`, `segmentation/`, `promethee/` (tự cài I/II/III và GAIA), `allocation/`, `api/`, `db/`.

**Hai luồng xử lý:**
- Luồng nặng chạy ngầm: huấn luyện mô hình và dự đoán CATE một lần cho toàn bộ khách, lưu bằng joblib và CSDL.
- Luồng nhẹ thời gian thực: PROMETHEE trên vài chục phân khúc chỉ mất vài mili giây, nên kết quả cập nhật ngay khi kéo slider.

💡 Cách tách hai luồng này khớp với kiến trúc iDSS: mức data mining thường chạy offline, còn mức decision support tương tác với người dùng (iDSS, tr. 103). Nên dẫn chỗ này để biện luận kiến trúc bằng tài liệu.

**Các bảng CSDL:** customers, purchases, features, uplift_models, predictions, segments, scenarios, results.
**Các API:** `POST /models/train`, `GET /models/{id}/evaluation`, `GET /segments`, `POST /promethee/run`, `POST /allocation`, `GET /export/{scenario_id}`.

⚠️ / ➕ **Chỗ chưa khớp giữa thiết kế kiến trúc và thiết kế giao diện của Sinh** (Sinh, tr. 11–12):
- CSDL và API chỉ phục vụ X5 (bảng `customers` và `purchases` lấy từ X5). Nếu dữ liệu chính là Starbucks thì cần thêm bảng `offers` (portfolio) và `events` (transcript), và phương án phải mang khóa (segment, offer).
- Bảng `scenarios` chưa có $s$ (Gaussian), $\alpha$ (PROMETHEE III), hướng Max/Min, loại hàm và trạng thái bật/tắt của từng tiêu chí.
- Bảng `results` chưa có quan hệ P/I/R của PROMETHEE I, khoảng của PROMETHEE III, profile và tọa độ GAIA.
- API chưa có endpoint cho GAIA, phân tích độ nhạy và so sánh kịch bản, trong khi Sinh thiết kế 6 màn hình cần các chức năng này.

❓ Bộ tài liệu **chưa có nguồn nào về kiến trúc web cho DSS**; INDEX mục 4 đã ghi nhận. Lý do chọn React, FastAPI và PostgreSQL hiện chỉ là lập luận của nhóm.
