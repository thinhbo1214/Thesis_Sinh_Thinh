# Phần kết luận chung_ Hybrid-DSS, Kiến trúc Web_Sinh_Thịnh.pdf

_Chuyển tự động bằng pymupdf4llm từ notes/raw/Phần kết luận chung_ Hybrid-DSS, Kiến trúc Web_Sinh_Thịnh.pdf, 4 trang._


<!-- page 1 -->

# **Phân tích phần làm chung – Hybrid-DSS, Kiến trúc Web, Giao diện** 

## **1. Hybrid-DSS theo thứ tự Data-driven → Model-driven** 

Nhóm chốt thứ tự (1): mô hình Causal ML ước lượng tác động của ưu đãi trước, sau đó PROMETHEE xếp hạng phương án để nhà quản lý quyết định phân bổ. 



Luồng Hybrid-DSS · 6 bước, 2 nhóm đầu vào 

Hàng trên do mô hình tự tính; hàng dưới nhận thêm đầu vào chủ quan của nhà quản lý (khung nét đứt). 

### **Lý do chọn thứ tự này** 

- Tên đề tài đặt Causal ML trước, phương pháp vượt trội sau. 

- PROMETHEE cần giá trị các tiêu chí làm đầu vào. Tiêu chí quan trọng nhất là mức tác động của ưu đãi (uplift), chỉ có sau khi chạy mô hình nhân quả. 

- Máy làm phần khách quan (đo hiệu quả thật của ưu đãi), con người làm phần chủ quan (ưu tiên lợi nhuận, rủi ro hay chi phí), đúng tinh thần DSS là hỗ trợ chứ không thay thế người ra quyết định. 

### **Phương án (alternatives) là các phân khúc khách hàng** 

Đây là quyết định quan trọng nhất của nhóm, vì hai lý do: 

1. Dataset chỉ có một loại tác động <mark>(treatment_flg:</mark> gửi hay không gửi SMS ưu đãi), nên không có sẵn nhiều gói ưu đãi để so sánh. 



<!-- page 2 -->

2. PROMETHEE so sánh từng cặp phương án, độ phức tạp O(n²). Với khoảng 200.000 khách hàng là khoảng 4×10¹⁰ cặp: không khả thi và nhà quản lý cũng không đọc nổi. 

Đề xuất: phương án là 10–30 phân khúc khách hàng, tạo bằng cách kết hợp nhóm uplift với RFM hoặc phân cụm theo đặc trưng hành vi. Hệ thống xếp hạng phân khúc nào đáng ưu tiên phân bổ ngân sách, và cho xem chi tiết danh sách khách hàng trong từng phân khúc. 

### **Ma trận quyết định: từ đầu ra uplift sang tiêu chí PROMETHEE** 

|Tiêu chí|Cách tính|Hướng|Nguồn|
|---|---|---|---|
|C1. Uplift trung bình|Trung bình CATE của phân khúc|Max|Mô hình<br>(Thịnh)|
|C2. Độ bất định|Độ lệch chuẩn CATE hoặc độ rộng<br>khoảng tin cậy|Min|Mô hình|
|C3. Tỷ lệ Sleeping<br>dogs|% khách có CATE < 0 (ưu đãi phản<br>tác dụng)|Min|Mô hình|
|C4. Giá trị khách<br>hàng|Chi tiêu trung bình hoặc tần suất mua<br>(từpurchases)|Max|Dữ liệu|
|C5. Chi phí ưu đãi|Số khách × chi phí mỗi ưu đãi|Min|Nhà quản lý<br>nhập|
|C6. Lợi nhuận tăng<br>thêm kỳ vọng|Σ(CATE × biên lợi nhuận) − chi phí|Max|Tính từ C1,<br>C4, C5|



Tránh đếm trùng: C6 phụ thuộc C1 và C5. Nếu dùng C6 thì bỏ C1 hoặc C5, hoặc giảm trọng số của chúng; hội đồng hay hỏi điểm này. 

Hàm ưu tiên gợi ý: tiêu chí liên tục dùng V-shape hoặc Linear. Giá trị mặc định của q, p đặt theo độ lệch chuẩn của tiêu chí, người dùng chỉnh lại được. 

### **Dùng kết quả PROMETHEE để phân bổ** 

- PROMETHEE II cho thứ tự toàn phần: phân bổ ngân sách lần lượt từ phân khúc hạng 1 xuống đến khi hết ngân sách. 

- PROMETHEE I chỉ ra các phân khúc không so sánh được, tức chỗ nhà quản lý cần cân nhắc thêm. 

- PROMETHEE III cho biết phân khúc nào thực chất ngang nhau. 

- Hướng mở rộng nếu còn thời gian: PROMETHEE V đưa ràng buộc ngân sách vào bài toán tối ưu 0-1, chặt chẽ hơn cách phân bổ lần lượt theo hạng. 



<!-- page 3 -->

## **2. Kiến trúc phần mềm Web** 

Hệ thống làm web theo kiến trúc 3 lớp: frontend React, backend FastAPI (Python), cơ sở dữ liệu PostgreSQL 

|Thành phần DSS|Lớp phần mềm|Công nghệ gợi ý|
|---|---|---|
|User Interface|Frontend|React (Vite) + Ant Design/MUI, biểu<br>đồ bằng Plotly hoặc Recharts|
|Model Management|Backend: các<br>module xử lý|FastAPI (Python)|
|Knowledge / Intelligence|Module Causal<br>ML|scikit-uplift, CausalML, EconML|
|Data Management|Cơ sở dữ liệu|PostgreSQL (khi phát triển có thể<br>dùng SQLite)|



Chọn FastAPI vì cùng ngôn ngữ Python với các thư viện ML nên không cần cầu nối, tự sinh tài liệu API (Swagger) và nhẹ hơn Django. Phương án dự phòng nếu trễ tiến độ: frontend bằng Streamlit, nhanh hơn nhưng kém linh hoạt và trông "demo" hơn. Với 5 tháng và 2 người, React + FastAPI vẫn làm kịp. 

### **Các module backend** 

<mark>backend/ ├── data/          # nạp X5, làm sạch, feature engineering (pandas) ├── causal/        # huấn luyện, đánh giá (Qini, AUUC), dự đoán CATE ├── segmentation/  # tạo phân khúc, tổng hợp ma trận quyết định ├── promethee/     # TỰ CÀI ĐẶT PROMETHEE I/II/III, GAIA (numpy) ├── allocation/    # phân bổ theo ngân sách ├── api/           # các endpoint FastAPI └── db/            # models, truy vấn CSDL</mark> Cô muốn nhóm tự cài đặt PROMETHEE, nên không dùng thư viện có sẵn để tính. Kiểm chứng kết quả bằng ví dụ tính tay của Sinh và đối chiếu với phần mềm Visual PROMETHEE (có bản miễn phí cho học thuật). 

### **Hai luồng xử lý tách riêng** 

- Luồng nặng, chạy ngầm, thỉnh thoảng mới chạy: huấn luyện mô hình trên khoảng 200 nghìn khách mất vài phút. Chạy dạng background task, lưu mô hình bằng <mark>joblib,</mark> dự đoán CATE một lần cho toàn bộ khách và lưu vào CSDL. 

- Luồng nhẹ, tương tác thời gian thực: khi nhà quản lý chỉnh trọng số, PROMETHEE chạy trên vài chục phân khúc chỉ mất vài mili giây, nên kết quả cập nhật ngay khi kéo slider. 



<!-- page 4 -->

### **Các bảng CSDL chính** 

|Bảng|Nội dung|
|---|---|
|customers, purchases|Dữ liệu gốc từ X5|
|features|Đặc trưng đã xử lý cho mô hình|
|uplift_models|Phương pháp, tham số, chỉ số đánh giá|
|predictions|client_id, CATE, nhóm khách hàng|
|segments|Phân khúc và giá trị các tiêu chí|
|scenarios|Tiêu chí, trọng số, hàm ưu tiên, q, p, ngân sách|
|results|φ⁺, φ⁻, φ, hạng|



### **Các API chính** 

|Endpoint|Chức năng|
|---|---|
|POST /models/train|Huấn luyện mô hình uplift|
|GET /models/{id}/evaluation|Lấy Qini curve, AUUC|
|GET /segments|Danh sách phân khúc kèm giá trị tiêu chí|
|POST /promethee/run|Nhận cấu hình kịch bản, trả về φ và xếp hạng|
|POST /allocation|Phân bổ theo ngân sách|
|GET /export/{scenario_id}|Xuất danh sách khách hàng ra Excel|



