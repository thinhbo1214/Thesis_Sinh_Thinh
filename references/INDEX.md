# Mục lục tài liệu tham khảo

> **Mục đích:** tra nhanh nên mở tài liệu nào, chương nào, trang nào cho từng chủ đề của khóa luận. Không cần đọc lại cả cuốn sách.
> Lập ngày 11/12/2026, dựa trên mục lục (bookmark) và tìm từ khóa trong toàn văn của 5 PDF trong `references/pdf/`.

## Quy ước

- **Số trang `tr.`** là **số trang in trong sách/bài báo**, dùng khi trích nguồn `(tên file, tr. X)`. Số này khác với số thứ tự trang trong file PDF:
  - `2022_iDSS.pdf`: độ lệch **không cố định**, vì bản PDF đã bỏ các trang trắng (+26 ở tr. 1, +24 ở tr. 57, +20 ở tr. 411). Luôn tra theo marker `printed=` hoặc file `.toc.md`. Phần đầu sách đánh số La Mã.
  - `Algorithms for Decision Making.pdf`: trang PDF = trang in + 22.
  - `promethee.pdf`: đây là chương trích từ một cuốn sách, trang in **163–195**, tức trang PDF = trang in − 162.
  - Hai bài báo: dùng số trang PDF (bài Langen & Huber đánh số 1/37…37/37, khớp với trang PDF; bài Albert & Goldenberg không in số trang).
- **Cách tra trong bản markdown** (`references/md/<tên>.md`): trước mỗi trang có marker `<!-- page pdf=N printed=X -->`. Muốn mở tr. 67 của iDSS thì tìm chuỗi `printed=67`.
- Mục lục đầy đủ của từng tài liệu nằm ở `references/md/<tên>.toc.md`.

### ⚠️ Chất lượng bản markdown: phần chữ đọc được, công thức thì tùy file

| File | Chữ | Công thức | Khi cần công thức thì xem |
|---|---|---|---|
| `promethee.md` | Tốt | ❌ **Mất hết**: trong PDF, công thức là ảnh, nên markdown chỉ còn dòng trống | Ảnh trang `references/pdf/pages/promethee/promethee_tr<trang in>.png` (tr. 163–188) |
| `How causal machine learning...md` | Tốt | ❌ Lỗi font, ví dụ `ð4Þ`, `¼` | Ảnh trang `references/pdf/pages/langen-huber/langen-huber_tr<trang>.png` (tr. 12–20, 26–28) |
| `E-Commerce Promotions...md` | Tốt | Đọc được (Unicode) | markdown |
| `Algorithms for Decision Making.md` | Tốt | Đọc được, nằm trong khối `<!-- Start of picture text -->` | markdown |
| `2022_iDSS.md` | Tốt | Phần lớn là văn xuôi, ít công thức | markdown |

Thư mục ảnh trang nằm trong `references/pdf/`, nên Git bỏ qua giống PDF gốc. Máy khác muốn có ảnh thì chép PDF vào rồi chạy `python references/pdf_to_md.py`. Script tự xuất ảnh theo cấu hình `RENDER_PAGES`.
- Thêm PDF mới: chép vào `references/pdf/`, chạy `python references/pdf_to_md.py` (cần `pip install pymupdf4llm`), rồi bổ sung vào file này. Nếu PDF là chương trích từ sách mà không có nhãn trang, thêm offset vào `PRINTED_OFFSET` trong script.
- Dấu ⭐ đánh dấu phần **nên đọc kỹ**. Dòng **"Nhận xét (Claude)"** là đánh giá/đề xuất của Claude, không phải nội dung của tài liệu.

---

## 1. Tổng quan

| Tên tắt | File | Tác giả, năm | Loại | Vai trò trong khóa luận |
|---|---|---|---|---|
| **PROMETHEE** | `promethee.pdf` | J.-P. Brans & B. Mareschal, chương 5 "PROMETHEE Methods" (sách tổng quan MCDA, tr. 163–195) | Chương sách, 33 tr. | ⭐ **Nguồn chính cho phần model-driven**: preference function, flow, PROMETHEE I/II, GAIA, V, VI, GDSS |
| **Langen-Huber** | `How causal machine learning can leverage marketing strategies.pdf` | H. Langen & M. Huber, *PLOS ONE*, 2023 | Bài báo, 37 tr. | ⭐ **Nguồn chính cho phần data-driven**: causal forest, ATE/GATE/CATE, optimal policy learning cho chiến dịch coupon |
| **Albert-Goldenberg** | `E-Commerce Promotions Personalization via Online Multiple-Choice Knapsack with Uplift Modeling.pdf` | J. Albert & D. Goldenberg (Booking.com), 2021 | Bài báo, 10 tr. | ⭐ **Uplift + phân bổ ưu đãi dưới ràng buộc ngân sách** (bài toán gần đề tài nhất) |
| **iDSS** | `2022_iDSS.pdf` | M. Sànchez-Marrè, *Intelligent Decision Support Systems*, Springer, 2022 | Sách, 826 tr. PDF | **Khung lý thuyết DSS**: phân loại model-driven / data-driven, kiến trúc IDSS, quy trình phát triển, case study khách hàng |
| **ADM** | `Algorithms for Decision Making.pdf` | M. J. Kochenderfer, T. A. Wheeler, K. H. Wray, MIT Press, 2022 | Sách, 690 tr. PDF | **Tham khảo phụ**: utility, ra quyết định đơn, bandit (exploration/exploitation). Không có MCDA hay causal ML |

---

## 2. Tra nhanh theo chủ đề

### 2.1 PROMETHEE (model-driven)

| Cần tìm | Mở ở đâu |
|---|---|
| Lịch sử họ PROMETHEE (I → VI, GAIA) | PROMETHEE, tr. 164 |
| Bài toán đa tiêu chí: bảng đánh giá, quan hệ dominance, "không có nghiệm tối ưu duy nhất" | PROMETHEE, tr. 164–166 |
| 7 "requisite" của một phương pháp MCDA tốt (lý do chọn PROMETHEE) | PROMETHEE, tr. 166–167 |
| ⭐ Trọng số (information *between* criteria) | PROMETHEE, tr. 168 |
| ⭐ Preference function, generalised criterion (information *within* criteria) | PROMETHEE, tr. 169–170 |
| ⭐ **6 loại preference function** (Table 5.3) và ý nghĩa của các tham số $q$, $p$, $s$ | PROMETHEE, tr. 170–171 |
| ⭐ Aggregated preference index $\pi(a,b)$ | PROMETHEE, tr. 171–172 |
| ⭐ Positive / negative outranking flow $\phi^+$, $\phi^-$ | PROMETHEE, tr. 172–173 |
| ⭐ **PROMETHEE I** (partial ranking: P, I, R) | PROMETHEE, tr. 173–174 |
| ⭐ **PROMETHEE II** (complete ranking, net flow $\phi$) | PROMETHEE, tr. 174 |
| Profile của phương án (phân rã net flow theo từng tiêu chí) | PROMETHEE, tr. 174–175 |
| **PROMETHEE III** | ⚠️ **Không có trong bộ tài liệu**, xem mục 4 |
| GAIA plane: biểu diễn trực quan phương án và tiêu chí | PROMETHEE, tr. 175–179 |
| Decision stick / decision axis (ảnh hưởng của trọng số) | PROMETHEE, tr. 179–181 |
| PROMETHEE VI: sensitivity analysis, vùng tự do của trọng số | PROMETHEE, tr. 181–182 |
| ⭐ **PROMETHEE V**: chọn nhiều phương án dưới ràng buộc (quy hoạch 0–1) | PROMETHEE, tr. 182–183 |
| PROMETHEE GDSS (ra quyết định nhóm) | PROMETHEE, tr. 183–186 |
| Phần mềm DECISION LAB: giao diện, ví dụ số, báo cáo | PROMETHEE, tr. 186–189 |
| MCDA trong phân loại DSS (định nghĩa ngắn, không có công thức) | iDSS, tr. 65, 67 |
| AHP (để so sánh với PROMETHEE) | iDSS, tr. 66 |
| Multiple-attribute approach, decision matrix dạng utility | iDSS, tr. 27–30 |
| Utility function, maximum expected utility (nền tảng lý thuyết quyết định) | ADM, tr. 109–116 (Ch. 6) |
| Pareto frontier, trade analysis giữa nhiều mục tiêu | ADM, tr. 285, 290 (Ch. 14, mục Trade Analysis) |

### 2.2 Causal ML / uplift modeling (data-driven)

| Cần tìm | Mở ở đâu |
|---|---|
| Tổng quan causal inference trong marketing | Langen-Huber, tr. 3–5 (mục 2.1) |
| So sánh predictive ML với causal ML trong marketing | Langen-Huber, tr. 5–7 (mục 2.2–2.3) |
| Dữ liệu: coupon campaign của nhà bán lẻ, công khai trên Kaggle | Langen-Huber, tr. 1 (Data Availability), tr. 10–12 (mục 4) |
| ⭐ Định nghĩa causal effect (potential outcomes, ATE, CATE) | Langen-Huber, tr. 12 (mục 5.1) |
| ⭐ Giả định nhận dạng: conditional independence, common support | Langen-Huber, tr. 13–15 (mục 5.2) |
| ⭐ **Causal forest** (thuật toán, tham số) | Langen-Huber, tr. 17–18 (mục 6.1) |
| ATE bằng doubly robust score (gói `grf` trong R) | Langen-Huber, tr. 18–19 (mục 6.2) |
| GATE: hiệu ứng theo nhóm khách hàng (tuổi, thu nhập, chi tiêu) | Langen-Huber, tr. 19 (mục 6.3); kết quả tr. 24–26 |
| ⭐ **Optimal policy learning** (policy tree, Athey & Wager): nên tặng coupon cho ai | Langen-Huber, tr. 19–20 (mục 6.4); kết quả tr. 26–28 (mục 7.4) |
| Robustness check, goodness of fit | Langen-Huber, tr. 20, 28 |
| ⭐ Bài toán treatment effect cho **nhiều loại ưu đãi** ($\text{CATE}(i,k)$) | Albert-Goldenberg, tr. 2–3 (mục 2.1) |
| Chọn uplift model theo **Qini score** | Albert-Goldenberg, tr. 6 (mục 4.2) |
| Thiết kế randomized controlled trial (RCT) để có dữ liệu huấn luyện | Albert-Goldenberg, tr. 5 (mục 4.1) |

### 2.3 Phân bổ ưu đãi dưới ràng buộc (cầu nối giữa hai phần)

| Cần tìm | Mở ở đâu |
|---|---|
| ⭐ Bài toán phân bổ promotion = Multiple-Choice Knapsack Problem (MCKP), ràng buộc ngân sách | Albert-Goldenberg, tr. 3 (mục 2.2–2.3) |
| ⭐ Lời giải online cho MCKP, độ phức tạp, ví dụ nhỏ (toy example) | Albert-Goldenberg, tr. 3–5 (mục 3) |
| Kết quả: so sánh các phương pháp gán ưu đãi | Albert-Goldenberg, tr. 7–9 (mục 4.4, 5) |
| PROMETHEE V: chọn tập phương án dưới ràng buộc (ví dụ ngân sách) | PROMETHEE, tr. 182–183 |
| Optimal policy: luật gán coupon dạng cây | Langen-Huber, tr. 26–28 |
| Bandit, exploration–exploitation (nếu muốn học online) | ADM, tr. 293–305 (Ch. 15) |

> **Nhận xét (Claude):** Hai bài báo tối ưu theo **một mục tiêu** (doanh số hoặc purchase completion), có thể thêm ràng buộc ngân sách. Chưa tài liệu nào **kết hợp uplift với MCDA/PROMETHEE**. Đây chính là khoảng trống mà khóa luận lấp vào, nên đưa vào phần "đóng góp" và "tổng quan nghiên cứu". Có thể dùng uplift ($\widehat{\text{CATE}}$) làm một hoặc nhiều tiêu chí trong bảng đánh giá của PROMETHEE, bên cạnh chi phí, rủi ro, v.v.

### 2.4 DSS: khái niệm, phân loại, kiến trúc

| Cần tìm | Mở ở đâu |
|---|---|
| Vì sao cần công cụ hỗ trợ quyết định | iDSS, tr. 3–7 (Ch. 1) |
| Lý thuyết quyết định, phân loại quyết định | iDSS, tr. 9–26 (Ch. 2.1–2.3) |
| Ra quyết định khi chắc chắn / rủi ro / bất định | iDSS, tr. 27–40 (Ch. 2.4.1) |
| Decision tree, influence diagram | iDSS, tr. 44–50 |
| Ra quyết định nhóm | iDSS, tr. 50–53 (Ch. 2.5) |
| Lịch sử MIS → DSS | iDSS, tr. 57–64 (Ch. 3.1–3.2) |
| ⭐ **Phân loại DSS: model-driven và data-driven** (làm cơ sở cho thiết kế hybrid) | iDSS, tr. 65–71 (Ch. 3.3) |
| Định nghĩa IDSS, các loại IDSS (static IDSS hỗ trợ multi-criteria decisions) | iDSS, tr. 77–96 (Ch. 4.1–4.3; static IDSS ở tr. 93) |
| ⭐ **Thành phần khái niệm của IDSS** (Fig. 4.10) | iDSS, tr. 97–99 (Ch. 4.4) |
| Yêu cầu của IDSS | iDSS, tr. 99–102 (Ch. 4.5) |
| ⭐ **Kiến trúc IDSS** (Fig. 4.12) | iDSS, tr. 102–104 (Ch. 4.6) |
| ⭐ Quy trình phân tích, thiết kế, phát triển IDSS (Fig. 4.14) | iDSS, tr. 104–106 (Ch. 4.7) |
| Đánh giá IDSS (tiêu chí đánh giá) | iDSS, tr. 106–108 (Ch. 4.8) |
| ⭐ **Case INTERBOOK**: phân biệt khách trung thành / khách vãng lai để tập trung ngân sách marketing (clustering + rule + decision tree + kNN, Fig. 4.15) | iDSS, tr. 108–115 (Ch. 4.9) |
| Data-driven IDSS: pre-processing, các phương pháp data mining | iDSS, tr. 225–401 (Ch. 6) |
| Case **GIFTCO**: market basket, quyết định khuyến mãi/giảm giá | iDSS, tr. 482–493 (Ch. 7.2.2; khuyến mãi ở tr. 483) |
| Case **COATEX**: sales planning, giá và chiến lược marketing | iDSS, tr. 516–529 (Ch. 7.2.4) |
| Công cụ: Weka, KNIME, Orange, R, Python… | iDSS, tr. 533–579 (Ch. 8; Python ở tr. 565) |
| Recommender system: kiến trúc tổng quát | iDSS, tr. 739–754 (Ch. 9.5; kiến trúc ở tr. 742) |
| Thách thức mở của IDSS | iDSS, tr. 769–786 (Ch. 10.2) |

### 2.5 Kiến trúc phần mềm và nền tảng web

| Cần tìm | Mở ở đâu |
|---|---|
| Kiến trúc tổng quát của IDSS | iDSS, tr. 102–104 |
| Giao diện của một phần mềm PROMETHEE (DECISION LAB: nhập bảng đánh giá, chọn preference function, xem flow, GAIA, kịch bản) | PROMETHEE, tr. 186–189 |
| Hệ PROMCALC & GAIA (bài gốc về DSS cho PROMETHEE) | Chỉ có trong danh mục tham khảo của chương PROMETHEE: Brans & Mareschal (1994), *Decision Support Systems* 12(4–5) |
| Kiến trúc **web app** | ⚠️ **Không có trong bộ tài liệu**, xem mục 4 |

---

## 3. Chi tiết từng tài liệu

### 3.1 PROMETHEE: `promethee.pdf`

**Nội dung:** Chương tổng quan về phương pháp luận PROMETHEE–GAIA, do chính hai tác giả của phương pháp viết. Thông tin đầu vào chỉ gồm hai thứ: một preference function cho mỗi tiêu chí và trọng số của các tiêu chí (tr. 163, Abstract). Chương trình bày PROMETHEE I, II, GAIA, VI, V, GDSS và phần mềm DECISION LAB qua một ví dụ số.

**Cấu trúc (trang in):**
- tr. 163: Abstract · tr. 164: History, Multicriteria Problems
- tr. 166–167: Requisites 1–7 cho một phương pháp MCDA phù hợp
- tr. 168–171: The PROMETHEE Preference Modelling Information (between / within criteria, Table 5.3: 6 preference function)
- tr. 171–175: The PROMETHEE I and II Rankings (aggregated preference indices, outranking flows, PROMETHEE I, PROMETHEE II, profiles)
- tr. 175–181: GAIA (GAIA plane, decision stick, decision axis)
- tr. 181–182: PROMETHEE VI · tr. 182–183: PROMETHEE V · tr. 183–186: PROMETHEE GDSS
- tr. 186–189: DECISION LAB · tr. 189–195: References

**Lưu ý:**
- Tr. 168 ghi rõ: *"The PROMETHEE III and IV extensions are not discussed here. Additional information can be found in [17]."* Tài liệu [17] là Brans, Mareschal & Vincke (1984), *PROMETHEE: A new family of outranking methods in multicriteria analysis*, Operational Research '84, tr. 477–490 (theo danh mục tham khảo, tr. 190). Tr. 164 chỉ có một câu: PROMETHEE III là "ranking based on intervals".
- Bài gốc PROMETHEE nên trích kèm: Brans & Vincke (1985), *Management Science* 31(6); Brans, Mareschal & Vincke (1986), *EJOR* 24(2) (theo danh mục tham khảo, tr. 190).

### 3.2 Langen-Huber: `How causal machine learning can leverage marketing strategies.pdf`

**Nội dung:** Dùng causal ML để đánh giá tác động nhân quả của một chiến dịch coupon lên doanh số của nhà bán lẻ. Bài ước lượng ATE cho 5 loại coupon và GATE theo nhóm khách hàng, rồi dùng optimal policy learning để xác định nên phát coupon cho nhóm nào (tr. 1, Abstract). Kết quả: chỉ coupon drugstore và other food có tác động dương, có ý nghĩa thống kê; hiệu quả khác nhau theo mức chi tiêu trước chiến dịch (tr. 1, 26). Công cụ: gói `grf` của R (tr. 19). Dữ liệu công khai trên Kaggle ("predicting-coupon-redemption", tr. 1).

**Cấu trúc (trang PDF = trang bài):** 1 Introduction (1) · 2 Related literature (3–7) · 3 Context and contribution (7) · 4 Data (10) · 5 Identification (12–16) · 6 Empirical strategy (16–20) · 7 Empirical results (21–29) · 8 Conclusion (29) · References (32–37).

> **Nhận xét (Claude):** Dữ liệu Kaggle này có thể dùng làm **dữ liệu mẫu cho `data/`**, và kết quả GATE/policy trong bài là mốc để đối chiếu. Đây là dữ liệu quan sát (không phải RCT), nên phần data-driven phải nêu rõ các giả định ở mục 5.2.

### 3.3 Albert-Goldenberg: `E-Commerce Promotions ... Uplift Modeling.pdf`

**Nội dung:** Bài toán Online Constrained Multiple-Choice Promotions Personalization: với mỗi khách, chọn một trong nhiều promotion (hoặc không tặng) để tối đa purchase completion mà vẫn giữ ngân sách toàn cục. Bài mô hình hóa thành Online Multiple-Choice Knapsack, có xét trường hợp weight/value âm, và đạt trên 99,7% tác động tối ưu (tr. 1, Abstract). Bài ước lượng hai đại lượng uplift, $\text{CATE}_Y(i,k)$ cho xác suất mua và $\text{CATE}_L(i,k)$ cho doanh thu ròng/chi phí. Mô hình được chọn theo Qini score, huấn luyện trên dữ liệu RCT hơn 20 triệu dòng tại Booking.com (tr. 5–6).

**Cấu trúc (trang PDF):** 1 Introduction (1) · 2 Problem formulation (2–3: treatment effect, MCKP, toy example) · 3 Solution framework (3–5: CATE estimation, MCKP approximation, complexity, toy example) · 4 Experimental study (5–7) · 5 Results (8–9) · 6 Conclusion (9).

> **Nhận xét (Claude):** Bài này gần đề tài nhất, vì cũng là bài toán "uplift → phân bổ ưu đãi". Tuy vậy bài tối ưu bằng knapsack chứ không dùng MCDA. Nên dùng làm **baseline để so sánh** với cách tiếp cận PROMETHEE của nhóm. Toy example ở mục 2.3 và 3.4 nhỏ, tính tay được, phù hợp để minh họa.

### 3.4 iDSS: `2022_iDSS.pdf`

**Nội dung:** Giáo trình về Intelligent DSS, gồm 3 phần: Fundamentals (Ch. 1–3: quyết định, lịch sử và phân loại DSS), IDSS (Ch. 4–7: model-driven và data-driven IDSS, kèm nhiều case study), Development & Application (Ch. 8–10: công cụ, chủ đề nâng cao, recommender system).

**Các phần liên quan:** xem mục 2.4. Các chương có thể **bỏ qua** với đề tài này: Ch. 5.2 (agent-based simulation), 5.5 và 7.1.4 (qualitative reasoning), 9.3–9.4 (temporal/spatial reasoning).

**Lưu ý:**
- Sách **không nhắc đến PROMETHEE** (đã tìm toàn văn). MCDA chỉ được định nghĩa trong một đoạn ngắn (tr. 67).
- Từ "causal" trong sách chủ yếu là causal loop diagram (system dynamics, tr. 450–462) và Bayesian network (tr. 595–623), **không phải causal ML / uplift**.

### 3.5 ADM: `Algorithms for Decision Making.pdf`

**Nội dung:** Sách giáo khoa về ra quyết định dưới bất định: probabilistic reasoning (Bayesian network), MDP, reinforcement learning, POMDP, multiagent. Mã minh họa viết bằng Julia.

**Các phần liên quan:**
- Ch. 6 Simple Decisions, tr. 109–123: rational preferences, utility function, utility elicitation, MEU, decision network, value of information
- Ch. 14 Policy Validation, tr. 275–290: mục Trade Analysis (tr. 285) về Pareto frontier khi có nhiều mục tiêu
- Ch. 15 Exploration and Exploitation, tr. 293–305: bandit problem

> **Nhận xét (Claude):** Đây là tài liệu phụ, chủ yếu để trích định nghĩa utility và trade-off đa mục tiêu. Sách không có MCDA/outranking, causal inference hay marketing (đã tìm toàn văn).

---

## 4. Lỗ hổng tài liệu (cần bổ sung)

| Thiếu | Vì sao cần | Gợi ý nguồn (Claude đề xuất, **cần tự kiểm tra trước khi trích**) |
|---|---|---|
| ⚠️ **PROMETHEE III** | Cô yêu cầu PROMETHEE I/II/III, nhưng `promethee.pdf` không trình bày III (tr. 168) | Brans, Mareschal & Vincke (1984), tài liệu [17] trong `promethee.pdf`; Brans & Mareschal (2002), sách *PROMETHEE-GAIA* (Ellipses), [16] trong `promethee.pdf` |
| ⚠️ Kiến trúc web app cho DSS | Cô yêu cầu trình bày kiến trúc và lý do chọn nền tảng web | Chưa có tài liệu nào trong bộ này |
| Meta-learner cho uplift (S-/T-/X-/DR-learner), Qini/AUUC | Langen-Huber chỉ dùng causal forest; Albert-Goldenberg chỉ nhắc đến Qini mà không giải thích | Chưa có |
| Tài liệu tiếng Việt / bối cảnh Việt Nam | Phần bối cảnh của báo cáo | Chưa có |
