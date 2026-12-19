# Câu hỏi mở

> Lập ngày 11/12/2026, khi tổng hợp ghi chú tuần 1. Cập nhật file này khi có câu trả lời: ghi ngày và người chốt, rồi chuyển kết quả vào file chủ đề tương ứng.
> Viết tắt: [Sinh], [W1] = `bao cao week1`, [KLC] = kết luận chung. Chi tiết của từng câu xem ở [promethee.md](promethee.md), [causal-ml-uplift.md](causal-ml-uplift.md), [dss-hybrid.md](dss-hybrid.md).

## A. Cần nhóm chốt (ảnh hưởng đến cả thiết kế)

**Q1. Bộ dữ liệu chính là Starbucks hay X5?**
- [KLC] thiết kế toàn bộ cho X5: CSDL, API, phương án.
- [Sinh] và [W1] chọn Starbucks làm chính, X5 dùng để đối chiếu.
- Nếu chọn Starbucks thì phải sửa CSDL và API trong [KLC].

**Q2. Phương án của PROMETHEE là gì?**
- Hai lựa chọn: *phân khúc* (theo [KLC]) hoặc *(phân khúc × ưu đãi)* (theo [Sinh]).
- Câu trả lời phụ thuộc Q1.
- Cần chốt thêm cách tạo phân khúc. Các đề xuất hiện có: tuổi × thu nhập ([Sinh], tr. 11); uplift × RFM hoặc phân cụm ([KLC], tr. 2); Uplift Tree ([W1], tr. 8). 💡 Claude bổ sung một lựa chọn nữa: policy tree (Langen-Huber, tr. 19–20).
- Cần chốt số phân khúc.

**Q3. PROMETHEE V là phần chính hay chỉ là hướng mở rộng?**
- [Sinh] (tr. 10) coi là phần chính; [KLC] (tr. 2) coi là mở rộng.
- 💡 Claude đề xuất đưa vào phần chính. Lý do: phân bổ lần lượt theo hạng bỏ qua chi phí, trong khi bài toán 0–1 nhỏ giải gần như tức thì.

**Q4. Trong PROMETHEE V, xử lý các phương án có $\phi<0$ thế nào?**
- Vì $\sum\phi=0$, bài toán $\max\sum\phi x$ không bao giờ chọn phương án có $\phi<0$, kể cả khi ngân sách còn thừa (xem [promethee.md](promethee.md) mục 6).
- Các hướng có thể chọn: so sánh với phương án "Không tặng" của từng phân khúc; thêm ràng buộc tiêu tối thiểu một phần ngân sách; hoặc chấp nhận hành vi này và giải thích trong báo cáo.

**Q5. Có xét bộ dữ liệu Kaggle "predicting-coupon-redemption" của Langen-Huber không?**
- Đây là dữ liệu bán lẻ thật, có nhiều loại coupon, và đã có kết quả công bố để đối chiếu.
- Điểm yếu: dữ liệu quan sát, không phải RCT.
- [W1] nói đã khảo sát 8 bộ nhưng chỉ liệt kê 4. Bốn bộ còn lại là gì, và vì sao loại?

**Q6. X5 có phát liên lạc ngẫu nhiên không?**
- [W1] tự mâu thuẫn: tr. 3 viết "RCT như X5", còn tr. 6 ghi "chưa xác nhận".
- Cần tìm mô tả chính thức của cuộc thi.
- Câu hỏi tương tự cho Starbucks: cách phát ưu đãi trong trình mô phỏng có ngẫu nhiên không?

**Q7. Chốt bộ tiêu chí.**
- Hiện có ba phiên bản: 5 tiêu chí ([Sinh], tr. 9), 6 tiêu chí ([KLC], tr. 2) và 4 tiêu chí ([W1], tr. 8).
- Có dùng "giá trị khách" (C4 của [KLC]) và "độ khó" (C5 của [Sinh]) không?
- Có dùng C6 "lợi nhuận tăng thêm" không? Dùng thì phải bỏ C1 hoặc C5 để tránh đếm trùng.
- Biến kết quả $Y$ là gì: chi tiêu, tỷ lệ hoàn thành ưu đãi, hay cả hai? [W1] (tr. 7) có nhắc "uplift chi tiêu" và "uplift tỷ lệ mua"; nếu dùng cả hai thì sẽ thành hai tiêu chí.
- 💡 Đưa C1 (GATE, tính trên mỗi khách) và C4 (chi phí, tính trên tổng phân khúc) về cùng một cơ sở.

**Q8. Định nghĩa tỷ lệ Sleeping Dogs.**
- Có hai cách đếm: khách có $\widehat{\text{CATE}}<0$ theo ước lượng điểm, hoặc chỉ khách có cận trên KTC < 0.
- 💡 Cách thứ nhất bị thổi phồng do nhiễu ước lượng.

**Q9. Phân công.**
- `bao cao week1` không ghi tên tác giả. Bảng tiêu chí trong [KLC] ghi "Mô hình (Thịnh)".
- Có phải Thịnh phụ trách causal ML, còn Sinh phụ trách PROMETHEE và giao diện không? Nếu đúng thì ghi vào CLAUDE.md.

## B. Cần hỏi cô

**Q10. PROMETHEE III.** Cô có tài liệu gốc không? Có thể là Brans, Mareschal & Vincke (1984), hoặc sách *PROMETHEE-GAIA* (Brans & Mareschal, 2002). Chương trong bộ tài liệu không trình bày phần này (promethee.pdf, tr. 168). Cần nguồn để chốt định nghĩa $\sigma$, tâm khoảng và giá trị $\alpha$ mặc định.
- *Cập nhật 11/12/2026 (Sinh):* code tạm dùng mặc định `kieu_sigma="n-1"`: tâm khoảng là $\phi(a)$, $\sigma$ tính trên $n-1$ phương án kia. Có tùy chọn `kieu_sigma="n"` theo cách ghi trong [promethee.md](promethee.md) mục 4. **Cần đối chiếu bài gốc Brans, Mareschal & Vincke (1984)** để chốt một trong hai cách. Trên ví dụ tay 4 phương án, hai cách cho cùng kết luận.

**Q11. Phạm vi "tự cài đặt PROMETHEE"** ([KLC], tr. 3):
- Chỉ phần flow và ranking, hay cả GAIA (PCA)?
- Bài toán 0–1 của PROMETHEE V có được dùng solver có sẵn (PuLP, OR-Tools) không?

**Q12. Có cần hỗ trợ nhiều nhà quản lý cùng quyết định (PROMETHEE GDSS, promethee.pdf, tr. 183–186) không?** Hay chỉ cần một người dùng?

**Q13. Thứ tự ưu tiên giữa các bộ dữ liệu:** cô muốn dữ liệu thật (X5, Kaggle) hay chấp nhận dữ liệu mô phỏng (Starbucks) làm dữ liệu chính?

## C. Cần tìm thêm nguồn (chưa có trong `references/`)

**Q14.** Nguồn cho mô hình DSS gồm 5 thành phần ([W1], tr. 1). Mô hình này không có trong iDSS; có thể lấy từ Turban et al.

**Q15.** Nguồn cho phân loại Persuadables / Sure Things / Lost Causes / Sleeping Dogs ([W1], tr. 3).

**Q16.** Nguồn cho các meta-learner (S, T, X, DR), Class Transformation, Uplift Tree/Forest và định nghĩa Qini/AUUC. Gợi ý: các tài liệu [1], [10], [15] trong danh mục tham khảo của Albert-Goldenberg.

**Q17.** Nguồn cho bảng so sánh ELECTRE và PROMETHEE, và cách phân loại MCDA thành trường phái "hàm giá trị" và "outranking" ([Sinh], tr. 4).

**Q18.** Nguồn về kiến trúc web cho DSS. Đây là yêu cầu số 3 của cô, và INDEX mục 4 đã ghi là lỗ hổng.

**Q19.** Kiểm tra lại bảng so sánh thư viện ([W1], tr. 4–5) trên tài liệu chính thức: giấy phép của EconML; Qini trong EconML (`econml.validate`); Causal Forest và Qini/AUUC trong CausalML.

**Q20.** Visual PROMETHEE có bản miễn phí cho học thuật không ([KLC], tr. 3)? Cần biết để dùng phần mềm này kiểm chứng phần tự cài đặt.

## D. Tuần 3 (Dunnhumby + RFM, 18/12/2026)

Câu hỏi mới phát sinh khi chuyển sang Dunnhumby: xem `notes/tuan-3/gia-dinh-va-cau-hoi.md` (mục "Câu hỏi mở") và
`notes/thay-doi-phan-A-tuan-3.md` (mục 3, câu hỏi cho Thịnh). Q1 (bộ dữ liệu) đã được cô trả lời: dùng Dunnhumby.
Q2 (phương án PROMETHEE): tuần 3 dùng phương án = từng hộ, phân khúc = 5 hạng RFM.
