# PROMETHEE: tổng hợp ghi chú nhóm

> Tổng hợp ngày 11/12/2026 từ ghi chú tuần 1 trong `notes/raw/md/`, đã đối chiếu với `references/`.
> Các file nguồn được viết tắt như sau:
> - **[Sinh]** = `Report_Week1_Sinh` (tr. = trang PDF của ghi chú)
> - **[W1]** = `bao cao week1` (không ghi tên tác giả)
> - **[KLC]** = `Phần kết luận chung_ Hybrid-DSS, Kiến trúc Web_Sinh_Thịnh`
> - **PROMETHEE** = `references/pdf/promethee.pdf` (Brans & Mareschal, chương 5, tr. in 163–195)
>
> Ký hiệu dùng trong file: ✅ khớp tài liệu · ⚠️ **sai/lệch** · ➕ **thiếu** · ❓ **chưa có nguồn trong bộ tài liệu** · 💡 đề xuất/suy luận của Claude.

---

## 1. Ý tưởng chung

*Lấy từ tài liệu.* PROMETHEE thuộc họ **outranking**: so sánh từng cặp phương án trên từng tiêu chí, chứ không quy mỗi phương án về một utility tuyệt đối (PROMETHEE, tr. 166, 169). Ngoài bảng đánh giá, phương pháp chỉ cần thêm hai loại thông tin (PROMETHEE, tr. 168):
- **Giữa các tiêu chí:** trọng số $w_j \ge 0$. Phần mềm cho nhập số tùy ý rồi tự chuẩn hóa sao cho $\sum_j w_j = 1$.
- **Trong từng tiêu chí:** một preference function $P_j$ kèm các ngưỡng.

PROMETHEE I và II do J.P. Brans đề xuất lần đầu năm 1982. PROMETHEE III ("ranking based on intervals") và IV ("continuous case") ra đời sau vài năm. GAIA có từ 1988; PROMETHEE V (ràng buộc) và VI ("human brain") được giới thiệu vào 1992 và 1994 (PROMETHEE, tr. 164).

**Lý do chọn PROMETHEE.** Ghi chú của nhóm nêu 4 lý do (Sinh, tr. 5):
1. Ngưỡng có đơn vị thật.
2. Có cả PROMETHEE I lẫn II.
3. Có sẵn GAIA và phân tích độ nhạy.
4. PROMETHEE V xử lý được ràng buộc ngân sách.

➕ **Thiếu:** ghi chú chưa dựa vào **7 requisite** mà Brans & Mareschal đặt ra cho một phương pháp MCDA tốt (PROMETHEE, tr. 166–167). Đây là căn cứ học thuật mạnh nhất để biện luận việc chọn PROMETHEE. Các requisite khớp trực tiếp với lý do của nhóm:
- Requisite 2: loại bỏ hiệu ứng thang đo.
- Requisite 4–5: không có "black box", không có tham số kỹ thuật vô nghĩa với người ra quyết định. Khớp với lý do 1.
- Requisite 6: cho thấy tính xung đột giữa các tiêu chí. Khớp với GAIA.
- Requisite 7: có công cụ phân tích độ nhạy cho trọng số. Khớp với lý do 3.

❓ Bảng so sánh ELECTRE và PROMETHEE (Sinh, tr. 4) **không có nguồn trong bộ tài liệu**. Chương PROMETHEE chỉ nhắc rằng B. Roy đề xuất outranking (tr. 166). 💡 Việc xếp TOPSIS vào "trường phái hàm giá trị" còn gây tranh cãi, vì TOPSIS thường được xếp vào nhóm phương pháp dựa trên khoảng cách đến điểm lý tưởng. Nên thêm nguồn trước khi đưa vào báo cáo.

---

## 2. Preference function (generalised criterion)

*Lấy từ tài liệu* (PROMETHEE, tr. 169–171). Với tiêu chí cần tối đa, độ chênh và mức ưu tiên được định nghĩa:

$$d_j(a,b) = g_j(a) - g_j(b), \qquad P_j(a,b) = F_j[d_j(a,b)] \in [0,1],$$

trong đó $P_j = 0$ khi $d_j \le 0$. Với tiêu chí cần tối thiểu thì đổi dấu độ chênh. Cặp $\{g_j, P_j\}$ được gọi là **generalised criterion**.

Ý nghĩa các ngưỡng (PROMETHEE, tr. 171):
- $q$ (**indifference threshold**) là độ chênh lớn nhất vẫn coi là không đáng kể.
- $p$ (**strict preference threshold**) là độ chênh nhỏ nhất đủ để ưu tiên hoàn toàn.
- $s$ là điểm uốn của hàm Gaussian. Tác giả khuyên chọn $q$, $p$ trước rồi đặt $s$ ở giữa hai giá trị đó.

**Bảng 5.3** (PROMETHEE, tr. 170). Cột "Khi nào dùng" lấy từ ghi chú của nhóm (Sinh, tr. 5); đây là đề xuất của nhóm, không phải của tài liệu.

| Loại | Tên trong sách | $P(d)$ khi $d>0$ | Tham số | Khi nào dùng (nhóm đề xuất) |
|---|---|---|---|---|
| 1 | Usual | $1$ | — | Tiêu chí định tính hoặc chỉ có ít mức |
| 2 | U-shape | $0$ nếu $d\le q$; $1$ nếu $d>q$ | $q$ | Chỉ quan tâm khi chênh lệch vượt một mức |
| 3 | V-shape | $d/p$ nếu $d\le p$; $1$ nếu $d>p$ | $p$ | Mọi chênh lệch đều có ý nghĩa (chi phí) |
| 4 | Level | $0$ nếu $d\le q$; $\tfrac12$ nếu $q<d\le p$; $1$ nếu $d>p$ | $q,p$ | Thang điểm rời rạc |
| 5 | V-shape with indifference | $0$ nếu $d\le q$; $\frac{d-q}{p-q}$ nếu $q<d\le p$; $1$ nếu $d>p$ | $q,p$ | Giá trị ước lượng có sai số (uplift) |
| 6 | Gaussian | $1-e^{-d^2/(2s^2)}$ | $s$ | Muốn mức ưu tiên tăng mượt |

✅ Cả 6 công thức trong ghi chú (Sinh, tr. 5) đều khớp với Bảng 5.3.
⚠️ Lỗi nhỏ về tên gọi: ghi chú gọi loại 5 là "Linear", còn sách gọi là **"V-shape with indifference criterion"** (tr. 170). 💡 "Linear" là tên dùng trong phần mềm Visual PROMETHEE. Khi viết báo cáo nên ghi tên theo sách, kèm tên phần mềm trong ngoặc.

---

## 3. Aggregated preference index và outranking flows

*Lấy từ tài liệu* (PROMETHEE, tr. 171–175). Với $n$ phương án và $k$ tiêu chí:

$$\pi(a,b) = \sum_{j=1}^{k} w_j P_j(a,b), \qquad 0 \le \pi(a,b) + \pi(b,a) \le 1$$

$$\phi^+(a) = \frac{1}{n-1}\sum_{x\in A}\pi(a,x), \qquad \phi^-(a) = \frac{1}{n-1}\sum_{x\in A}\pi(x,a), \qquad \phi(a) = \phi^+(a) - \phi^-(a)$$

- $\phi^+$ là "power" của phương án, càng lớn càng tốt. $\phi^-$ là "weakness", càng nhỏ càng tốt (tr. 173).
- Hai tính chất của net flow: $-1 \le \phi(a) \le 1$ và $\sum_{x\in A}\phi(x) = 0$ (tr. 174, công thức 5.18).
- **Profile** của phương án (tr. 175, công thức 5.20–5.21):

$$\phi_j(a) = \frac{1}{n-1}\sum_{x\in A}\left[P_j(a,x) - P_j(x,a)\right], \qquad \phi(a) = \sum_j w_j\,\phi_j(a)$$

✅ Các công thức trong ghi chú (Sinh, tr. 6) khớp với tài liệu.

---

## 4. PROMETHEE I, II, III

### PROMETHEE I: partial ranking
*Lấy từ tài liệu* (PROMETHEE, tr. 173, công thức 5.15). PROMETHEE I là giao của hai thứ tự do $\phi^+$ và $\phi^-$ tạo ra:
- $a P^I b$ khi $\phi^+(a)\ge\phi^+(b)$ và $\phi^-(a)\le\phi^-(b)$, trong đó có ít nhất một bất đẳng thức chặt.
- $a I^I b$ khi $\phi^+(a)=\phi^+(b)$ và $\phi^-(a)=\phi^-(b)$.
- $a R^I b$ (incomparable) khi hai luồng cho kết luận ngược nhau.

Sách gọi PROMETHEE I là thứ tự "prudent" (thận trọng): trong trường hợp R, phương pháp không phân xử mà để người ra quyết định tự chịu trách nhiệm (tr. 174). ✅ Khớp với ghi chú (Sinh, tr. 6).

### PROMETHEE II: complete ranking
*Lấy từ tài liệu* (PROMETHEE, tr. 174). $a P^{II} b \iff \phi(a)>\phi(b)$ và $a I^{II} b \iff \phi(a)=\phi(b)$. Với PROMETHEE II mọi cặp đều so sánh được, nhưng kết quả "more disputable" vì phép trừ làm mất thông tin. Tác giả **khuyên luôn xem cả I và II** (tr. 174). ✅ Khớp với ghi chú (Sinh, tr. 6).

### PROMETHEE III: interval order
⚠️ **Không có trong chương tài liệu.** Tr. 168 ghi rõ *"The PROMETHEE III and IV extensions are not discussed here"* và dẫn sang tài liệu [17]: Brans, Mareschal & Vincke (1984). Ngoài câu "ranking based on intervals" ở tr. 164, bộ tài liệu không có định nghĩa nào khác cho PROMETHEE III.

Ghi chú của nhóm (Sinh, tr. 6) dùng khoảng $[\phi - \alpha\sigma,\ \phi + \alpha\sigma]$ và ghi là "lấy theo bài gốc 1984". Cách viết này có ba vấn đề:
- ❓ Nhóm **chưa có bài 1984 trong `references/`**, nên chưa kiểm chứng được công thức.
- ➕ Ghi chú chưa định nghĩa $\sigma$, cũng không nói tâm của khoảng là $\phi$ hay một đại lượng khác.
- ❓ Câu "α thường khoảng 0,15" không có nguồn.

💡 *Claude nhớ lại, **cần đối chiếu bài gốc trước khi dùng**:* trong định nghĩa thường gặp, khoảng được tính quanh trung bình của các hiệu $\pi(a,b)-\pi(b,a)$:

$$\bar\phi(a) = \frac1n\sum_{b\in A}\left[\pi(a,b)-\pi(b,a)\right], \qquad \sigma_a^2 = \frac1n\sum_{b\in A}\left[\pi(a,b)-\pi(b,a)-\bar\phi(a)\right]^2$$

$$x_a = \bar\phi(a) - \alpha\sigma_a, \quad y_a = \bar\phi(a) + \alpha\sigma_a; \qquad a P^{III} b \iff x_a > y_b; \qquad a I^{III} b \iff x_a \le y_b \text{ và } x_b \le y_a$$

Như vậy $\sigma_a$ tính riêng cho từng phương án. Tâm khoảng là $\bar\phi(a)$, bằng $\frac{n-1}{n}\phi(a)$, chứ không đúng bằng $\phi(a)$.

---

## 5. GAIA, decision stick, PROMETHEE VI

*Lấy từ tài liệu* (PROMETHEE, tr. 175–182):
- Ma trận profile $M$ (kích thước $n\times k$) **không phụ thuộc trọng số** (tr. 175).
- GAIA plane là mặt phẳng PCA, xác định bởi hai eigenvector lớn nhất của ma trận hiệp phương sai của $M$ (tr. 176).
- $\delta$ là tỷ lệ thông tin giữ lại sau phép chiếu. Trong hầu hết ứng dụng của tác giả, $\delta > 60\%$, và nhiều trường hợp $> 80\%$ (tr. 177).
- Sáu tính chất đọc biểu đồ P1–P6 (tr. 178): trục tiêu chí càng dài thì tiêu chí càng phân biệt rõ; hai trục cùng hướng là hai tiêu chí giống nhau; hai trục ngược hướng là hai tiêu chí xung đột; hai trục vuông góc là hai tiêu chí độc lập; v.v.
- Vector trọng số chiếu xuống mặt phẳng tạo thành **decision stick** $\pi$. Phương án nằm xa theo hướng $\pi$ là phương án tốt. Khi đổi trọng số, vị trí của phương án và tiêu chí giữ nguyên, chỉ có stick di chuyển. Tác giả gọi việc này là "piloting the decision stick" (tr. 179–180).
- **PROMETHEE VI** ("Human Brain"): người ra quyết định nhập *khoảng* trọng số thay vì một giá trị cố định. Nếu vùng HB không chứa gốc tọa độ thì bài toán "soft" (dễ quyết định). Nếu HB chứa gốc thì bài toán "hard" (tr. 181–182).

✅ Phần mô tả GAIA trong ghi chú (Sinh, tr. 6) khớp với tài liệu.
⚠️ Ghi chú đề xuất "cảnh báo khi δ dưới khoảng 60%" (Sinh, tr. 12). Sách **không đặt ngưỡng** này; sách chỉ nói thực tế thường gặp $\delta > 60\%$ (tr. 177). Có thể giữ làm ngưỡng cảnh báo, nhưng phải ghi là đề xuất của nhóm.
❓ "Walking weights" và "bảng khoảng ổn định trọng số" (Sinh, tr. 12) **không có trong chương**. 💡 Đây là tính năng của phần mềm Visual PROMETHEE. Công cụ phân tích độ nhạy có nguồn trong chương là decision stick và PROMETHEE VI.
➕ **Thiếu:** ghi chú chưa nhắc đến PROMETHEE VI. 💡 PROMETHEE VI rất hợp với các mẫu trọng số "Tăng trưởng / Tiết kiệm / Thận trọng" của nhóm: nhà quản lý nhập khoảng trọng số, hệ thống cho biết bài toán "soft" hay "hard".

---

## 6. PROMETHEE V: chọn tập phương án dưới ràng buộc

*Lấy từ tài liệu* (PROMETHEE, tr. 182–183). Gồm hai bước:
1. Chạy PROMETHEE II, chưa xét ràng buộc, để có $\phi(a_i)$.
2. Giải bài toán quy hoạch 0–1:

$$\max \sum_{i=1}^{n}\phi(a_i)\,x_i \quad \text{s.t.}\quad \sum_{i=1}^{n}\lambda_{p,i}\,x_i \sim \beta_p\ \ (p=1..P), \qquad x_i\in\{0,1\}$$

Trong đó $\sim$ là $=$, $\ge$ hoặc $\le$. Ràng buộc có thể là cardinality, budget, return, marketing…, áp dụng cho toàn bộ phương án hoặc cho từng cluster (tr. 183).

**Áp dụng vào đề tài** (Sinh, tr. 10). Gọi $x_{s,o}=1$ nếu phân khúc $s$ nhận ưu đãi $o$, và $B$ là ngân sách:

$$\max\sum_{s,o}\phi(s,o)\,x_{s,o}\quad\text{s.t.}\quad \sum_{s,o}C_4(s,o)\,x_{s,o}\le B,\qquad \sum_o x_{s,o}\le 1\ \ \forall s$$

✅ Công thức đúng dạng (5.25–5.27). Ràng buộc "mỗi phân khúc nhận tối đa 1 ưu đãi" chính là ràng buộc theo cluster mà sách cho phép (tr. 183).

💡 **Một điểm cần lưu ý (suy luận của Claude, chưa có trong ghi chú):** vì $\sum\phi = 0$, khoảng một nửa số phương án luôn có $\phi<0$. Hàm mục tiêu sẽ **không bao giờ chọn** các phương án này, dù ngân sách còn thừa, vì chọn chúng làm giảm tổng. Trong khi đó $\phi<0$ chỉ có nghĩa là *kém hơn mức trung bình của tập phương án*, không có nghĩa là ưu đãi gây hại. Một số cách xử lý cần bàn:
- So sánh với phương án "Không tặng" của chính phân khúc đó: chỉ chọn $(s,o)$ khi $\phi(s,o) > \phi(s,\text{không tặng})$.
- Thêm ràng buộc dạng "$\ge$", ví dụ phải tiêu ít nhất 80% ngân sách.

Xem câu hỏi Q4 trong [cau-hoi-mo.md](cau-hoi-mo.md).

💡 So với Albert-Goldenberg (tr. 2–3): bài báo giải MCKP **online, theo từng khách** và tối đa uplift. Ghi chú của nhóm giải **offline, theo từng phân khúc** và tối đa $\phi$. Bài báo còn xét trường hợp chi phí âm, tức promotion có thể làm *tăng* doanh thu ròng (tr. 1–2); cách đặt tiêu chí chi phí của nhóm hiện mặc định chi phí luôn dương.

⚠️ **Hai ghi chú mâu thuẫn nhau** về vai trò của PROMETHEE V:
- [Sinh] (tr. 7, 10) coi PROMETHEE V là bước chính để phân bổ.
- [KLC] (tr. 2) coi đó là "hướng mở rộng nếu còn thời gian"; bước chính là phân bổ lần lượt theo hạng PROMETHEE II.

💡 Phân bổ lần lượt theo hạng bỏ qua chi phí: một phân khúc hạng cao nhưng rất đắt có thể dùng hết ngân sách. Bài toán 0–1 với khoảng 60 biến giải gần như tức thì, nên Claude đề xuất đưa PROMETHEE V vào phần chính. Xem Q3.

---

## 7. Ví dụ tính tay (đã kiểm tra bằng code)

Dữ liệu lấy từ Sinh, tr. 7. Script kiểm tra: [scripts/kiem_tra_vi_du_promethee.py](scripts/kiem_tra_vi_du_promethee.py).

| Phương án | C1 Uplift (max) | C2 Chi phí (min) | C3 Độ rộng KTC (min) |
|---|---|---|---|
| A1 Giảm 10% | 6,0 | 35 | 4,0 |
| A2 Freeship | 4,5 | 20 | 2,0 |
| A3 Hoàn tiền 50k | 7,0 | 50 | 6,0 |
| A4 Nhân đôi điểm | 2,0 | 10 | 1,5 |
| Trọng số | 0,5 | 0,3 | 0,2 |
| Hàm | Type 5, $q=0{,}5$, $p=3$ | V-shape, $p=20$ | Usual |

Kết quả chạy code:

| Phương án | $\phi^+$ | $\phi^-$ | $\phi$ | Hạng II |
|---|---|---|---|---|
| A2 Freeship | 0,4417 | 0,3167 | +0,1250 | 1 |
| A1 Giảm 10% | 0,3750 | 0,3417 | +0,0333 | 2 |
| A4 Nhân đôi điểm | 0,4500 | 0,4667 | −0,0167 | 3 |
| A3 Hoàn tiền 50k | 0,3333 | 0,4750 | −0,1417 | 4 |

- ✅ Ma trận $\pi$, $\phi^+$, $\phi^-$, $\phi$ và thứ hạng **khớp hoàn toàn** với Bảng 6–7 của ghi chú. $\sum\phi = 0$. Phép kiểm tra $\phi = M w$ cũng đúng.
- ✅ PROMETHEE I: A2 P A1, A1 P A3, A2 P A3, A4 P A3; **A4 R A1 và A4 R A2**. Khớp với nhận xét trong ghi chú.
- PROMETHEE III, tính theo định nghĩa ở mục 4 (**chưa kiểm chứng**): với $\alpha=0{,}15$ không có khoảng nào chồng nhau ✅. Với $\alpha=0{,}5$, khoảng của A1 chồng lên **A2, A3 và A4**. ⚠️ Ghi chú chỉ nêu A2 và A4, còn thiếu A3. Kết luận này không đổi dù tính trung bình có hay không có số hạng $b=a$.

⚠️ Ví dụ chưa nhất quán với bộ tiêu chí của chính nhóm:
- Trong ví dụ, C3 có tên "Rủi ro" nhưng được đo bằng độ rộng KTC. Trong bộ tiêu chí chính (Sinh, tr. 9), độ rộng KTC là C2 "Độ không chắc chắn", còn "Rủi ro" là tỷ lệ Sleeping Dogs.
- C3 là biến liên tục nhưng lại dùng hàm Usual, trái với hướng dẫn "Usual cho tiêu chí định tính" của chính ghi chú (tr. 5).

Ví dụ vẫn đúng về tính toán; chỉ nên đổi tên tiêu chí hoặc đổi hàm cho thống nhất.

---

## 8. PROMETHEE trong đề tài: các thành phần

*Nội dung là đề xuất của nhóm* (Sinh, tr. 8–11; KLC, tr. 1–2), chưa chốt.

| Thành phần | [Sinh] (dữ liệu Starbucks) | [KLC] (dữ liệu X5) |
|---|---|---|
| Phương án | Cặp (phân khúc × ưu đãi), ví dụ 6 × 10 = 60, thêm "Không tặng" | 10–30 phân khúc khách (vì X5 chỉ có 1 loại treatment) |
| Tiêu chí | C1 hiệu quả (GATE, max); C2 độ không chắc chắn (độ rộng KTC, min); C3 rủi ro (% CATE<0, min); C4 chi phí (reward × số khách, min); C5 độ khó (difficulty, min) | C1 uplift TB (max); C2 độ bất định (min); C3 % Sleeping Dogs (min); C4 giá trị khách (max); C5 chi phí (min); C6 lợi nhuận tăng thêm kỳ vọng (max) |
| Hàm và ngưỡng mặc định | C1 Type 5, $q$ = SE trung bình của GATE, $p$ = SD của C1; C2–C4 V-shape với $p$ = SD; C5 Level $q=0$, $p=5$ | Tiêu chí liên tục dùng V-shape hoặc Type 5, $q$ và $p$ theo SD |
| Trọng số | Slider, có các mẫu "Tăng trưởng / Tiết kiệm / Thận trọng" | Nhà quản lý nhập |

⚠️ **Mâu thuẫn chính giữa hai ghi chú:** phương án là *(phân khúc × ưu đãi)* hay chỉ là *phân khúc*? Câu trả lời phụ thuộc vào việc chọn bộ dữ liệu nào làm chính. Xem Q1–Q2.

💡 Các lưu ý khác về bộ tiêu chí (suy luận của Claude):
- **Lệch đơn vị:** C1 (GATE) là tác động *trung bình mỗi khách*, còn C4 chi phí là *tổng* (reward × số khách). Phân khúc đông khách sẽ bị phạt ở C4 mà không được bù ở C1. Nên đưa cả hai về cùng một cơ sở: cùng "mỗi khách" hoặc cùng "tổng phân khúc".
- **Sleeping Dogs bị thổi phồng bởi nhiễu:** nếu đếm % khách có $\widehat{\text{CATE}}<0$ theo ước lượng điểm, nhiều khách có tác động thật bằng 0 vẫn bị tính là âm do sai số ước lượng. Nên cân nhắc chỉ đếm những khách có cận trên của KTC < 0.
- **Đếm trùng:** [KLC] đã tự cảnh báo rằng C6 phụ thuộc C1 và C5 (tr. 2). Tương tự, C2 (độ rộng KTC) và ngưỡng $q$ của C1 (lấy theo SE) đều phản ánh độ bất định; mức trùng này nhẹ hơn nhưng nên nói rõ trong báo cáo.
- **Rank reversal:** $\phi$ là đại lượng tương đối. Thêm hoặc bớt phương án (ví dụ thêm "Không tặng") có thể làm đổi thứ hạng giữa các phương án còn lại. Đây là tính chất đã được biết đến trong tài liệu về PROMETHEE nói chung, ❓ nhưng chương trong `references/` không đề cập.

---

## 9. Giao diện PROMETHEE (đề xuất của nhóm)

Sinh đề xuất 6 màn hình (Sinh, tr. 12):
1. Cấu hình tiêu chí và trọng số: chọn hàm, nhập $q/p/s$, xem trước đồ thị $P(d)$.
2. Ma trận đánh giá: ô lấy từ mô hình chỉ được xem, ô chi phí được sửa.
3. Kết quả xếp hạng: các tab I / II / III, xem profile của từng phương án.
4. GAIA: decision stick và $\delta$.
5. Phân tích độ nhạy.
6. Phân bổ ngân sách bằng PROMETHEE V, có xuất CSV/Excel.

Có căn cứ trong tài liệu: phần mềm DECISION LAB có giao diện tương tự (PROMETHEE, tr. 186–189, theo INDEX). Việc nhập trọng số tùy ý rồi tự chuẩn hóa cũng có trong sách (tr. 168).

Về cài đặt: [KLC] (tr. 3) ghi **"Cô muốn nhóm tự cài đặt PROMETHEE"**. Nhóm sẽ tự viết bằng numpy, không dùng thư viện có sẵn để tính, rồi kiểm chứng bằng ví dụ ở mục 7 và đối chiếu với Visual PROMETHEE. ❓ Thông tin "Visual PROMETHEE có bản miễn phí cho học thuật" chưa được kiểm tra.
