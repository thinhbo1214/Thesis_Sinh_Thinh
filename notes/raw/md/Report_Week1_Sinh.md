# Report_Week1_Sinh.pdf

_Chuyển tự động bằng pymupdf4llm từ notes/raw/Report_Week1_Sinh.pdf, 13 trang._


<!-- page 1 -->

## **ĐẠI HỌC QUỐC GIA TPHCM** 

**TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN KHOA CÔNG NGHỆ THÔNG TIN** 



**DSS MODEL-DRIVEN (PROMETHEE) VÀ ÁP DỤNG VÀO BÀI TOÁN PHÂN BỔ ƯU ĐÃI** 

**Người Thực hiện:** 

### **HUỲNH VĂN SINH** 

**Class: 23CLC** 

**_Ho Chi Minh City, Vietnam December 2026_** 



<!-- page 2 -->

# MỤC LỤC 

|**1. Phân loại DSS: model-driven và data driven.............................................................. 3**|
|---|
|**2. Lý thuyết PROMETHEE..............................................................................................4**|
|2.1. Họ phương pháp outranking và lý do chọn PROMETHEE....................................4|
|2.2. Hàm ưu tiên và ngưỡng...........................................................................................5|
|2.3. Chỉ số ưu tiên gộp và các luồng.............................................................................. 6|
|2.4. PROMETHEE I, II, III............................................................................................6|
|2.5. GAIA và PROMETHEE V..................................................................................... 6|
|2.6. Ví dụ tính tay...........................................................................................................7|
|**3. Cụ thể dùng PROMETHEE như thế nào....................................................................8**|
|**4. Thiết kế UI cho PROMETHEE..................................................................................12**|
|**5. Tài liệu tham khảo....................................................................................................... 13**|





<!-- page 3 -->

# 1. Phân loại DSS: model-driven và data driven 

Sànchez-Marrè (2022) phân loại DSS theo loại tri thức mà hệ thống dựa vào, gồm hai nhóm lớn. Tác giả nhấn mạnh rằng trong thực tế hầu hết DSS là hỗn hợp của cả hai. Chất lượng của DSS model-driven nằm ở chất lượng mô hình; của DSS data-driven nằm ở chất lượng dữ liệu. 

**_Bảng 1. So sánh hai loại DSS:_** 

|Khía cạnh|Model-driven DSS|Data-driven DSS|
|---|---|---|
|Nguồn tri thức|Mô hình do chuyên gia xây<br>dựng: toán học, vận trù học, lý<br>thuyết quyết định|Dữ liệu lịch sử; mô hình được<br>rút ra từ dữ liệu|
|Hướng tiếp cận|Trên xuống: áp mô hình vào bài<br>toán|Dưới lên: tìm quy luật từ dữ liệu|
|Mô hình tiêu biểu|AHP, cây quyết định, quy hoạch<br>tuyến tính, MCDA<br>(PROMETHEE), mô phỏng<br>Monte Carlo|Báo cáo, SQL, OLAP, hồi quy,<br>PCA; với IDSS là học máy có<br>giám sát và không giám sát|
|Ưu điểm|Minh bạch, giải thích được; đưa<br>được ưu tiên của nhà quản lý<br>vào; cần ít dữ liệu|Phát hiện quy luật mới; cá nhân<br>hóa theo từng khách; tự cập nhật<br>khi có dữ liệu mới|
|Nhược điểm|Phụ thuộc giả định và tham số;<br>trọng số mang tính chủ quan|Cần nhiều dữ liệu tốt; dễ thành<br>"hộp đen"; mô hình dự báo<br>không trả lời được câu hỏi nhân<br>quả|
|Ví dụ|Chọn nhà cung cấp bằng AHP<br>hoặc PROMETHEE; lập kế<br>hoạch sản xuất bằng quy hoạch<br>tuyến tính|Dashboard doanh số; dự báo<br>khách rời bỏ; mô hình uplift|



**DSS của đề tài là DSS lai.** Hệ thống kết hợp hai thành phần: 

- **Data-driven (A):** Causal ML ước lượng tác động của ưu đãi (CATE) kèm khoảng tin cậy cho từng khách. Chi tiết ở báo cáo phần Causal ML. 



<!-- page 4 -->

- **Model-driven (B):** PROMETHEE xếp hạng các phương án theo nhiều tiêu chí xung đột (hiệu quả, chi phí, rủi ro) và theo trọng số của nhà quản lý. 

- **Kết quả:** kế hoạch phân bổ ưu đãi nằm trong ngân sách. 

Cách kết hợp này giống bài của Booking.com (Albert & Goldenberg): ước lượng uplift trước, sau đó tối ưu phân bổ dưới ràng buộc ngân sách. Điểm khác là đề tài dùng xếp hạng đa tiêu chí để nhà quản lý tham gia vào quyết định. 

# 2. Lý thuyết PROMETHEE 

PROMETHEE (Brans, 1982) xếp hạng các phương án bằng cách so sánh từng cặp trên từng tiêu chí, rồi gộp lại thành các luồng vượt trội. Người dùng chỉ cần cung cấp hai loại thông tin: trọng số của các tiêu chí và hàm ưu tiên cho từng tiêu chí. 

#### **2.1. Họ phương pháp outranking và lý do chọn PROMETHEE** 

Có hai trường phái MCDA chính. Trường phái hàm giá trị (AHP, TOPSIS, SAW) quy mọi tiêu chí về một điểm duy nhất. Trường phái outranking (ELECTRE, PROMETHEE) so sánh từng cặp và chấp nhận có những cặp không so sánh được. 

**_Bảng 2. So sánh ELECTRE và PROMETHEE:_** 

|Tiêu chí|ELECTRE|PROMETHEE|
|---|---|---|
|Cách so sánh cặp|Chỉ số đồng thuận, bất đồng<br>thuận và ngưỡng veto|Hàm ưu tiên P(d) theo độ chênh,<br>gộp bằng trọng số|
|Tham số|q, p, veto, ngưỡng cắt; khó giải<br>thích cho nhà quản lý|Trọng số, hàm ưu tiên, q, p, s; có<br>đơn vị thật (đồng, %)|
|Kết quả|Tập nhân (I), xếp hạng (III),<br>phân loại (TRI)|Xếp hạng một phần (I), toàn<br>phần (II), theo khoảng (III),<br>chọn tập con có ràng buộc (V)|
|Trực quan, độ nhạy|Ít công cụ chuẩn|Mặt phẳng GAIA, walking<br>weights, khoảng ổn định trọng<br>số|
|Điểm mạnh riêng|Có veto để loại phương án quá<br>tệ|Tính nhanh, cập nhật ngay khi<br>đổi trọng số|





<!-- page 5 -->

Nhóm chọn PROMETHEE vì bốn lý do: 

1. Ngưỡng q, p có đơn vị thật nên nhà quản lý hiểu ngay, ví dụ "chênh dưới 5.000đ thì coi như bằng nhau". 

2. Có cả xếp hạng toàn phần để chọn (II) và xếp hạng một phần để cảnh báo các cặp chưa chắc chắn (I). 

3. GAIA và phân tích độ nhạy có sẵn trong phương pháp, đúng với yêu cầu giao diện của đề tài. 

4. PROMETHEE V xử lý được ràng buộc ngân sách. 

#### **2.2. Hàm ưu tiên và ngưỡng** 

Với tiêu chí j cần tối đa, độ chênh là dj(a,b) = gj(a) − gj(b); với tiêu chí cần tối thiểu thì đổi dấu. Hàm ưu tiên biến độ chênh thành mức ưu tiên của a so với b: 

_Pj(a,b) = Fj[dj(a,b)],   0 ≤ Pj(a,b) ≤ 1,   Pj(a,b) = 0 khi dj ≤ 0_ 

- **q (ngưỡng bàng quan):** độ chênh lớn nhất được coi là không đáng kể. 

- **p (ngưỡng ưu tiên hẳn):** độ chênh nhỏ nhất đủ để ưu tiên hoàn toàn (P = 1). 

- **s (tham số Gauss):** nằm giữa q và p, quyết định độ cong của hàm Gauss. 

**_Bảng 3. Sáu hàm ưu tiên của PROMETHEE_** 

|Hàm|Tham số|P(d) khi d > 0|Khi nào dùng|
|---|---|---|---|
|Usual|Không có|P = 1|Tiêu chí định tính hoặc<br>ít mức|
|U-shape|q|0 nếu d ≤ q; 1 nếu d > q|Chỉ quan tâm khi vượt<br>một mức|
|V-shape|p|d/p nếu d ≤ p; 1 nếu d ><br>p|Mọi chênh lệch đều có<br>ý nghĩa, ví dụ chi phí|
|Level|q, p|0 nếu d ≤ q; 1/2 nếu q <<br>d ≤ p; 1 nếu d > p|Thang điểm rời rạc|
|Linear|q, p|0 nếu d ≤ q; (d − q)/(p −<br>q) nếu q < d ≤ p; 1 nếu<br>d > p|Giá trị ước lượng có sai<br>số, ví dụ uplift|
|Gaussian|s|1 − exp(−d²/2s²)|Muốn ưu tiên tăng<br>mượt, không đặt<br>ngưỡng cứng|





<!-- page 6 -->

#### **2.3. Chỉ số ưu tiên gộp và các luồng** 

Với trọng số wj (tổng bằng 1), chỉ số ưu tiên gộp π(a,b) cho biết a hơn b ở mức nào trên mọi tiêu chí. Mỗi phương án được so với n − 1 phương án còn lại, cho ra ba luồng: 

_π(a,b) = Σj wj·Pj(a,b)_ 

_φ_ ⁺ _(a) = 1/(n−1) · Σx π(a,x)      φ_ ⁻ _(a) = 1/(n−1) · Σx π(x,a)      φ(a) = φ_ ⁺ _(a) − φ_ ⁻ _(a)_ 

- **φ** ⁺ **(luồng dương):** sức mạnh của a, càng lớn càng tốt. 

- **φ** ⁻ **(luồng âm):** điểm yếu của a, càng nhỏ càng tốt. 

- **φ (luồng ròng):** nằm trong [−1, 1]; tổng φ của mọi phương án bằng 0. 

φ còn tách được theo từng tiêu chí: φ(a) = Σ wj·φj(a). Vectơ (φ₁(a), …, φk(a)) gọi là profile của a, dùng để giải thích vì sao a xếp cao và để vẽ GAIA. 

#### **2.4. PROMETHEE I, II, III** 

**_Bảng 4. Ba cách xếp hạng_** 

|Phương pháp|Cách xếp hạng|Ý nghĩa|
|---|---|---|
|PROMETHEE I (một phần)|a hơn b khi φ⁺(a) ≥ φ⁺(b) và φ⁻(a)<br>≤ φ⁻(b), có ít nhất một dấu chặt.<br>Hai luồng mâu thuẫn thì a và b<br>không so sánh được (R).|Thận trọng: không phân xử khi<br>một phương án mạnh ở nhóm<br>tiêu chí này nhưng yếu ở nhóm<br>khác|
|PROMETHEE II (toàn phần)|Xếp theo φ giảm dần|Luôn có thứ tự rõ ràng để chọn,<br>nhưng mất một phần thông tin|
|PROMETHEE III (theo khoảng)|Mỗi phương án có khoảng [φ −<br>α·σ, φ + α·σ]. a hơn b khi<br>khoảng của a nằm hẳn trên<br>khoảng của b; hai khoảng chồng<br>nhau thì bàng quan.|Cho biết thứ hạng nào chưa chắc<br>chắn; α thường khoảng 0,15|



Brans & Mareschal khuyên luôn xem cả PROMETHEE I và II: dùng II để chọn, dùng I để biết kết luận nào chưa chắc chắn. PROMETHEE III không có trong chương tài liệu được cung cấp, nhóm lấy theo bài gốc của Brans, Mareschal & Vincke (1984). 

#### **2.5. GAIA và PROMETHEE V** 

- **GAIA:** chiếu ma trận profile xuống mặt phẳng bằng PCA. Phương án là điểm, tiêu chí là trục, trọng số là "decision stick". Phương án nằm theo hướng decision stick là phương án tốt; hai trục ngược hướng nghĩa là hai tiêu chí xung đột. 



<!-- page 7 -->

- **PROMETHEE V:** sau khi có φ, chọn tập phương án có tổng φ lớn nhất thỏa các ràng buộc như ngân sách, số lượng. Đây là bước chuyển từ xếp hạng sang phân bổ. 

#### **2.6. Ví dụ tính tay** 

Nhà quản lý cân nhắc 4 gói ưu đãi cho một phân khúc với 3 tiêu chí. Số liệu là giả định, chỉ để minh họa. 

**_Bảng 5. Dữ liệu và tham số của ví dụ_** 

|Phương án|C1 Uplift (điểm %),<br>max|C2 Chi phí (nghìn<br>đồng), min|C3 Rủi ro (độ rộng<br>KTC), min|
|---|---|---|---|
|A1 Giảm 10%|6,0|35|4,0|
|A2 Freeship|4,5|20|2,0|
|A3 Hoàn tiền 50k|7,0|50|6,0|
|A4 Nhân đôi điểm|2,0|10|1,5|
|Trọng số|0,5|0,3|0,2|
|Hàm ưu tiên|Linear (q = 0,5; p = 3)|V-shape (p = 20)|Usual|



**Bước 1. Tính P trên từng tiêu chí.** Ví dụ cặp (A1, A2): ở C1, d = 1,5 nên P = (1,5 − 0,5)/(3 − 0,5) = 0,4. Ở C2, A2 rẻ hơn 15 nên P₂(A2, A1) = 15/20 = 0,75. Ở C3, A2 rủi ro thấp hơn nên P₃(A2, A1) = 1. 

**Bước 2. Gộp theo trọng số.** Ví dụ π(A2, A1) = 0,5·0 + 0,3·0,75 + 0,2·1 = 0,425. Làm tương tự cho mọi cặp rồi tính các luồng. 

**_Bảng 6. Ma trận π và các luồng_** 

|π(a, b)|A1|A2|A3|A4|φ⁺|
|---|---|---|---|---|---|
|A1|–|0,200|0,425|0,500|0,375|
|A2|0,425|–|0,500|0,400|0,442|
|A3|0,100|0,400|–|0,500|0,333|
|A4|0,500|0,350|0,500|–|0,450|
|φ⁻|0,342|0,317|0,475|0,467||





<!-- page 8 -->

##### **_Bảng 7. Kết quả xếp hạng_** 

|Phương án|φ⁺|φ⁻|φ|Hạng<br>(PROMETHEE<br>II)|
|---|---|---|---|---|
|A2 Freeship|0,442|0,317|+0,125|1|
|A1 Giảm 10%|0,375|0,342|+0,033|2|
|A4 Nhân đôi điểm|0,450|0,467|−0,017|3|
|A3 Hoàn tiền 50k|0,333|0,475|−0,142|4|



Nhận xét: 

- **PROMETHEE II:** A2 > A1 > A4 > A3. A2 không dẫn đầu tiêu chí nào nhưng cân bằng nhất. A3 có uplift cao nhất nhưng đứng cuối vì đắt và rủi ro. 

- **PROMETHEE I:** A4 không so sánh được với A1 và A2. A4 rẻ, an toàn nên φ⁺ cao nhất (0,450), nhưng uplift thấp nên φ⁻ cũng cao. Giao diện nên cảnh báo các cặp này. 

- **PROMETHEE III (α = 0,15):** các khoảng không chồng nhau nên thứ tự giống PROMETHEE II. Khi tăng α lên 0,5, khoảng của A1 chồng lên A2 và A4, vì A1 thắng đậm về uplift nhưng thua về chi phí. 

# 3. Cụ thể dùng PROMETHEE như thế nào 

Để dùng được PROMETHEE cần xác định bốn thành phần: phương án, tiêu chí, trọng số, hàm ưu tiên kèm ngưỡng. Phần này dùng bộ dữ liệu Starbucks Rewards và bộ tiêu chí thống nhất với báo cáo Causal ML của nhóm. 



<!-- page 9 -->

##### **_Bảng 8. Bốn thành phần của PROMETHEE trong đề tài_** 

|Thành phần|Lựa chọn của nhóm|Lý do|
|---|---|---|
|Phương án|Cặp (phân khúc khách × ưu đãi),<br>ví dụ 6 phân khúc × 10 ưu đãi<br>của Starbucks = 60 phương án;<br>thêm phương án "Không tặng"<br>làm mốc|Vừa cá nhân hóa theo nhóm<br>khách, vừa đủ nhỏ để xếp hạng<br>và vẽ GAIA. Xếp từng khách thì<br>quá nhiều phương án; xếp riêng<br>gói ưu đãi thì mất cá nhân hóa|
|Tiêu chí|5 tiêu chí ở Bảng 9|Lấy từ mô hình Causal ML, dữ<br>liệu ưu đãi và nhà quản lý|
|Trọng số|Nhà quản lý kéo slider; có mẫu<br>sẵn "Tăng trưởng", "Tiết kiệm",<br>"Thận trọng"|Trọng số thể hiện ưu tiên của<br>người ra quyết định|
|Hàm ưu tiên, ngưỡng|Hệ thống đặt mặc định theo dữ<br>liệu (Bảng 10), người dùng sửa<br>được|Nhà quản lý không phải bắt đầu<br>từ số 0|



##### **_Bảng 9. Bộ tiêu chí_** 

|Mã|Tiêu chí|Hướng|Cách tính|Nguồn|
|---|---|---|---|---|
|C1|Hiệu quả|Max|GATE: CATE<br>trung bình của<br>phân khúc với ưu<br>đãi đó|Mô hình Causal<br>ML|
|C2|Độ không chắc<br>chắn|Min|Độ rộng khoảng<br>tin cậy của GATE|Mô hình Causal<br>ML|
|C3|Rủi ro|Min|Tỷ lệ khách có<br>CATE < 0<br>(Sleeping Dogs)|Mô hình Causal<br>ML|
|C4|Chi phí|Min|Reward của ưu<br>đãi × số khách<br>trong phân khúc|portfolio.json, nhà<br>quản lý|
|C5|Độ khó|Min|Mức chi tối thiểu<br>(difficulty) để<br>nhận ưu đãi|portfolio.json|





<!-- page 10 -->

**_Bảng 10. Hàm ưu tiên và ngưỡng mặc định do nhóm đề xuất_** 

|Tiêu chí|Hàm|Ngưỡng mặc định|Lý do|
|---|---|---|---|
|C1 Hiệu quả|Linear|q = sai số chuẩn trung<br>bình của GATE; p = độ<br>lệch chuẩn của C1|Chênh nhỏ hơn sai số<br>ước lượng thì không<br>đáng tin|
|C2 Độ không chắc chắn|V-shape|p = độ lệch chuẩn của<br>C2|Khoảng càng hẹp càng<br>tốt|
|C3 Rủi ro|V-shape|p = độ lệch chuẩn của<br>C3|Mọi chênh lệch về tỷ lệ<br>khách bị tác động xấu<br>đều có ý nghĩa|
|C4 Chi phí|V-shape|p = độ lệch chuẩn của<br>C4|Mọi khoản tiết kiệm<br>đều có giá trị|
|C5 Độ khó|Level|q = 0; p = 5|Difficulty chỉ có vài<br>mức rời rạc|



Từ xếp hạng đến phân bổ (PROMETHEE V) **.** Gọi x(s,o) = 1 nếu phân khúc s nhận ưu đãi o, B là ngân sách: 

_max Σ φ(s,o)·x(s,o)   với   Σ C4(s,o)·x(s,o) ≤ B;   Σo x(s,o) ≤ 1 với mọi s;   x(s,o)_ ∈ _{0, 1}_ Ràng buộc thứ hai bảo đảm mỗi phân khúc nhận tối đa một ưu đãi. Đây là bài toán knapsack nhiều lựa chọn như bài của Booking.com, nhưng tối đa φ thay vì chỉ tối đa uplift. Với khoảng 60 biến, thư viện PuLP hoặc OR-Tools giải ngay. 



<!-- page 11 -->

##### **_Bảng 11. Dữ liệu cần cho PROMETHEE_** 

|Loại dữ liệu|Ví dụ|Nguồn|
|---|---|---|
|Đặc trưng khách|Tuổi, thu nhập, giới tính, ngày<br>thành viên|profile.json (dataset)|
|Danh mục ưu đãi|Loại (BOGO, discount,<br>informational), reward,<br>difficulty, duration|portfolio.json (dataset)|
|Sự kiện|Nhận, xem, hoàn thành ưu đãi;<br>giao dịch|transcript.json (dataset)|
|Tác động của ưu đãi|GATE, khoảng tin cậy 95%, tỷ<br>lệ Sleeping Dogs của từng cặp<br>(phân khúc, ưu đãi)|Mô hình Causal ML sinh ra|
|Phân khúc khách|Theo tuổi và thu nhập, hoặc theo<br>cây uplift|Hệ thống tính|
|Tham số quyết định|Trọng số, hàm ưu tiên, q, p, s, α,<br>ngân sách|Nhà quản lý nhập|
|Kết quả|φ⁺, φ⁻, φ, hạng, tọa độ GAIA, kế<br>hoạch phân bổ|Hệ thống tính|





<!-- page 12 -->

# 4. Thiết kế UI cho PROMETHEE 

Giao diện đi theo vòng lặp: nhập ưu tiên, xem xếp hạng và GAIA, chỉnh trọng số, xem lại, rồi chốt phân bổ. Mọi phép tính chạy lại ngay khi đổi tham số. 

**_<u>Bảng 12. Các màn hình chính</u>_** 

|Màn hình|Nội dung chính|
|---|---|
|1. Cấu hình tiêu chí và trọng số|Mỗi tiêu chí một hàng: bật/tắt, chọn Max/Min,<br>chọn 1 trong 6 hàm ưu tiên, nhập q, p, s (có nút<br>mặc định), hình xem trước P(d), slider trọng số và<br>% sau chuẩn hóa; nút lưu kịch bản|
|2. Ma trận đánh giá|Bảng phương án × tiêu chí; ô lấy từ mô hình chỉ<br>xem được, kèm khoảng tin cậy; ô chi phí sửa được|
|3. Kết quả xếp hạng|Tab PROMETHEE II: hạng, φ, φ⁺, φ⁻, cảnh báo<br>khi có quan hệ R. Tab PROMETHEE I: hai cột φ⁺<br>và φ⁻, hai đường cắt nhau là không so sánh được.<br>Tab PROMETHEE III: khoảng [x, y] với slider α.<br>Bấm một phương án để xem profile|
|4. GAIA|Điểm là phương án, mũi tên mảnh là tiêu chí, mũi<br>tên đậm là decision stick; ghi % thông tin giữ lại<br>(δ), cảnh báo khi δ dưới khoảng 60%|
|5. Phân tích độ nhạy|Walking weights: kéo slider thì hạng và decision<br>stick đổi ngay. Biểu đồ quét trọng số một tiêu chí<br>từ 0 đến 1. Bảng khoảng ổn định trọng số. So sánh<br>các kịch bản đã lưu|
|6. Phân bổ ngân sách|Nhập ngân sách và ràng buộc, chạy<br>PROMETHEE V; bảng phân khúc, ưu đãi được<br>chọn, số khách, chi phí, uplift dự kiến; xuất danh<br>sách CSV hoặc Excel|



Phần PROMETHEE chỉ cần khoảng 150 dòng Python (numpy), nên tự cài đặt để kiểm chứng được bằng ví dụ ở mục 2.6. GAIA là PCA trên ma trận profile, tính bằng SVD. 



<!-- page 13 -->

# 5. Tài liệu tham khảo 

- Brans, J.-P., & Mareschal, B. (2005). PROMETHEE Methods. Trong Figueira, Greco & Ehrgott (Eds.), Multiple Criteria Decision Analysis: State of the Art Surveys, Ch. 5. Springer. 

- Brans, J.-P., Mareschal, B., & Vincke, Ph. (1984). PROMETHEE: A new family of outranking methods in multicriteria analysis. Operational Research '84. 

- Sànchez-Marrè, M. (2022). Intelligent Decision Support Systems. Springer. 

- Albert, J., & Goldenberg, D. (2021). E-Commerce Promotions Personalization via Online Multiple-Choice Knapsack with Uplift Modeling. Booking.com, arXiv:2108.13298. 

- Langen, H., & Huber, M. (2023). How causal machine learning can leverage marketing strategies. PLOS ONE, 18(1), e0278937. 

- Kochenderfer, M. J., Wheeler, T. A., & Wray, K. H. (2022). Algorithms for Decision Making. MIT Press. 

- Starbucks Rewards (dữ liệu mô phỏng), Udacity Data Scientist Nanodegree Capstone. 

