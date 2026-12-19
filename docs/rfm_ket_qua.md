# Kết quả RFM và phân bổ ưu đãi trên Dunnhumby (tuần 3)

> Sinh tự động bởi `python -m src.model_driven.bao_cao_rfm` ngày 19/12/2026, từ các CSV tổng hợp trong `data/processed/`. Chỉ có số tổng hợp, không có dữ liệu từng hộ.
> Phương pháp: `notes/tuan-3/task-tuan-3.md` mục 3; nguồn RFM: Miglautsch (2000), *Thoughts on RFM scoring* (Thoughts on RFM scoring.md, tr. 68 "Customer quintiles", tr. 71 "Weighting").

## 1. Dữ liệu

- Bản gốc Dunnhumby "The Complete Journey": **2.500 hộ**, **276.484 giỏ hàng**, DAY 1–711; ngày tính RFM `ref` = 712. Hộ chỉ mua 1 lần: 0,12%.
- Số dòng mỗi bảng dùng: `transaction_data` 2.595.732; `campaign_table` 7.208; `campaign_desc` 30; `coupon` 124.548; `coupon_redempt` 2.318; `hh_campaign.csv` (Thịnh) 75.000. Không đọc `causal_data`.

## 2. Ngưỡng ngũ phân vị (P20 / P40 / P60 / P80)

| Biến | P20 | P40 | P60 | P80 |
| --- | --- | --- | --- | --- |
| R (ngày từ lần mua cuối) | 2 | 5 | 10 | 28 |
| F (số giỏ) | 32 | 59 | 99 | 163 |
| M (USD) | 761 | 1.635 | 2.767 | 5.084 |

Điểm 1–5: `1 + searchsorted(cuts, x, side="left")`, giá trị bằng nhau cùng điểm; R đảo chiều (6 − điểm).

## 3. Kiểm chứng trọng số (3 mốc cắt DAY 178, 356, 476 = 25% / 50% / 67% khoảng DAY)

Chỉ số đo sau mốc: AUC phản hồi (hộ được gửi chiến dịch bắt đầu sau mốc có đổi coupon không), AUC còn hoạt động (có mua trong 30 ngày cuối), Spearman với chi tiêu sau mốc. Điểm = trung bình ba chỉ số qua ba mốc.

| Trọng số R:F:M | Hạng / 25 | AUC phản hồi | AUC còn hoạt động | Spearman chi tiêu | Điểm |
| --- | --- | --- | --- | --- | --- |
| Chỉ R | — | 0,591 | 0,699 | 0,510 | 0,600 |
| Chỉ F | — | 0,606 | 0,719 | 0,596 | 0,641 |
| Chỉ M | — | 0,673 | 0,711 | 0,734 | 0,706 |
| 1:1:3 | 1/25 | 0,681 | 0,737 | 0,737 | 0,718 |
| 1:1:1 | 12/25 | 0,664 | 0,742 | 0,705 | 0,704 |
| 3:2:1 | 24/25 | 0,646 | 0,739 | 0,663 | 0,683 |

Top 5 / 25 bộ: 1:1:3 (0,7183), 2:1:3 (0,7152), 1:1:2 (0,7150), 1:2:3 (0,7120), 2:2:3 (0,7115). **1:1:3 xếp 1/25**; 3:2:1 (trọng số Miglautsch nêu, tr. 71) xếp 24/25.

## 4. Số lần đảo thứ tự phản hồi theo số hạng k

| k | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Đảo thứ tự phản hồi (cộng 3 mốc) | 0 | 0 | 1 | 2 | 4 | 5 | 6 | 6 |
| Đảo thứ tự chi tiêu (cộng 3 mốc) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Tỷ lệ phản hồi theo hạng với k = 5 (thấp → cao): mốc 178: 13,4% / 17,7% / 17,1% / 26,7% / 42,3%; mốc 356: 6,5% / 12,0% / 15,1% / 23,7% / 45,3%; mốc 476: 0,0% / 5,2% / 12,9% / 22,0% / 40,2%.

## 5. Năm hạng RFM (S = R + F + 3M, hạng = ⌊S/5 + 0,5⌋)

| Hạng | Số hộ | % hộ | % doanh thu | R trung vị (ngày) | F trung vị (giỏ) | M trung vị (USD) | Số cặp được gửi | p_redeem |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5 Kim cương | 384 | 15,4% | 42,9% | 2,0 | 227,5 | 7.906 | 2.819 | 17,6% |
| 4 Vàng | 601 | 24,0% | 32,0% | 4,0 | 133,0 | 3.918 | 2.842 | 10,4% |
| 3 Bạc | 587 | 23,5% | 16,1% | 7,0 | 76,0 | 2.121 | 1.240 | 7,0% |
| 2 Đồng | 535 | 21,4% | 7,2% | 13,0 | 40,0 | 1.078 | 285 | 3,9% |
| 1 Ngủ đông | 393 | 15,7% | 1,8% | 47,0 | 18,0 | 351 | 22 | 0,0% |

p_redeem = tỷ lệ cặp (hộ, chiến dịch) trong `campaign_table` mà hộ đổi ≥ 1 coupon của chiến dịch đó.

## 6. Mệnh giá coupon thật đã đổi

- Khớp được **1.277/2.318 lượt đổi (55,1%)** (nối `coupon_redempt` → `coupon` → dòng giao dịch cùng hộ, DAY, sản phẩm, `COUPON_DISC` < 0 ở bản gốc).
- Đối chiếu `unmatched_diagnosis.csv` của Thịnh: 1.041 lượt không khớp (= 2.318 − 1.277 = 1.041, **trùng khớp**). Trong đó nhóm C (mua đúng sản phẩm nhưng COUPON_DISC = 0) 726, nhóm D (không mua sản phẩm của coupon, dòng khác cùng ngày có giảm) 293, nhóm F 22.
- 6 mệnh giá phổ biến nhất: 1,00 USD (55,6%); 0,50 USD (15,8%); 2,00 USD (6,0%); 0,75 USD (5,7%); 1,50 USD (3,6%); 0,55 USD (2,5%).
- **P10 / P50 / P95 = 0,50 / 1,00 / 2,00 USD** (quantile `nearest`). Lượt đổi có mệnh giá trên P95: 1,6%.

## 7. Phân bổ gói theo hạng

| Hạng | Giá trị mục tiêu (USD) | Gói (USD) | Gói khi uplift > 0 (USD) | p_redeem_cost | Chi phí kỳ vọng c (USD/hộ) |
| --- | --- | --- | --- | --- | --- |
| 5 Kim cương | 3,727 | 2,00 | 2,00 | 17,6% | 0,3519 |
| 4 Vàng | 1,847 | 2,00 | 2,00 | 10,4% | 0,2076 |
| 3 Bạc | 1,000 | 1,00 | 1,00 | 7,0% | 0,0702 |
| 2 Đồng | 0,508 | 0,50 | 0,50 | 3,9% | 0,0193 |
| 1 Ngủ đông | 0,166 | 0,00 | 0,50 | 3,9% | 0,0193 |

Mục tiêu = P50 × median(M hạng t) / median(M hạng 3); làm tròn log về {P10, P50, P95}; < P10/2 → 0. Hạng có < 50 cặp được gửi mượn p_redeem của hạng liền trên.

## 8. Quy hoạch tuyến tính ở ngân sách mặc định

Mô hình uplift: DR-learner (`MODEL = "dr"`), uplift = chi tiêu tăng thêm USD/tuần cho một chiến dịch TypeA giả định. PROMETHEE II trên 1.371 hộ (chỉ hộ trong vùng overlap của phần A, `CHI_HO_OVERLAP`), tiêu chí uplift (max), S (max), c_i (min), trọng số 0,50/0,25/0,25. **B = 43,18 USD** = 50% tổng c_i của 786 hộ có uplift > 0.

| Hạng | Số hộ | Uplift > 0 | Được gửi (x > 0) | Chi phí kỳ vọng (USD) | Uplift kỳ vọng (USD/tuần) |
| --- | --- | --- | --- | --- | --- |
| 5 Kim cương | 68 | 16 | 6 | 2,11 | 184,4 |
| 4 Vàng | 416 | 251 | 126 | 26,16 | 2.348,4 |
| 3 Bạc | 575 | 366 | 200 | 14,03 | 1.533,2 |
| 2 Đồng | 306 | 149 | 46 | 0,89 | 234,8 |
| 1 Ngủ đông | 6 | 4 | 0 | 0,00 | 0,0 |
| **Tổng** | 1.371 | 786 | 378 | 43,18 | 4.300,8 |

Dùng 100,0% ngân sách; 1 hộ có x phân số (nghiệm knapsack phân số).

Độ nhạy (`sensitivity_summary.csv`):

| Kịch bản | B (USD) | Số hộ gửi | % B đã dùng | Uplift kỳ vọng (USD/tuần) | Jaccard với mặc định |
| --- | --- | --- | --- | --- | --- |
| MẶC ĐỊNH | 43,18 | 378 | 100,0% | 4.301 | 1,00 |
| B = 10% tổng c_i | 8,64 | 150 | 100,0% | 1.420 | 0,40 |
| B = 25% tổng c_i | 21,59 | 237 | 100,0% | 2.862 | 0,63 |
| B = 75% tổng c_i | 64,78 | 538 | 100,0% | 5.019 | 0,70 |
| B = 100% tổng c_i | 86,37 | 584 | 83,0% | 5.135 | 0,65 |
| trọng số bằng nhau (1, 1, 1) | 43,18 | 399 | 100,0% | 4.174 | 0,85 |
| trọng số uplift 0.7 (0.7, 0.15, 0.15) | 43,18 | 364 | 100,0% | 4.355 | 0,88 |
| trọng số S 0.5 (0.25, 0.5, 0.25) | 43,18 | 313 | 100,0% | 3.857 | 0,66 |
| trọng số chi phí 0.5 (0.25, 0.25, 0.5) | 43,18 | 578 | 100,0% | 3.751 | 0,51 |
| trọng số chỉ uplift (1, 0, 0) | 43,18 | 357 | 100,0% | 4.357 | 0,80 |
| mô hình x (cùng B) | 43,18 | 470 | 100,0% | 1.750 | 0,32 |

Đánh giá mô hình uplift (phần A, phương án chính: TypeA + vùng overlap, out-of-fold, `results.csv`): Qini hiệu chỉnh AIPW X-learner 0,488, DR-learner 1,078 [KTC 95% 0,05; 2,15], ngẫu nhiên 0,245 (USD/tuần). Qini thô (chưa hiệu chỉnh) vẫn âm, xem mục 9.

## 9. Khác biệt so với số tham chiếu 84.51° và câu hỏi còn mở

| Chỉ số | 84.51° (tham chiếu) | Bản gốc (lần chạy này) |
| --- | --- | --- |
| Số hộ / số giỏ | 2.469 / 155.848 | 2.500 / 276.484 |
| Hộ chỉ mua 1 lần | 1,3% | 0,12% |
| Ngưỡng R (ngày) | 2 / 5 / 11 / 26 | 2 / 5 / 10 / 28 |
| Ngưỡng F (giỏ) | 16 / 32 / 55 / 95 | 32 / 59 / 99 / 163 |
| Ngưỡng M (USD) | 357 / 872 / 1.628 / 2.986 | 761 / 1.635 / 2.767 / 5.084 |
| Số hộ hạng 5→1 | 383 / 598 / 557 / 521 / 410 | 384 / 601 / 587 / 535 / 393 |
| p_redeem hạng 5→1 | 17,1% / 10,9% / 6,4% / 3,2% / 0,0% | 17,6% / 10,4% / 7,0% / 3,9% / 0,0% |
| Lượt đổi khớp được | 986/2.102 (46,9%) | 1.277/2.318 (55,1%) |
| P10 / P50 / P95 (USD) | 0,50 / 1,00 / 2,00 | 0,50 / 1,00 / 2,00 |
| Gói hạng 5→1 (USD) | 2,0 / 2,0 / 1,0 / 0,5 / 0,0 | 2,0 / 2,0 / 1,0 / 0,5 / 0,0 |
| Hạng của 1:1:3 / 3:2:1 | 1 / 24 | 1 / 24 |
| Đảo thứ tự k = 3..10 | 0, 0, 0, 1, 1, 1, 6, 5 | 0, 0, 1, 2, 4, 5, 6, 6 |

Nhận xét:
- Bản gốc có nhiều giỏ hơn (276 nghìn so với 156 nghìn) và gần như không có hộ mua 1 lần, nên ngưỡng F, M cao hơn
  khoảng 2 lần; ngưỡng R gần giống. Số hộ mỗi hạng và p_redeem **rất gần**; ba mức ưu đãi và gói theo hạng **trùng** bản 84.51°.
- Tỷ lệ khớp mệnh giá cao hơn (55% so với 47%); số lượt không khớp trùng đúng chẩn đoán của Thịnh.

Câu hỏi còn mở (chi tiết trong `notes/tuan-3/bao-cao-chay-tu-dong.md`):
1. **k = 5 có 1 lần đảo thứ tự** phản hồi (mốc DAY 178: hạng 3 phản hồi 17,1% < hạng 2 17,7%, chênh 0,6 điểm %);
   bản 84.51° không đảo ở k = 5. Phương pháp giữ 5 hạng theo task; cần cô/nhóm xác nhận có chấp nhận được không.
2. Qini thô âm do dữ liệu quan sát (gửi không ngẫu nhiên). Đã đổi sang Qini hiệu chỉnh AIPW, chỉ học trên TypeA,
   vùng overlap (`notes/thay-doi-phan-A-tuan-3.md` mục 4-5); hộ ngoài vùng overlap được chấm uplift (ngoại suy) nhưng không được đưa vào PROMETHEE / LP (`CHI_HO_OVERLAP = True`).
3. Uplift đo bằng chi tiêu (doanh thu), chi phí bằng mệnh giá coupon kỳ vọng: hai đơn vị khác nhau (doanh thu so với
   chi phí), chưa trừ giá vốn. Nếu cần ROI thì phải có biên lợi nhuận.
4. Ngân sách B mặc định (50% tổng c_i) là đề xuất; với B = 100%, LP chỉ dùng khoảng 83% vì không chọn hộ có φ ≤ 0
   (giống câu hỏi Q4 trong `notes/cau-hoi-mo.md`).
