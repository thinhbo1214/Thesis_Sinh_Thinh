# Causal ML / uplift modeling: tổng hợp ghi chú nhóm

> Tổng hợp ngày 11/12/2026 từ `notes/raw/md/`, đã đối chiếu với `references/`. Cách viết tắt và ký hiệu giống [promethee.md](promethee.md):
> **[Sinh]**, **[W1]** = `bao cao week1`, **[KLC]** = kết luận chung; **LH** = Langen & Huber (2023); **AG** = Albert & Goldenberg (2021).
> ✅ khớp · ⚠️ sai/lệch · ➕ thiếu · ❓ chưa có nguồn trong bộ tài liệu · 💡 đề xuất/suy luận của Claude.

---

## 1. Vì sao cần causal ML thay cho mô hình dự báo

**Ghi chú nhóm** ([W1], tr. 3): response model truyền thống dự báo *khả năng mua*, nên dễ chọn nhầm những khách đằng nào cũng mua. Causal ML đo *tác động* của ưu đãi lên hành vi mua.

✅ Có nguồn: LH (tr. 5–7, mục 2.2–2.3) so sánh predictive ML với causal ML trong marketing. LH còn có một ví dụ đơn giản về rủi ro khi quyết định dựa trên mô hình dự báo doanh số từ dữ liệu quan sát (LH, tr. 7).

## 2. Khung potential outcomes, ATE, CATE

**Ghi chú nhóm** ([W1], tr. 3):
- Mỗi khách có hai kết quả tiềm năng: $Y(1)$ nếu nhận ưu đãi và $Y(0)$ nếu không nhận. Không bao giờ quan sát được cả hai.
- $\text{ATE} = E[Y(1)-Y(0)]$ là tác động trung bình trên toàn bộ khách.
- $\text{CATE}(x) = E[Y(1)-Y(0)\mid X=x]$ là tác động trung bình ở nhóm khách có đặc trưng $x$, và có thể âm.

✅ Khớp với LH (tr. 12, mục 5.1). ➕ GATE (tác động theo nhóm khách) là đại lượng nhóm dùng làm tiêu chí C1 của PROMETHEE, nhưng ghi chú chưa định nghĩa. Nguồn: LH (tr. 19, mục 6.3; kết quả ở tr. 24–26).

**Nhiều loại ưu đãi.** AG (tr. 2) định nghĩa $\text{CATE}_Y(i,k)$, tác động của promotion $k$ lên xác suất mua của khách $i$, và $\text{CATE}_L(i,k)$, tác động lên doanh thu ròng. ➕ Nếu nhóm dùng Starbucks, với 10 ưu đãi, thì cần đúng dạng ký hiệu $\text{CATE}(i,k)$ này. Ghi chú hiện chưa có.

## 3. Giả định nhận dạng

**Ghi chú nhóm** ([W1], tr. 3) nêu 3 giả định: không có biến gây nhiễu ẩn, có vùng hỗ trợ chung (common support), và SUTVA. Dữ liệu RCT bảo đảm được hai giả định đầu.

✅ Khớp với LH:
- Conditional independence, còn gọi là "selection on observables" hay unconfoundedness: tr. 13.
- Common support: tr. 13–15.
- SUTVA: tr. 14. LH giải thích SUTVA gồm hai ý: coupon của khách này không ảnh hưởng đến kết quả của khách khác, và không tồn tại nhiều "phiên bản" coupon khác nhau.

💡 Ý "không có nhiều phiên bản" đáng chú ý với Starbucks. Các ưu đãi gửi qua những kênh khác nhau (`channels`), nên có thể bị coi là nhiều phiên bản của cùng một treatment.

⚠️ **Mâu thuẫn ngay trong [W1]:**
- Tr. 3 viết "dữ liệu phát ưu đãi ngẫu nhiên (RCT) **như X5** đảm bảo hai giả định đầu".
- Bảng so sánh ở tr. 6 lại ghi X5 "Phát ngẫu nhiên: **Chưa xác nhận**".

Cần thống nhất lại. Xem Q6 trong [cau-hoi-mo.md](cau-hoi-mo.md).

## 4. Bốn nhóm khách

**Ghi chú nhóm** ([W1], tr. 3):
- Persuadables: CATE > 0, nên gửi ưu đãi.
- Sure Things và Lost Causes: CATE ≈ 0, gửi là phí tiền.
- Sleeping Dogs: CATE < 0, gửi là gây hại.

❓ **Phân loại này không có trong bộ tài liệu.** LH và AG đều không dùng các thuật ngữ này. 💡 Nguồn thường được trích cho cách phân loại này là các bài tổng quan về uplift, ví dụ Kane, Lo & Zheng (2014) hoặc Radcliffe & Surry. Nhóm cần tự kiểm tra trước khi trích.

## 5. Các mô hình uplift

**Ghi chú nhóm** ([W1], tr. 3–4) so sánh ưu nhược điểm của các mô hình:
- S-learner, T-learner, X-learner
- Class Transformation, DR-learner
- Uplift Tree, Uplift Forest, Causal Forest

Kiểm tra nguồn trong bộ tài liệu:

| Mô hình | Có trong tài liệu? |
|---|---|
| T-learner | AG chỉ nhắc tên ("two-models estimator [10]", tr. 1, 3), không phân tích |
| Class Transformation | AG chỉ nhắc tên ("transformed outcome estimator [1]", tr. 1, 3) |
| X-learner | AG chỉ nhắc tên ("[15]", tr. 1, 3) |
| S-learner, DR-learner, Uplift Tree/Forest | ❓ Không có |
| **Causal Forest** | ✅ LH (tr. 17–18, mục 6.1): mỗi cây dùng một mẫu con 50%, tổng cộng 2.000 mẫu; tách mẫu để tránh overfit (tr. 9, 17); dùng gói `grf` của R |
| Doubly robust score (cho ATE) | ✅ LH (tr. 18–19, mục 6.2) |

⚠️ **Bảng ưu nhược điểm trong [W1] gần như không có nguồn.** Riêng phần Causal Forest khớp với LH. Ý "đã dùng cho coupon bán lẻ" đúng: chính LH đã dùng (tr. 1). Ý "mỗi việc chỉ dùng nửa dữ liệu" có thể đối chiếu với LH, tr. 17. ➕ Cần bổ sung nguồn gốc cho meta-learner, ví dụ Künzel et al. (2019) cho X-learner; đây chính là tài liệu [15] trong danh mục tham khảo của AG. INDEX mục 4 đã liệt kê lỗ hổng này.

💡 *Claude nhận xét:* với Class Transformation, ghi chú viết "Cần chia 50/50". Phát biểu này chỉ đúng với dạng gốc của phương pháp; có biến thể dùng trọng số propensity để bỏ điều kiện này. Nên ghi chú "ở dạng cơ bản".

**Đề xuất của nhóm** ([W1], tr. 7–8):
- Mô hình chính: **Causal Forest**, vì cho CATE kèm khoảng tin cậy.
- Đối chứng: T-learner, Class Transformation và response model truyền thống.
- Tùy chọn: Uplift Tree để tạo phân khúc dễ đọc.
- Lựa chọn cuối cùng quyết định bằng Qini/AUUC.

## 6. Đánh giá mô hình: Qini, AUUC

✅ AG (tr. 3, 6) dùng Qini curve và Qini score để chọn mô hình. ➕ Bộ tài liệu **không có định nghĩa** Qini và AUUC; INDEX mục 4 đã ghi nhận. Ghi chú nhóm cũng chưa định nghĩa hai chỉ số này.

## 7. Optimal policy learning

➕ **Ghi chú chưa đề cập**, dù đây là phần rất sát đề tài. LH (tr. 19–20, mục 6.4; kết quả ở tr. 26–28) dùng policy tree theo Athey & Wager để học luật "phát coupon cho nhóm nào" dưới dạng cây quyết định.

💡 Policy tree vừa là một **baseline** để so sánh với PROMETHEE, vừa là một cách **tạo phân khúc** có căn cứ. Cách này có thể thay cho phân cụm RFM như đề xuất trong [KLC], tr. 2.

## 8. Thư viện Python

Ghi chú nhóm ([W1], tr. 4–5) đề xuất kết hợp ba thư viện:
- **EconML** cho Causal Forest có khoảng tin cậy.
- **CausalML** cho Uplift Tree và trường hợp nhiều ưu đãi.
- **scikit-uplift** để tải dữ liệu X5 và tính Qini/AUUC.

❓ Không có tài liệu nào trong `references/` nói về các thư viện này. 💡 Một số ô trong bảng so sánh có thể đã lỗi thời hoặc sai. Dưới đây là điều Claude nhớ, **cần kiểm tra lại trên tài liệu chính thức của từng thư viện**:
- EconML: giấy phép MIT. Các bản gần đây có module `econml.validate` (DRTester) tính được Qini/TOC, nên ô "Qini không có sẵn" có thể không còn đúng.
- CausalML: có `CausalRandomForestRegressor` và các hàm Qini/AUUC trong `causalml.metrics`. Như vậy các ô "Chưa kiểm tra" ở hàng Causal Forest và Qini có khả năng là "Có".

## 9. Dữ liệu

Tóm tắt ghi chú nhóm ([W1], tr. 5–7):

| | Starbucks Rewards (đề xuất làm chính) | X5 RetailHero (đối chiếu) |
|---|---|---|
| Loại ưu đãi | 10 ưu đãi, 3 loại (BOGO, discount, informational) | 1 (gửi hoặc không gửi SMS) |
| Chi phí ưu đãi | Có (`reward`) | Không có |
| Dữ liệu thật? | Không, mô phỏng | Có |
| Phát ngẫu nhiên? | Chưa xác nhận | Mâu thuẫn, xem mục 3 |
| Quy mô | 17.000 khách, khoảng 306 nghìn sự kiện | 200.039 dòng `uplift_train`; tỷ lệ treatment 0,5 |

Cách xử lý điểm yếu của Starbucks ([W1], tr. 7):
- Kiểm tra cân bằng giữa các nhóm (balance check).
- Dùng DR-learner hoặc Causal Forest (DML) nếu dữ liệu lệch.
- Dựng bảng (X, T, Y) với đơn vị quan sát là (khách, lần nhận ưu đãi).
- Đánh dấu các ưu đãi chồng lấn nhau, vì chúng vi phạm SUTVA.

⚠️ [W1] (tr. 6) viết "trong **8 bộ** đã khảo sát" nhưng bảng chỉ liệt kê **4 bộ**.
➕ **Thiếu một ứng viên quan trọng:** bộ dữ liệu coupon của LH, công khai trên Kaggle với tên "predicting-coupon-redemption" (LH, tr. 1, 10–12). Đây là dữ liệu bán lẻ thật, có nhiều loại coupon (LH ước lượng ATE theo loại coupon), và quan trọng nhất là **đã có kết quả công bố để đối chiếu**. Điểm yếu là dữ liệu quan sát, không phải RCT (LH, tr. 13–15). Xem Q5.
