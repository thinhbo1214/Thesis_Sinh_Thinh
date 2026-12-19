# Luồng hệ thống: từ dữ liệu khách hàng đến kế hoạch phân bổ ưu đãi

> Nhóm: Huỳnh Văn Sinh, Thịnh · Cập nhật 11/12/2026
> Mọi con số trong tài liệu lấy từ **lần chạy thật gần nhất** (ngày 11/12/2026: phần A lúc 14:20, phần B, C lúc 15:02–15:03), không phải số minh họa. Riêng `features.parquet` là kết quả lần chạy của Thịnh ngày 10/12, vì máy chạy lại không có file `purchases.csv` (khoảng 4,5 GB).

---

## 0. Tổng quan

**Bài toán.** Có ngân sách $B$ và 3 gói ưu đãi gửi qua SMS. Cần quyết định *nhóm khách nào* nhận *gói nào* để số lượt mua tăng thêm là lớn nhất, đồng thời cân nhắc độ bất định, rủi ro và chi phí.

**Hệ thống là Hybrid DSS gồm ba phần, chạy theo thứ tự:**

```
 PHẦN A (Thịnh) - data-driven               PHẦN B (Sinh) - model-driven            PHẦN C (Sinh)
 ┌──────────────────────────────┐          ┌───────────────────────────────┐       ┌───────────────────┐
 │ Dữ liệu X5 (200.039 khách)   │          │ 10 phân khúc x 3 gói          │       │ Chia ngân sách B  │
 │ → đặc trưng khách            │ uplift   │ = 30 phương án, 4 tiêu chí    │ 1 gói │ (quy hoạch 0/1)   │
 │ → X-learner / DR-learner     │ ───────► │ → PROMETHEE I, II, III        │ ────► │ → phân khúc nào   │
 │ → uplift từng khách (CATE)   │ từng     │ → chọn gói cho mỗi phân khúc  │ mỗi   │   được gửi        │
 └──────────────────────────────┘ khách    └───────────────────────────────┘ PK    └───────────────────┘
```

**Thứ tự chạy** (từ gốc repo):

| # | File | Bước | Người làm |
|---|---|---|---|
| 1 | `src/data_driven/features.py` | Tạo đặc trưng khách | Thịnh |
| 2 | `src/data_driven/run.py` | Huấn luyện và đánh giá mô hình uplift | Thịnh |
| 3 | `src/model_driven/offers.py` | Định nghĩa 3 gói ưu đãi | Sinh |
| 4 | `src/model_driven/alternatives.py` | Chia phân khúc, tạo 30 phương án | Sinh |
| 5 | `src/model_driven/select_offer.py` (gọi `promethee.py`) | PROMETHEE, chọn gói | Sinh |
| 6 | `src/model_driven/allocate.py` | Chia ngân sách | Sinh |
| 7 | `src/model_driven/sensitivity.py` | Phân tích độ nhạy | Sinh |

Hai file hỗ trợ: `src/paths.py` (đường dẫn dùng chung) và `src/config.py` (seed = 42, mô hình X-learner, γ = 0,5).

**Giả định quan trọng, cần lưu ý khi đọc kết quả:**
- Dữ liệu X5 chỉ có **một** loại tác động (gửi hoặc không gửi SMS) và **không có chi phí**. Cả 3 gói và chi phí của chúng đều là **giả định** của nhóm.
- Ngân sách $B$ = 500 triệu đồng là con số **ví dụ**.

**Ví dụ xuyên suốt: phân khúc S03.** Ở mỗi bước, khung "📌 Ví dụ S03" theo dõi riêng phân khúc này. Mục 8 tóm tắt lại toàn bộ.

---

## 1. `features.py`: tạo đặc trưng khách (Thịnh)

**Đầu vào:** `data/raw/purchases.csv` (lịch sử mua, 45.786.568 dòng theo trang mô tả dữ liệu `fetch_x5` của scikit-uplift), `clients.csv`, `uplift_train.csv`.

**Tính gì:**
- Gộp lịch sử mua theo từng giao dịch, sau đó theo từng khách.
- **Ngày mốc** = thời điểm giao dịch cuối cùng trong dữ liệu.
- **8 đặc trưng mua hàng:** số ngày từ lần mua cuối (`recency_days`), số lần mua, tổng chi tiêu, chi tiêu trung bình mỗi lần, số lần mua trong 30 ngày, điểm thưởng nhận, điểm thưởng dùng, số cửa hàng đã mua.
- **7 đặc trưng hồ sơ:** tuổi (tuổi ngoài khoảng 14–90 thì thay bằng trung vị, có cờ đánh dấu), giới tính (one-hot), số ngày từ khi cấp thẻ, cờ "đã dùng điểm trước ngày mốc". Cờ này được tạo sao cho không làm rò rỉ thông tin sau ngày mốc.

**Đầu ra:** `data/processed/features.parquet`: 400.162 khách × 16 cột.

**Số liệu thật (3 dòng đầu, rút gọn cột):**

| client_id | age | recency_days | n_purchases | total_spend | avg_spend | n_purchases_30d | points_received | n_stores |
|---|---|---|---|---|---|---|---|---|
| 000012768d | 45 | 4 | 4 | 2.803,0 | 700,75 | 2 | 25,7 | 3 |
| 000036f903 | 72 | 1 | 32 | 9.805,0 | 306,41 | 9 | 114,9 | 5 |
| 000048b7a6 | 68 | 6 | 8 | 3.772,0 | 471,50 | 1 | 26,5 | 2 |

---

## 2. `run.py`: ước lượng uplift từng khách (Thịnh)

**Đầu vào:** `features.parquet`, `uplift_train.csv` (200.039 khách). Hai biến chính: `treatment_flg` ($T$, có được gửi SMS hay không) và `target` ($Y$, có mua hay không). Tỷ lệ được gửi là 49,98%, tỷ lệ mua là 61,99%.

**Tính gì:**
- **Uplift (CATE)** của khách $i$: $\tau(x_i) = P(Y=1 \mid T=1, x_i) - P(Y=1 \mid T=0, x_i)$, tức là SMS làm xác suất mua của khách này tăng bao nhiêu.
- So sánh 4 cách xếp hạng khách:
  - **X-learner** và **DR-learner** (thư viện EconML, mô hình nền LightGBM);
  - **Response model** (chỉ dự đoán xác suất mua, không đo tác động);
  - **Xếp ngẫu nhiên** (làm mốc).
- Chia dữ liệu thành 5 fold. Mỗi khách được dự đoán bởi một mô hình **không học trên chính khách đó** (out-of-fold).
- **Hệ số Qini** đo xem mô hình xếp đúng "khách nào nên gửi" tốt đến đâu, so với xếp ngẫu nhiên. Khoảng tin cậy 95% lấy bằng bootstrap 500 lần.

**Đầu ra:**
- `predictions.csv`: uplift từng khách theo cả hai mô hình.
- `results.csv`: Qini và uplift ở top 30%.
- `outputs/figures/qini.png`: đồ thị đường Qini.
- `promethee_matrix.csv`: ma trận để chọn mô hình bằng PROMETHEE.

**Số liệu thật: `predictions.csv` (3 dòng đầu trong 200.039 dòng)**

| client_id | uplift_x | uplift_dr |
|---|---|---|
| 000012768d | 0,01883 | 0,01420 |
| 000036f903 | 0,01543 | 0,01901 |
| 00010925a5 | 0,03210 | 0,02607 |

**Số liệu thật: `results.csv`**

| Mô hình | Qini | KTC 95% | Uplift top 30% | KTC 95% |
|---|---|---|---|---|
| X-learner | **0,00574** | [0,00459; 0,00705] | 5,94% | [5,19%; 6,79%] |
| DR-learner | 0,00533 | [0,00427; 0,00661] | **6,31%** | [5,56%; 7,04%] |
| Response model | −0,00293 | [−0,00420; −0,00186] | 1,65% | [1,09%; 2,13%] |
| Ngẫu nhiên | 0,00064 | [−0,00051; +0,00181] | 4,01% | [3,23%; 4,83%] |
| DR − X | −0,00041 | [−0,00111; +0,00028] | +0,37% | [−0,16%; +0,90%] |

**Kết luận:**
- Response model có Qini âm, tức là còn kém hơn xếp ngẫu nhiên. Điều này cho thấy mô hình dự đoán "ai sẽ mua" **không** trả lời được câu hỏi "ai nên được gửi SMS". Đây là lý do đề tài cần học máy nhân quả.
- Khoảng tin cậy của hiệu số DR − X chứa 0, nên không có bằng chứng DR-learner tốt hơn. Nhóm **chọn X-learner** (`MODEL = "x"` trong `src/config.py`). DR-learner vẫn được chạy lại trong phân tích độ nhạy (mục 7).

---

## 3. `offers.py`: định nghĩa 3 gói ưu đãi (Sinh)

**Đầu vào:** tham số `γ` (mặc định 0,5).

**Tính gì:** hệ số hiệu quả $k$ của mỗi gói, so với gói Chuẩn:

$$k = \left(\frac{\text{chi phí mỗi khách}}{10.000}\right)^{\gamma}$$

Gói Chuẩn ứng với tác động thật trong X5, nên $k = 1$. Với $\gamma < 1$, gói đắt gấp đôi chỉ hiệu quả gấp $2^{\gamma}$ lần (lợi suất giảm dần).

**Đầu ra và số liệu thật: `offers.csv`**

| Gói | Chi phí mỗi khách | γ | k | Ghi chú |
|---|---|---|---|---|
| Nhẹ | 5.000đ | 0,5 | 0,7071 | Giả định |
| Chuẩn | 10.000đ | 0,5 | 1,0000 | Ứng với treatment thật trong X5; chi phí 10.000đ là giả định (X5 gốc tính bằng rúp) |
| Mạnh | 20.000đ | 0,5 | 1,4142 | Giả định |

---

## 4. `alternatives.py`: chia phân khúc và tạo phương án (Sinh)

**Đầu vào:** `features.parquet`, `predictions.csv`, `uplift_train.csv`, `offers.csv`.

**Tính gì:**

1. **Chia 10 phân khúc** bằng KMeans (seed 42). Dữ liệu dùng là 8 đặc trưng mua hàng, lấy $\log(1+x)$ rồi chuẩn hóa. Mình lấy log vì chi tiêu lệch rất mạnh: trung vị khoảng 6.100 nhưng lớn nhất khoảng 504.000. Khi chia cụm **không dùng** $T$ và $Y$. Các phân khúc được đánh số theo chi tiêu tăng dần, nên S01 là nhóm chi tiêu ít nhất.

2. **Với mỗi phân khúc $s$**, tính:
   - $n_s$: số khách.
   - $\bar\tau_s$: uplift trung bình theo X-learner.
   - Tỷ lệ khách có uplift < 0.
   - Sai số chuẩn của hiệu tỷ lệ mua giữa nhóm được gửi và nhóm không được gửi, đo trực tiếp trên dữ liệu:
     $$SE_s = \sqrt{\frac{p_1(1-p_1)}{n_1} + \frac{p_0(1-p_0)}{n_0}}$$

3. **Tạo 30 phương án** (phân khúc $s$, gói $g$) với 4 tiêu chí:

| Tiêu chí | Công thức | Hướng | Ý nghĩa |
|---|---|---|---|
| C1 Hiệu quả | $k_g \cdot \bar\tau_s$ | max | Xác suất mua tăng thêm cho mỗi khách |
| C2 Độ bất định | $2 \times 1{,}96 \times k_g \cdot SE_s$ | min | Độ rộng khoảng tin cậy 95% của C1 |
| C3 Rủi ro | tỷ lệ khách có uplift < 0 | min | Phần khách mà SMS có thể gây tác dụng ngược |
| C4 Chi phí | chi phí mỗi khách của gói | min | Giả định |

   Phương án có C1 ≤ 0 bị loại. Lần chạy này không loại phương án nào, vì cả 10 phân khúc đều có uplift dương.

**Đầu ra:**
- `segments.csv`: 10 phân khúc.
- `alternatives.csv`: 30 phương án.
- `client_segments.csv`: khách nào thuộc phân khúc nào.

**Số liệu thật: `segments.csv` (rút gọn cột)**

| PK | Số khách | Được gửi / Không gửi | Uplift TB (mô hình) | Uplift quan sát $p_1-p_0$ | SE | % uplift < 0 | Trung vị chi tiêu | Trung vị số lần mua |
|---|---|---|---|---|---|---|---|---|
| S01 | 9.868 | 4.893 / 4.975 | 0,0764 | 0,0872 | 0,0090 | 0,04% | 586 | 3 |
| S02 | 20.622 | 10.218 / 10.404 | 0,0336 | 0,0263 | 0,0064 | 2,54% | 2.138 | 4 |
| **S03** | **24.218** | **12.006 / 12.212** | **0,0539** | **0,0508** | **0,0064** | **0,78%** | **2.345** | **11** |
| S04 | 24.435 | 12.289 / 12.146 | 0,0389 | 0,0452 | 0,0064 | 0,78% | 5.839 | 10 |
| S05 | 19.899 | 9.879 / 10.020 | 0,0260 | 0,0254 | 0,0071 | 1,18% | 6.328 | 11 |
| S06 | 17.160 | 8.605 / 8.555 | 0,0205 | 0,0199 | 0,0060 | 1,33% | 6.836 | 22 |
| S07 | 23.247 | 11.660 / 11.587 | 0,0287 | 0,0321 | 0,0052 | 0,19% | 7.263 | 25 |
| S08 | 20.919 | 10.545 / 10.374 | 0,0275 | 0,0247 | 0,0064 | 1,47% | 7.345 | 22 |
| S09 | 19.378 | 9.731 / 9.647 | 0,0106 | 0,0083 | 0,0036 | 3,78% | 15.600 | 50 |
| S10 | 20.293 | 10.155 / 10.138 | 0,0211 | 0,0156 | 0,0060 | 0,80% | 19.362 | 23 |

**Nhận xét:**
- Trong mọi phân khúc, tỷ lệ được gửi và không được gửi đều xấp xỉ 50/50.
- Uplift do mô hình dự đoán gần với uplift quan sát trực tiếp ở cả 10 phân khúc. Đây là một kiểm tra chéo tốt cho phần A.
- S01 (khách ít mua) phản ứng với SMS mạnh nhất. S09 (khách mua rất thường xuyên) phản ứng yếu nhất: họ đằng nào cũng mua.

**Số liệu thật: `alternatives.csv` (4 dòng đầu trong 30 dòng)**

| Phương án | Số khách | k | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|---|
| S01-nhe | 9.868 | 0,7071 | 0,05401 | 0,02506 | 0,00041 | 5.000 |
| S01-chuan | 9.868 | 1,0000 | 0,07638 | 0,03544 | 0,00041 | 10.000 |
| S01-manh | 9.868 | 1,4142 | 0,10801 | 0,05012 | 0,00041 | 20.000 |
| S02-nhe | 20.622 | 0,7071 | 0,02378 | 0,01770 | 0,02536 | 5.000 |

> 📌 **Ví dụ S03.** Phân khúc có 24.218 khách, uplift trung bình $\bar\tau = 0{,}05387$, $SE = 0{,}00641$, và 0,78% khách có uplift âm. Ba phương án của S03:
>
> | Phương án | k | C1 = k·0,05387 | C2 = 3,92·k·0,00641 | C3 | C4 |
> |---|---|---|---|---|---|
> | S03-nhe | 0,7071 | 0,0381 | 0,0178 | 0,0078 | 5.000 |
> | S03-chuan | 1,0000 | 0,0539 | 0,0251 | 0,0078 | 10.000 |
> | S03-manh | 1,4142 | 0,0762 | 0,0355 | 0,0078 | 20.000 |
>
> Cách đọc: gói Chuẩn dự kiến làm khoảng 5,4% khách S03 mua thêm, còn gói Nhẹ làm khoảng 3,8%. Gói càng lớn thì hiệu quả cao hơn nhưng đắt hơn và bất định hơn. C3 giống nhau ở cả ba gói, vì cùng một nhóm khách.

---

## 5. `promethee.py` + `select_offer.py`: PROMETHEE chọn gói cho mỗi phân khúc (Sinh)

### 5.1 Thư viện `promethee.py`

Đây là thư viện PROMETHEE I, II, III do nhóm **tự cài đặt** bằng numpy. Thư viện không gắn với bài toán ưu đãi: giao diện web sau này sẽ gọi hàm `chay_promethee(X, huong, w, ham, alpha)`. Thư viện được kiểm thử bằng ví dụ tính tay 4 phương án × 3 tiêu chí (20/20 test qua, file `tests/test_promethee.py`).

Công thức theo Brans & Mareschal (promethee.pdf, tr. 170–175):

- **Hàm ưu tiên.** Với độ chênh $d_j(a,b)$ trên tiêu chí $j$ (đảo dấu nếu tiêu chí cần nhỏ), mức ưu tiên là $P_j(a,b) = F_j(d_j) \in [0,1]$. Có 6 dạng hàm theo Table 5.3.
- **Chỉ số ưu tiên gộp:** $\pi(a,b) = \sum_j w_j P_j(a,b)$.
- **Các luồng:**
  $$\phi^+(a) = \frac{1}{n-1}\sum_{x}\pi(a,x), \qquad \phi^-(a) = \frac{1}{n-1}\sum_{x}\pi(x,a), \qquad \phi(a) = \phi^+(a) - \phi^-(a)$$
- **PROMETHEE I** (xếp hạng một phần): $a$ hơn $b$ khi cả $\phi^+$ lẫn $\phi^-$ cùng cho thấy $a$ tốt hơn. Nếu hai luồng mâu thuẫn nhau thì $a$ và $b$ **không so sánh được** (R).
- **PROMETHEE II** (xếp hạng toàn phần): xếp theo $\phi$ giảm dần.
- **PROMETHEE III** (xếp hạng theo khoảng): mỗi phương án là một khoảng $[\phi - \alpha\sigma,\ \phi + \alpha\sigma]$, trong đó
  $$\sigma(a) = \sqrt{\frac{1}{n-1}\sum_{b\neq a}\big[\pi(a,b)-\pi(b,a)-\phi(a)\big]^2}$$
  $a$ hơn $b$ khi cận dưới của $a$ lớn hơn cận trên của $b$. Hai khoảng chồng nhau thì coi là **ngang nhau**.
  ⚠️ Chương PROMETHEE trong bộ tài liệu không trình bày phần III (tr. 168). Công thức này cần đối chiếu với bài gốc Brans, Mareschal & Vincke (1984). Code có sẵn một cách tính thay thế (`kieu_sigma="n"`).
- **Profile** $\phi_j(a)$ là luồng ròng khi chỉ xét riêng tiêu chí $j$. Ta có $\phi(a) = \sum_j w_j \phi_j(a)$, nên profile giải thích được *vì sao* một phương án xếp cao.

### 5.2 `select_offer.py`: áp dụng vào 30 phương án

**Đầu vào:** `alternatives.csv`; trọng số mặc định $w$ = (0,4; 0,2; 0,2; 0,2); $\alpha$ = 0,15.

**Hàm ưu tiên và ngưỡng** (tính từ dữ liệu; số trong ngoặc là giá trị thật):

| Tiêu chí | Hàm | Ngưỡng |
|---|---|---|
| C1 | Linear (sách gọi "V-shape with indifference") | $q$ = trung bình của $k \cdot SE$ (0,00651); $p$ = độ lệch chuẩn của C1 (0,02178) |
| C2 | V-shape | $p$ = độ lệch chuẩn của C2 (0,00896) |
| C3 | V-shape | $p$ = độ lệch chuẩn của C3 (0,01065) |
| C4 | V-shape | $p$ = độ lệch chuẩn của C4 (6.236đ) |

Ý nghĩa của $q$ ở C1: nếu hai phương án chênh nhau về hiệu quả ít hơn sai số ước lượng (khoảng 0,0065), thì coi như bằng nhau.

**Quy tắc chọn gói cho mỗi phân khúc:**
1. Lấy gói có $\phi$ cao nhất trong phân khúc.
2. Gom thêm các gói cùng phân khúc có khoảng PROMETHEE III chồng với khoảng của gói đó, tức là ngang nhau về mặt thống kê.
3. Trong nhóm này, chọn gói **rẻ nhất**.

**Đầu ra:**
- `ranking.csv`: 30 dòng.
- `profile.csv`: 30 dòng.
- `promethee1_relations.csv`: 435 cặp. Trong đó 336 cặp có quan hệ P và 99 cặp không so sánh được (R).

**Số liệu thật: `ranking.csv` (5 phương án hạng cao nhất)**

| Hạng II | Phương án | C1 | C2 | C3 | C4 | φ⁺ | φ⁻ | φ | Khoảng III [x, y] | Được chọn |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | S01-nhe | 0,0540 | 0,0251 | 0,0004 | 5.000 | 0,6271 | 0,1114 | +0,5157 | [0,4769; 0,5546] | ✅ |
| 2 | S01-chuan | 0,0764 | 0,0354 | 0,0004 | 10.000 | 0,6007 | 0,2144 | +0,3863 | [0,3507; 0,4219] | |
| 3 | **S03-nhe** | 0,0381 | 0,0178 | 0,0078 | 5.000 | 0,4641 | 0,1090 | +0,3550 | [0,3149; 0,3952] | ✅ |
| 4 | **S03-chuan** | 0,0539 | 0,0251 | 0,0078 | 10.000 | 0,4952 | 0,1931 | +0,3021 | [0,2541; 0,3502] | |
| 5 | S07-nhe | 0,0203 | 0,0144 | 0,0019 | 5.000 | 0,4207 | 0,1702 | +0,2505 | [0,2192; 0,2818] | ✅ |

**Kết quả chọn gói:** cả 10 phân khúc đều chọn **gói Nhẹ**. Lý do được giải thích ở mục 9.

> 📌 **Ví dụ S03: PROMETHEE so sánh và chọn gói như thế nào**
>
> **(1) So sánh một cặp: S03-nhe với S03-chuan.**
> - Nhẹ hơn Chuẩn ở C2: độ chênh $d$ = 0,0251 − 0,0178 = 0,0074, nên $P_2$ = 0,0074 / 0,00896 = **0,821**.
> - Nhẹ hơn Chuẩn ở C4: $d$ = 5.000, nên $P_4$ = 5.000 / 6.236 = **0,802**.
> - Kết quả: $\pi(\text{nhe},\text{chuan}) = 0{,}2 \times 0{,}821 + 0{,}2 \times 0{,}802 = $ **0,3245**.
> - Theo chiều ngược lại, Chuẩn hơn Nhẹ ở C1: $d$ = 0,0158, nên $P_1 = (0{,}0158 - 0{,}0065)/(0{,}0218 - 0{,}0065) = $ 0,607, và $\pi(\text{chuan},\text{nhe}) = 0{,}4 \times 0{,}607 = $ **0,2428**.
>
> **(2) Các luồng**, tính trên 29 phương án còn lại:
>
> | Phương án | φ⁺ | φ⁻ | φ | Hạng II (trên 30) | Khoảng III [x, y] |
> |---|---|---|---|---|---|
> | S03-nhe | 0,4641 | 0,1090 | **+0,3550** | 3 | [0,3149; 0,3952] |
> | S03-chuan | 0,4952 | 0,1931 | +0,3021 | 4 | [0,2541; 0,3502] |
> | S03-manh | 0,4557 | 0,3232 | +0,1325 | 10 | [0,0972; 0,1678] |
>
> **(3) Profile: vì sao gói Nhẹ có φ cao nhất?**
>
> | Phương án | φ C1 | φ C2 | φ C3 | φ C4 | φ = Σ w·φⱼ |
> |---|---|---|---|---|---|
> | S03-nhe | 0,193 | **0,526** | 0,242 | **0,621** | 0,355 |
> | S03-chuan | **0,612** | −0,024 | 0,242 | 0,068 | 0,302 |
> | S03-manh | **0,895** | −0,680 | 0,242 | −0,690 | 0,133 |
>
> Gói Mạnh tốt nhất về hiệu quả (C1) nhưng bị kéo xuống mạnh ở C2 và C4. Gói Nhẹ yếu ở C1 nhưng rất tốt ở C2 và C4. Có thể kiểm tra: 0,4·0,193 + 0,2·0,526 + 0,2·0,242 + 0,2·0,621 = 0,355.
>
> **(4) Ba cách xếp hạng cho ba kết luận khác nhau về cặp Nhẹ với Chuẩn:**
> - **PROMETHEE II:** Nhẹ > Chuẩn > Mạnh.
> - **PROMETHEE I:** Nhẹ **R** Chuẩn (không so sánh được). Chuẩn có φ⁺ cao hơn (0,4952 so với 0,4641), nhưng Nhẹ có φ⁻ thấp hơn (0,1090 so với 0,1931). Hai luồng mâu thuẫn nhau. Cả Nhẹ và Chuẩn đều hơn Mạnh.
> - **PROMETHEE III:** khoảng của Nhẹ [0,3149; 0,3952] **chồng** với khoảng của Chuẩn [0,2541; 0,3502], nên hai gói ngang nhau. Khoảng của Mạnh [0,0972; 0,1678] nằm hẳn bên dưới.
>
> **(5) Chọn gói:** nhóm ngang nhau là {Nhẹ, Chuẩn}. Gói rẻ nhất trong nhóm là **Nhẹ (5.000đ)**, nên S03 được gửi **gói Nhẹ**.

---

## 6. `allocate.py`: chia ngân sách (Sinh)

**Đầu vào:** `ranking.csv` (gói đã chọn cho mỗi phân khúc); ngân sách $B$ = 500.000.000đ (ví dụ).

**Tính gì:** bài toán quy hoạch 0/1, giải bằng `scipy.optimize.milp`. Đặt $x_s = 1$ nếu gửi gói đã chọn cho cả phân khúc $s$:

$$\max \sum_s C1_s \cdot n_s \cdot x_s \quad \text{với}\quad \sum_s C4_s \cdot n_s \cdot x_s \le B,\quad x_s \in \{0,1\}$$

Hàm mục tiêu là tổng số lượt mua tăng thêm dự kiến. Ràng buộc là tổng chi phí không vượt ngân sách. Nhóm đã kiểm tra lời giải của `milp` bằng cách duyệt hết $2^{10}$ = 1.024 tổ hợp, ở 5 mức ngân sách khác nhau; mọi kết quả đều khớp.

**Đầu ra và số liệu thật: `allocation.csv`**

| PK | Gói | Số khách | Tổng chi phí | Lượt mua tăng dự kiến | Lượt mua / 1 triệu đ | Hạng II | Gửi? |
|---|---|---|---|---|---|---|---|
| S01 | Nhẹ | 9.868 | 49,34 tr | 532,9 | 10,80 | 1 | ✅ |
| S02 | Nhẹ | 20.622 | 103,11 tr | 490,4 | 4,76 | 17 | ✅ |
| **S03** | **Nhẹ** | **24.218** | **121,09 tr** | **922,5** | **7,62** | **3** | ✅ |
| S04 | Nhẹ | 24.435 | 122,18 tr | 672,8 | 5,51 | 7 | ✅ |
| S05 | Nhẹ | 19.899 | 99,50 tr | 366,0 | 3,68 | 15 | ✅ |
| S06 | Nhẹ | 17.160 | 85,80 tr | 249,0 | 2,90 | 16 | — |
| S07 | Nhẹ | 23.247 | 116,24 tr | 472,0 | 4,06 | 5 | — |
| S08 | Nhẹ | 20.919 | 104,60 tr | 406,9 | 3,89 | 14 | — |
| S09 | Nhẹ | 19.378 | 96,89 tr | 145,1 | 1,50 | 23 | — |
| S10 | Nhẹ | 20.293 | 101,47 tr | 302,4 | 2,98 | 11 | — |

**Tổng kết:**
- Gửi cho **5/10 phân khúc**, tổng cộng **99.042 khách**.
- **Đã dùng 495,21 triệu đồng (99,04% ngân sách)**, còn dư 4,79 triệu.
- **Dự kiến tăng thêm khoảng 2.985 lượt mua.**

**Vì sao S05 được gửi còn S07 thì không, dù S07 hiệu quả trên mỗi đồng cao hơn?** Sau khi chọn bốn phân khúc hiệu quả nhất (S01, S03, S04, S02, tốn 395,7 triệu), ngân sách còn 104,3 triệu:
- S07 cần 116,2 triệu và S08 cần 104,6 triệu, nên cả hai đều không vừa.
- S05 cần 99,5 triệu, vừa với phần còn lại.

Bài toán 0/1 chọn tổ hợp tốt nhất *trong giới hạn ngân sách*, chứ không đơn thuần lấy theo thứ tự hiệu quả.

> 📌 **Ví dụ S03.** Gói Nhẹ cho 24.218 khách tốn 121,09 triệu và dự kiến tăng 922,5 lượt mua. Đây là phân khúc đóng góp nhiều lượt mua nhất. S03 đứng thứ hai về hiệu quả trên mỗi đồng (7,62 lượt / 1 triệu đ), nên **được cấp ngân sách**.

---

## 7. `sensitivity.py`: phân tích độ nhạy (Sinh)

**Đầu vào:** chạy lại toàn bộ mục 4–6, mỗi lần đổi **một** tham số so với kịch bản mặc định (X-learner, γ = 0,5, α = 0,15, B = 500 triệu). Cách chia phân khúc được kiểm tra là giống hệt nhau ở mọi kịch bản.

**Đầu ra:** `sensitivity.csv` (mỗi cặp kịch bản × phân khúc một dòng), `sensitivity_summary.csv`.

**Số liệu thật: `sensitivity_summary.csv`**

| Kịch bản | Số PK đổi gói | Gói được chọn | Số PK đổi quyết định gửi | PK được gửi | Chi phí đã dùng | Lượt mua tăng dự kiến |
|---|---|---|---|---|---|---|
| γ = 0,3 | 0 | Nhẹ × 10 | 0 | S01–S05 | 495,21 tr | 3.428,6 |
| **γ = 0,5 (mặc định)** | — | Nhẹ × 10 | — | S01–S05 | 495,21 tr | **2.984,7** |
| γ = 0,7 | 0 | Nhẹ × 10 | 0 | S01–S05 | 495,21 tr | 2.598,4 |
| α = 0,3 | 0 | Nhẹ × 10 | 0 | S01–S05 | 495,21 tr | 2.984,7 |
| α = 0,5 | 0 | Nhẹ × 10 | 0 | S01–S05 | 495,21 tr | 2.984,7 |
| DR-learner thay X-learner | 0 | Nhẹ × 10 | 0 | S01–S05 | 495,21 tr | 2.956,3 |
| Cách tính σ thứ hai (`kieu_sigma = n`) | 0 | Nhẹ × 10 | 0 | S01–S05 | 495,21 tr | 2.984,7 |

> 📌 **Ví dụ S03 qua các kịch bản.** Gói được chọn luôn là Nhẹ và S03 luôn được gửi. Hai thứ thay đổi là nhóm gói "ngang nhau" ở PROMETHEE III và số lượt mua dự kiến:
>
> | Kịch bản | Nhóm ngang nhau (PROMETHEE III) | Lượt mua tăng dự kiến của S03 |
> |---|---|---|
> | γ = 0,3 | Nhẹ | 1.059,7 |
> | γ = 0,5 (mặc định) | Nhẹ, Chuẩn | 922,5 |
> | γ = 0,7 | Nhẹ, Chuẩn | 803,1 |
> | α = 0,5 | Nhẹ, Chuẩn, Mạnh | 922,5 |
> | DR-learner | Nhẹ, Chuẩn | 900,5 |

**Cách đọc:**
- **γ** chỉ làm đổi *quy mô* hiệu quả dự kiến (từ 2.598 đến 3.429 lượt mua), không đổi lựa chọn.
- **α** càng lớn thì các khoảng càng rộng, nên nhiều gói trở thành "ngang nhau" hơn. Với α = 0,5, ở 6/10 phân khúc cả ba gói ngang nhau. Nhưng gói Nhẹ vừa có φ cao nhất vừa rẻ nhất, nên vẫn được chọn.
- **DR-learner** cho uplift trung bình theo phân khúc gần với X-learner (chênh không quá 0,0013). Tỷ lệ khách có uplift âm theo DR cao hơn, nhưng C3 giống nhau ở cả ba gói trong cùng phân khúc, nên không làm đổi lựa chọn.

---

## 8. Tóm tắt ví dụ xuyên suốt: phân khúc S03

| Bước | Kết quả cho S03 |
|---|---|
| Đặc điểm | 24.218 khách; chi tiêu thấp (trung vị 2.345), mua khá đều (trung vị 11 lần) |
| Uplift (X-learner) | Trung bình 0,0539, gần với uplift quan sát 0,0508; SE = 0,0064; 0,78% khách có uplift âm |
| 3 phương án | Nhẹ (C1 0,0381; C2 0,0178; C4 5.000) · Chuẩn (0,0539; 0,0251; 10.000) · Mạnh (0,0762; 0,0355; 20.000); C3 = 0,0078 cho cả ba |
| PROMETHEE II | φ: Nhẹ +0,355 (hạng 3/30) > Chuẩn +0,302 (hạng 4) > Mạnh +0,133 (hạng 10) |
| PROMETHEE I | Nhẹ R Chuẩn (không so sánh được); cả hai đều hơn Mạnh |
| PROMETHEE III (α = 0,15) | Nhẹ [0,315; 0,395] chồng với Chuẩn [0,254; 0,350], nên hai gói ngang nhau; Mạnh [0,097; 0,168] thấp hơn |
| Gói được chọn | **Nhẹ**: rẻ nhất trong nhóm ngang nhau {Nhẹ, Chuẩn} |
| Ngân sách | **Được cấp**: 121,09 triệu, dự kiến tăng 922,5 lượt mua (nhiều nhất trong 10 phân khúc) |
| Độ nhạy | Không đổi gói, không đổi quyết định gửi ở cả 7 kịch bản |

---

## 9. Hạn chế và vấn đề nhóm đang xem xét

1. **Các gói và chi phí đều là giả định.** Dữ liệu X5 chỉ có một loại SMS và không có chi phí. Cần dữ liệu có nhiều loại ưu đãi thật để kiểm chứng phần chọn gói.
2. **Vì sao gói Nhẹ luôn được chọn.** Trong cùng một phân khúc, gói lớn hơn chỉ tốt hơn ở C1 (trọng số 0,4). Nó tệ hơn ở cả C2 và C4 (tổng trọng số 0,4), vì C2 = 3,92·k·SE tăng theo $k$ giống hệt C1. Gói lớn vì vậy bị "phạt hai lần". Do đó kết quả không nhạy theo γ và α. Hướng đang cân nhắc: tính C2 không nhân với $k$, hoặc thử các bộ trọng số khác.
3. **Bước chia ngân sách chỉ dùng C1 và C4**, chưa dùng độ bất định, rủi ro hay φ của PROMETHEE. Ví dụ S07 xếp hạng 5 nhưng không được gửi, còn S02 hạng 17 lại được gửi. Một hướng thay thế là PROMETHEE V: tối đa tổng φ dưới ràng buộc ngân sách (promethee.pdf, tr. 182–183).
4. **Mỗi phân khúc chỉ được gửi cả hoặc không gửi.** Khi ngân sách nhỏ sẽ dư nhiều; ví dụ B = 100 triệu chỉ dùng được 49,3%.
5. **Công thức PROMETHEE III chưa đối chiếu với bài gốc.** Hai cách tính σ đang có trong code cho cùng kết quả trên dữ liệu hiện tại.

---

## Phụ lục: lệnh chạy lại toàn bộ (từ gốc repo)

```
python -m src.data_driven.features        # cần data/raw/purchases.csv
python -m src.data_driven.run             # khoảng 2,5 phút
python -m src.model_driven.offers
python -m src.model_driven.alternatives   # khoảng 15 giây
python -m src.model_driven.select_offer
python -m src.model_driven.allocate --B 500000000
python -m src.model_driven.sensitivity    # khoảng 1 phút
python -m pytest tests -v                 # 20 test
```
