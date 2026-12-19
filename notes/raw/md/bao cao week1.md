# bao cao week1.pdf

_Chuyển tự động bằng pymupdf4llm từ notes/raw/bao cao week1.pdf, 9 trang._


<!-- page 1 -->

**Báo cáo tóm tắt: Lý thuyết DSS, IDSS và Causal ML cho đề tài phân bổ ưu đãi** 

# **1. Lý thuyết DSS và IDSS** 

# **Định nghĩa DSS** 

Descision Support System (hệ thống hỗ trợ ra quyết định) :là hệ thống giúp một hoặc nhiều người ra quyết định trong một lĩnh vực cụ thể bằng cách chọn phương án tốt nhất trong một phương án thường  mâu thuẫn nhau. 

**Định nghĩa IDSS** 

IDSS là một hệ thống máy tính có độ tin cậy và độ chính xác cao. Hệ thống này thường sử dụng nhiều phương pháp liên ngành, theo hướng dữ liệu hoặc hướng mô hình, trong đó ít nhất một phương pháp thuộc lĩnh vực Trí tuệ nhân tạo. Mục đích là hỗ trợ và cải thiện quá trình ra quyết định của một hoặc nhiều người dùng, thông qua các tác vụ phân tích, tổng hợp và dự báo, trong một lĩnh vực phức tạp phi cấu trúc. Hệ thống có khả năng học hỏi từ các quyết định trong quá khứ. 

- **Đặc điểm DSS:** hỗ trợ chứ không thay thế người ra quyết định; dùng công cụ và mô hình trên máy tính; dành cho bài toán bán cấu trúc và phi cấu trúc; có phân tích what-if. 

- **Kiến trúc:** 5 thành phần kinh điển gồm quản lý dữ liệu, quản lý mô hình, quản lý tri thức, giao diện và người dung. 

- Với IDSS, Sànchez-Marrè đề xuất kiến trúc 6 mức và khung 3 lớp Analysis – Synthesis – Prognosis .6 mức của kiến trúc IDSS: 

   - a. **Data interpretation (diễn giải dữ liệu):** thu thập dữ liệu, lưu vào cơ sở dữ liệu và tiền xử lý (dữ liệu thiếu, không chắc chắn). 

   - b. **Data mining (khai phá dữ liệu):** thường chạy ngoại tuyến, học các mô hình từ dữ liệu (tri thức hướng dữ liệu). 

   - c. **Analysis / Synthesis (phân tích / tổng hợp):** dùng mô hình suy luận datadriven và model-driven để suy ra tình trạng hệ thống hoặc tạo ra lời giải. 

   - d. **Decision support (hỗ trợ quyết định):** gộp kết luận của các mô hình, tương tác với người dùng qua giao diện; khi không có một phương án duy nhất thì trình bày tập phương án đã sắp xếp. 

   - e. **Planning (lập kế hoạch):** lập danh sách hành động cho phương án đã chọn. f. **Actuation (thực thi):** đề xuất hành động để người quyết định duyệt, nhận phản hồi để hệ thống học dần; IDSS tĩnh thường không cần mức này. 

- **Phân loại IDSS** (Sànchez-Marrè, 2022, mục 4.2–4.3, tr. 93–96): sách phân loại theo hai cách. 



<!-- page 2 -->

**Cách 1: Theo tính chất bài toán** 

|**Loại**|**Đặc điểm**|**Ví dụ trong sách**|
|---|---|---|
|**Static**(tĩnh)|Hỗ trợ từng lần ra quyết định, thường<br>ngoại tuyến (offline); chủ yếu cho các<br>quyết định đa tiêu chí; người dùng phân<br>tích các kịch bản what-if và độ nhạy của<br>phương án khi thay đổi trọng số.|Thiết kế quy trình<br>công nghiệp; tung<br>sản phẩm mới ra thị<br>trường|
|**Dynamic**(động)|Giám sát, điều khiển một quá trình theo<br>thời gian thực (online), gặp các tình huống<br>tương tự lặp lại; phải chịu được nhiễu và<br>dữ liệu thiếu; tận dụng kinh nghiệm quá<br>khứ và phương pháp data-driven.|Giám sát nhà máy<br>xử lý nước thải;<br>quản lý bệnh nhân|
|**Hard-constrained**<br>**dynamic**(động có<br>ràng buộc cứng)|Là IDSS động nhưng chịu ràng buộc thời<br>gian thực nghiêm ngặt hoặc có thể gây hậu<br>quả nghiêm trọng; các mô hình phải tính<br>toán rất nhanh và chính xác.|Giám sát hồi sức cấp<br>cứu (ICU); quản lý<br>khẩn cấp môi trường|



**Cách 2: Theo loại tri thức** 

- **Model-driven IDSS (hướng mô hình):** tri thức đến từ chuyên gia hoặc lý thuyết; chất lượng hệ thống phụ thuộc vào chất lượng mô hình. Gồm: 

   - **Agent-based simulation** (mô phỏng dựa trên tác tử): mỗi thành phần của hệ thống là một tác tử có luật hành xử riêng; cho các tác tử tương tác để mô phỏng các kịch bản. 

   - **Expert-based models** (mô hình chuyên gia): mã hóa kinh nghiệm của chuyên gia thành các luật suy diễn dạng "nếu… thì…". 

   - **Model-based reasoning** (suy luận dựa trên mô hình): dựa trên mô hình nhân quả hoặc mô hình cấu tạo của hệ thống để giải thích tình huống quan sát được, thường dùng cho chẩn đoán. 

   - **Qualitative reasoning** (suy luận định tính): suy luận bằng quan hệ định tính (tăng, giảm) giữa các biến để dự báo hoặc chẩn đoán. 

- **Data-driven IDSS :** tri thức học từ dữ liệu bằng học máy; chất lượng hệ thống phụ thuộc vào dữ liệu. Gồm hai nhánh: 

   - **Unsupervised** (không giám sát, không có biến mục tiêu): **Descriptive** (mô tả) tìm quan hệ giữa các mẫu, ví dụ phân cụm, profiling; **Associative** (kết hợp) tìm quan hệ giữa các biến, ví dụ luật kết hợp. 

   - **Supervised** (có giám sát, có biến mục tiêu): **Discriminant** (phân lớp) khi biến mục tiêu là nhãn, ví dụ có mua hay không; **Predictive** (dự đoán, hồi quy) khi biến mục tiêu là số, ví dụ số tiền chi tiêu. 



<!-- page 3 -->

- **Hybrid (lai):** kết hợp phương pháp model-driven và data-driven. Sách lưu ý trên thực tế một IDSS có thể là sự pha trộn nhiều loại (tr. 94), và ranh giới không cứng nhắc: ví dụ cây quyết định có thể học từ dữ liệu hoặc do chuyên gia xây dựng. Kết luận: hệ thống của nhóm là **Static Hybrid IDSS** . Phần data-driven là Causal ML, đáp ứng điều kiện IDSS phải có ít nhất một phương pháp AI; phần modeldriven là PROMETHEE. 

# **2. Causal Machine Learning** 

Causal ML đo tác động của ưu đãi lên hành vi mua (CATE), không chỉ khả năng mua; mô hình phản hồi (response model) truyền thống dễ chọn nhầm khách đằng nào cũng mua 

- **Khung Potential Outcomes:** mỗi khách có Y(1) nếu nhận và Y(0) nếu không nhận ưu đãi; không bao giờ quan sát được cả hai 

- **ATE** là tác động trung bình toàn bộ; **CATE** là tác động trung bình ở những khách có đặc điểm x, và có thể âm 

- **Giả định:** không có biến gây nhiễu ẩn, vùng hỗ trợ chung, SUTVA Dữ liệu phát ưu đãi ngẫu nhiên (RCT) như X5 đảm bảo hai giả định đầu. 

- **4 nhóm khách** : Persuadables (CATE > 0, nên gửi), Sure Things và Lost Causes (CATE ≈ 0, phí tiền), Sleeping Dogs (CATE < 0, gây hại). 

|Mô hình|Ưu điểm|Nhược điểm|
|---|---|---|
|S-learner|Đơn giản nhất, chỉ 1 mô hình;<br>dùng toàn bộ dữ liệu|Dễ bỏ quên biến ưu đãi khi tác<br>động nhỏ, CATE bị kéo về 0;<br>không có khoảng tin cậy|
|T-learner|Dễ hiểu, dễ giải thích; không<br>bỏ quên ưu đãi; dễ mở rộng<br>cho nhiều ưu đãi|Sai số hai mô hình cộng dồn;<br>mỗi mô hình chỉ học một phần<br>dữ liệu; kém khi hai nhóm<br>lệch số lượng|
|X-learner|Tốt khi hai nhóm lệch số<br>lượng; học thẳng hiệu ứng|Phức tạp (4 mô hình +<br>propensity score); khó giải<br>thích; với X5 chia 50/50 ít lợi<br>thế|
|Class Transformation|1 bộ phân lớp thường; học<br>trực tiếp uplift, không cộng<br>dồn sai số; có chứng minh<br>toán học|Cần chia 50/50 và Y nhị phân;<br>nhãn Z nhiễu nên cần nhiều<br>dữ liệu; không hỗ trợ nhiều ưu<br>đãi|





<!-- page 4 -->

|Mô hình|Ưu điểm|Nhược điểm|
|---|---|---|
|DR-learner|Bền vững kép: chỉ cần mô<br>hình kết quả hoặc propensity<br>score đúng; hợp với dữ liệu<br>không ngẫu nhiên|Phức tạp; không ổn định khi<br>propensity gần 0 hoặc 1; với<br>RCT ít lợi thế rõ|
|Uplift Tree|Dễ giải thích (ra luật nếu…<br>thì…); tự tạo phân khúc<br>khách; hỗ trợ nhiều ưu đãi|Một cây kém ổn định, dễ quá<br>khớp; độ chính xác thấp hơn<br>mô hình rừng|
|Uplift Forest|Ổn định và chính xác hơn một<br>cây; giảm quá khớp; có độ<br>quan trọng của đặc điểm|Khó giải thích; chạy chậm<br>hơn; không có khoảng tin cậy<br>chặt chẽ|
|Causal Forest|Có khoảng tin cậy; chia mẫu<br>trung thực và trực giao hóa<br>giúp kết quả bền vững; đã<br>dùng cho coupon bán lẻ|Chạy chậm với dữ liệu lớn;<br>khó giải thích; mỗi việc chỉ<br>dùng nửa dữ liệu|



# **3. Thư viện Causal ML và dữ liệu** 

Nhóm đề xuất kết hợp ba thư viện: scikit-uplift để tải dữ liệu X5 và đánh giá mô hình, EconML để huấn luyện Causal Forest có khoảng tin cậy, CausalML cho Uplift Tree và trường hợp nhiều loại ưu đãi. 

|Tiêu chí|EconML|CausalML|scikit-uplift|
|---|---|---|---|
|Phát triển bởi|Microsoft Research (dự<br>án ALICE), nay thuộc<br>PyWhy|Uber|Dự án mã nguồn<br>mở độc lập|
|Giấy phép|Mã nguồn mở (cần<br>kiểm tra file LICENSE)|Apache 2.0|MIT|
|Meta-learner (S, T, X)|Có S, T, X, DR-learner|Có S, T, X, R-<br>learner|Có S<br>(SoloModel), T<br>(TwoModels)|
|Class Transformation|Không|Chưa kiểm tra|Có|
|Uplift Tree / Forest<br>(KL, Euclid, χ²)|Không|Có|Không|
|Causal Forest|Có (CausalForestDML)|Chưa kiểm tra|Không|





<!-- page 5 -->

|Tiêu chí|EconML|CausalML|scikit-uplift|
|---|---|---|---|
|Khoảng tin cậy cho<br>CATE|Có, phần lớn phương<br>pháp|Có cho ATE;<br>CATE tùy mô<br>hình|Không|
|Nhiều loại ưu đãi|Có|Có|Chưa thấy hỗ trợ|
|Qini, AUUC, uplift@k|Không có sẵn|Chưa kiểm tra|Có sẵn|
|Hàm tải dữ liệu X5|Không|Không|Có (fetch_x5)|
|Vai trò trong đề tài|Mô hình chính: Causal<br>Forest|Uplift Tree,<br>nhiều ưu đãi|Tải X5,<br>baseline, đánh<br>giá|



# **Dữ liệu X5 RetailHero** : 

|Thông tin|Chi tiết|
|---|---|
|Nguồn|X5 Retail Group (chuỗi bán lẻ thực phẩm của<br>Nga), cuộc thi RetailHero mùa đông 2019 trên<br>ODS.ai; 570 đội tham gia|
|Bài toán của cuộc thi|Ước lượng hiệu quả của việc liên lạc (uplift) cho<br>từng khách trong uplift_test; chỉ thứ tự xếp hạng<br>được tính, không tính giá trị tuyệt đối|
|Các file (gói 596 MB)|clients (thông tin khách), products (thông tin sản<br>phẩm), purchases (lịch sử mua trước khi liên lạc),<br>uplift_train (tập huấn luyện), uplift_test (tập kiểm<br>tra), uplift_sample_submission (file nộp mẫu:<br>client_id, uplift)|
|Số dòng (theo trang fetch_x5)|clients 400.162; purchases 45.786.568; uplift_train<br>200.039|
|Biến chính trong uplift_train|treatment_flg: có gửi liên lạc hay không; target: có<br>mua sau đó hay không (đều nhị phân)|
|Tỷ lệ (theo trang fetch_x5)|Treatment 0,5 (chia 50/50); tỷ lệ phản hồi 0,62|





<!-- page 6 -->

**Đề xuất dữ liệu: Starbucks Rewards làm chính, X5 để đối chiếu** 

Nhóm đề xuất dùng **Starbucks Rewards** làm dữ liệu chính, vì trong 8 bộ đã khảo sát đây là bộ duy nhất có đủ nhiều loại ưu đãi, chi phí của từng ưu đãi và đặc trưng khách dễ hiểu. X5 được giữ lại làm dữ liệu bán lẻ thật để kiểm chứng phần Causal ML. 

Đề tài cần dữ liệu có 4 yếu tố: (1) nhiều loại ưu đãi, để có phương án phân bổ; (2) thuộc tính của ưu đãi (chi phí, điều kiện), để làm tiêu chí PROMETHEE; (3) đặc trưng khách dễ hiểu, để người quản lý đọc được phân khúc; (4) dữ liệu thật, phát ưu đãi ngẫu nhiên. 

|Bộ dữ liệu|Nhiều loại ưu<br>đãi|Biết chi phí<br>ưu đãi|Đặc trưng<br>dễ hiểu|Dữ<br>liệu<br>thật|Phát ngẫu<br>nhiên|
|---|---|---|---|---|---|
|Starbucks<br>Rewards<br>(Udacity)|Có: 10 ưu đãi, 3<br>loại|Có<br>(reward)|Có|Không<br>, mô<br>phỏng|Chưa xác<br>nhận chính<br>thức|
|X5 RetailHero|Không: 1 loại|Không|Có|Có|Chưa xác<br>nhận|
|Hillstrom<br>(MineThatData)|2 loại email +<br>đối chứng|Không|Có|Có|Có|
|The Complete<br>Journey<br>(dunnhumby)|27 chiến dịch, 3<br>loại|Không rõ<br>giá trị<br>coupon|Có, nhưng<br>nhiều hộ<br>thiếu|Có|Không:<br>coupon<br>TypeA<br>chọn theo<br>lịch sử<br>mua|



**Starbucks Rewards** là dữ liệu mô phỏng hành vi khách trên app Starbucks Rewards trong 30 ngày, trình mô phỏng chỉ có một sản phẩm. Dữ liệu gồm 3 file: 

|File|Nội dung|Quy mô|
|---|---|---|
|portfolio.json|Danh mục ưu đãi: offer_type (BOGO,<br>discount, informational), reward (phần<br>thưởng = chi phí), difficulty (mức chi tối<br>thiểu), duration (ngày), channels (kênh gửi)|10 dòng × 6 cột|
|profile.json|Thông tin khách: gender, age (tuổi thiếu mã<br>hóa là 118), became_member_on, income;<br>khoảng 12% thiếu giới tính và thu nhập|17.000 khách × 5 cột|





<!-- page 7 -->

|File|Nội dung|Quy mô|
|---|---|---|
|transcript.json|Nhật ký sự kiện: offer received, offer|~306 nghìn sự kiện × 4|
||viewed, offer completed, transaction; time<br>tính bằng giờ từ lúc bắt đầu|cột|



||Starbucks Rewards|X5|
|---|---|---|
|Câu hỏi quyết định|Phân khúc nào nhận ưu đãi nào|Phân khúc nào nên nhận<br>ưu đãi|
|Phương án PROMETHEE|Cặp (phân khúc, ưu đãi)|Các phân khúc khách|
|Tiêu chí|Uplift chi tiêu, uplift tỷ lệ mua,<br>chi phí (reward), độ khó, độ bất<br>định|Uplift, độ bất định, quy<br>mô phân khúc|
|Chứng minh điều gì|Toàn bộ luồng phân bổ nhiều<br>ưu đãi|Causal ML chạy được<br>trên dữ liệu bán lẻ thật|



Điểm yếu của Starbucks Rewards và cách xử lý: 

- **Dữ liệu mô phỏng:** mục tiêu khóa luận là xây dựng và kiểm chứng phương pháp DSS, không phải kết luận kinh doanh; X5 bù bằng dữ liệu thật. 

- **Chưa xác nhận phát ngẫu nhiên:** kiểm tra cân bằng (balance check) tuổi, thu nhập, giới tính giữa các nhóm; nếu lệch thì dùng DR-learner hoặc Causal Forest (DML) và ghi rõ giả định unconfoundedness. 

- **Không có nhóm đối chứng cố định:** dùng các khoảng thời gian khách không nhận ưu đãi, hoặc ưu đãi informational làm mốc so sánh. 

- **Dữ liệu dạng nhật ký:** tự dựng bảng (X, T, Y) với đơn vị là (khách, lần nhận ưu đãi), Y là chi tiêu trong một cửa sổ cố định sau khi nhận; đánh dấu các ưu đãi chồng lấn (vi phạm SUTVA). 

Nguồn: dữ liệu gốc thuộc chương trình Udacity Data Scientist Nanodegree, không có trang tải chính thức công khai; bản tải nằm trong thư mục data của repo GitHub này. Khi trích dẫn cần ghi công Udacity và Starbucks. 

# **4. Đề xuất áp dụng** 

Đề xuất dùng **Causal Forest** làm mô hình chính, vì nó cho CATE kèm khoảng tin cậy và đã được kiểm chứng cho coupon bán lẻ; lựa chọn cuối cùng sẽ quyết định bằng Qini/AUUC. 



<!-- page 8 -->



Luồng hệ thống đề xuất · 5 bước, theo khung 3 lớp 

Causal ML ước lượng tác động cho từng khách; kết quả được gom theo phân khúc thành các tiêu chí, rồi PROMETHEE xếp hạng theo trọng số và ngân sách do quản lý đặt. 

|Tiêu chí PROMETHEE|Lấy từ|Hướng|
|---|---|---|
|Hiệu quả|GATE: CATE trung bình của phân<br>khúc|Càng cao càng tốt|
|Độ không chắc chắn|Độ rộng khoảng tin cậy của GATE|Càng hẹp càng tốt|
|Rủi ro|Tỷ lệ khách có CATE < 0 (Sleeping<br>Dogs)|Càng thấp càng tốt|
|Chi phí|Chi phí ưu đãi × số khách trong phân<br>khúc|Càng thấp càng tốt|



- **Mô hình chính:** Causal Forest. 

- **Đối chứng:** T-learner, Class Transformation (X5 chia 50/50), response model truyền thống. 

- **Tùy chọn:** Uplift Tree để tạo phân khúc dễ đọc và giải thích kết quả cho người quản lý. 



<!-- page 9 -->

Bộ tiêu chí và lựa chọn mô hình là đề xuất của nhóm, cần chốt với cô. 

# **Thư viện:** 

- EconML (Microsoft Research / PyWhy): github.com/py-why/EconML 

- Chen, H., Harinen, T., Lee, J.-Y., Yung, M., & Zhao, Z. (2020). CausalML: Python Package for Causal Machine Learning. arXiv:2002.11631. <u>arxiv.org/abs/2002.11631</u> 

- scikit-uplift: github.com/maks-sh/scikit-uplift 

# **Dữ liệu:** 

- Starbucks Rewards (dữ liệu mô phỏng), Udacity Data Scientist Nanodegree Capstone; bản tải: github.com/eugeniftimoaie/starbucks-promotion-strategy 

- X5 RetailHero: ods.ai/competitions/x5-retailhero-uplift-modeling 

- Hillstrom, K. (2008). The MineThatData E-Mail Analytics And Data Mining Challenge. blog.minethatdata.com 

- dunnhumby. The Complete Journey. dunnhumby.com/source-files 

