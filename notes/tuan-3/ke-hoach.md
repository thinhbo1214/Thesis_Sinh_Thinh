# Kế hoạch tuần 3: Dunnhumby + RFM (Giai đoạn 0)

> Viết 18/12/2026 khi chạy tự động. Nhánh `tuan-3-dunnhumby` tạo từ `main` (8aa9d31).
> Các quyết định tự chọn và lý do: xem [gia-dinh-va-cau-hoi.md](gia-dinh-va-cau-hoi.md).

## 1. Khảo sát hiện trạng

### 1.1 Chỗ dùng X5 (sẽ đưa ra khỏi luồng chính)

| File | Dùng X5 thế nào |
| --- | --- |
| `src/data_driven/features.py` | đọc `purchases.csv`, `clients.csv`, `uplift_train.csv`; khóa `client_id`; ghi `features.parquet` |
| `src/data_driven/run.py` | đọc `features.parquet` + `uplift_train.csv` (`treatment_flg`, `target`), `assert len(df) == 200_039`; ghi `predictions.csv` (`client_id`) |
| `src/model_driven/offers.py` | 3 gói GIẢ ĐỊNH 5.000 / 10.000 / 20.000đ, hệ số `k = (chi phí/10.000)^γ` |
| `src/model_driven/alternatives.py` | `KMeans(n_clusters=10)` trên 8 đặc trưng X5 (`N_SEGMENTS = 10`), ghi `client_segments.csv` (`client_id`) |
| `src/model_driven/select_offer.py` | PROMETHEE trên 30 phương án (phân khúc × gói) |
| `src/model_driven/allocate.py` | MILP 0/1 theo phân khúc, `B_MAC_DINH = 500_000_000` đồng |
| `src/model_driven/sensitivity.py` | đổi γ, α, mô hình trên 10 phân khúc |
| `src/config.py` | `CHI_PHI_CHUAN = 10_000`, `GAMMA` |
| `src/paths.py` | chú thích "dữ liệu gốc X5" |
| `data/processed/*.csv` (đang commit) | kết quả X5 tuần 2: offers, alternatives, segments, ranking, profile, allocation, sensitivity... |

Chỗ tạo 10 nhóm: duy nhất `alternatives.py` (`KMeans`, `N_SEGMENTS = 10`). Chỗ có 5k/10k/20k: `offers.py`, `config.py`
(`CHI_PHI_CHUAN`), `allocate.py`/`sensitivity.py` (ngân sách đồng). `tests/test_promethee.py` không phụ thuộc X5.

### 1.2 Mười file của Thịnh (`data/interim/dunnhumby_thinh/`)

Đã đọc từng file và **tái tạo lại từ dữ liệu gốc** trên mẫu 300 dòng (khớp 100% mọi cột kiểm tra).

| File | Dòng × cột | Khóa | Nội dung suy ra | Dùng vào đâu |
| --- | --- | --- | --- | --- |
| `hh_campaign.csv` | 75.000 × 30 | (HOUSEHOLD_KEY, CAMPAIGN) = 2.500 hộ × 30 chiến dịch | Bảng hộ–chiến dịch cho uplift: `TREATED` (=1 nếu có trong campaign_table, đúng 7.208 dòng), kết quả trong cửa sổ [START_DAY, END_DAY]: `SPEND`, `BASKETS`, `SPEND_PER_WEEK = SPEND/(WINDOW_DAYS/7)`, `COUPON_PRODUCT_SPEND`, `REDEEMED`; đặc trưng trước chiến dịch `PRE_*` trên **56 ngày** trước START_DAY (`DAY < START_DAY`), `PRE_RECENCY`, `PAST_CAMPAIGNS` (số chiến dịch đã gửi có START_DAY < START), `PAST_REDEMPTIONS` (lượt đổi có DAY < START), `OTHER_ACTIVE_CAMPAIGNS` (chiến dịch khác của hộ chồng cửa sổ), nhân khẩu học `DEMO_*` (32% dòng có) | **Đầu vào phần A** (chọn bản này) |
| `hh_campaign_pre112.csv` | 75.000 × 30 | như trên | Giống hệt `hh_campaign.csv` trừ 6 cột `PRE_SPEND, PRE_BASKETS, PRE_AVG_BASKET, PRE_DISTINCT_PRODUCTS, PRE_COUPON_PRODUCT_SPEND, PRE_DISCOUNT_SHARE` tính trên **112 ngày** | Không dùng (xem quyết định D2) |
| `campaign_cost.csv` | 30 × 12 | CAMPAIGN | Chi phí từng chiến dịch, bản đầu: tổng COUPON_DISC/MATCH_DISC của lượt đổi khớp được, chi phí / hộ được gửi, / lượt đổi, số lượt không khớp | Đối chiếu |
| `campaign_cost_simple.csv` | 30 × 10 | CAMPAIGN | Bản "simple": mệnh giá trung bình mỗi lượt đổi khớp được × số lượt đổi / số hộ được gửi | Đối chiếu |
| `campaign_cost_v2.csv` | 30 × 15 | CAMPAIGN | Bản mới nhất: khớp 4 mức (L1 cùng ngày cùng SP, L4 nới lỏng…; L2, L3 = 0), `UNMATCHED`, `COST_PER_TARGETED` và bản điền khuyết `_IMPUTED`, chi phí nhà bán lẻ (COUPON_MATCH_DISC) | **Bản dùng để đối chiếu chi phí** (`_v2` mới nhất) |
| `campaign_type_cost*.csv` (3 bản) | 3 × 4–8 | CAMPAIGN_TYPE | Gộp 3 bản trên theo TypeA/B/C. v2: chi phí / cặp được gửi A 0,44 – B 0,21 – C 0,16 USD; tỷ lệ khớp A 83% – B 96% – C 90% | Đối chiếu trong `docs/rfm_ket_qua.md` |
| `priceProduct.csv` | 91.959 × 7 | PRODUCT_ID | Giá kệ (mode / min / max), giá trả trung bình, số giao dịch, số lượng của từng sản phẩm | Không bắt buộc; không dùng |
| `unmatched_diagnosis.csv` | 7 × 6 | GROUP | Chẩn đoán 1.041 lượt đổi không khớp ở mức L1: nhóm C (mua đúng SP nhưng COUPON_DISC = 0) 726, nhóm D (không mua SP của coupon, dòng khác cùng ngày có giảm) 293, F 22 | Đối chiếu tỷ lệ khớp ở mục 3.2 |

Bảng gốc: `transaction_data` 2.595.732 dòng, 2.500 hộ, 276.484 giỏ, DAY 1–711; `COUPON_DISC` ∈ [−55,93; 0] (36.422 dòng < 0);
`campaign_table` 7.208; `campaign_desc` 30; `coupon` 124.548; `coupon_redempt` 2.318; `hh_demographic` 801 hộ.

Lưu ý thiết kế từ khảo sát:
- `REDEEMED` của nhóm không được gửi luôn = 0 (không thể đổi coupon chưa nhận) → uplift theo REDEEMED chỉ là P(đổi | được gửi), không phải tác động nhân quả. Vì vậy kết quả Y cho phần A là **chi tiêu**.
- Việc gửi chiến dịch **không ngẫu nhiên** (TypeA nhắm 32% hộ, TypeB/C 4–6%) → dữ liệu quan sát; dựa vào đặc trưng trước chiến dịch để hiệu chỉnh (propensity trong X/DR-learner).
- Mỗi hộ có 30 dòng → chia fold theo **hộ** để không rò rỉ giữa fold.

## 2. File thêm / sửa / chuyển

| Giai đoạn | File | Việc |
| --- | --- | --- |
| 1 | `src/paths.py` | thêm `DATA_DUNNHUMBY`, `DATA_THINH`, `DATA_HO` (= `data/processed/ho/`, kết quả từng hộ, gitignore) |
| 1 | `src/config.py` | xóa `CHI_PHI_CHUAN`, `GAMMA`; thêm tham số RFM, uplift, PROMETHEE, LP, kiểm chứng |
| 1 | `src/dunnhumby.py` (mới) | loader: dtypes gọn, chỉ đọc cột cần, đổi dấu giảm giá sang dương |
| 1 | `.gitignore` | `data/raw/dunnhumby/`, `data/interim/`, `data/processed/ho/` |
| 1 | `archive/x5_tuan2/` (mới) | chuyển code B, C cũ (`offers.py`, `select_offer.py`, bản cũ của `alternatives.py`, `allocate.py`, `sensitivity.py`, `features.py`, `run.py`) và các CSV X5 đang commit trong `data/processed/` ra đây; **không xóa** dữ liệu X5 trong `data/raw/` |
| 2 | `src/model_driven/rfm.py` (mới) | port `rfm_segmentation_tham_khao.py`: chấm điểm, xếp hạng, mức ưu đãi, phân bổ gói, chi phí, kiểm chứng; CLI ghi `offer_levels.csv`, `tier_summary.csv`, `ho/rfm.csv` |
| 2 | `tests/test_rfm.py` (mới) | các test ở mục 5.2 của task |
| 3 | `src/data_driven/features.py` | đầu vào → `hh_campaign.csv` + RFM tại START_DAY; thêm bảng chấm điểm tại ngày `ref` (tái tạo công thức `PRE_*` của Thịnh) |
| 3 | `src/data_driven/run.py` | đầu vào/ra Dunnhumby; giữ X-learner, DR-learner, response, ngẫu nhiên, 5 fold, Qini, bootstrap; thêm bước fit toàn bộ → `ho/hh_uplift.csv` |
| 3 | `notes/thay-doi-phan-A-tuan-3.md` (mới) | ghi mọi thay đổi để Thịnh review |
| 4 | `src/model_driven/promethee.py` | giữ nguyên công thức; chỉ **vector hóa** ma trận quan hệ I/III (kết quả như cũ) để chạy được với ~2.500 phương án |
| 4 | `src/model_driven/alternatives.py` | viết lại: phương án = từng hộ, tiêu chí uplift / S / c_i |
| 4 | `src/model_driven/rank_households.py` (mới, thay `select_offer.py`) | PROMETHEE I/II/III trên từng hộ |
| 4 | `src/model_driven/allocate.py` | viết lại: LP liên tục `max Σφx`, `Σcx ≤ B`, `0 ≤ x ≤ 1`, `x = 0` nếu uplift ≤ 0 |
| 4 | `src/model_driven/sensitivity.py` | viết lại: độ nhạy theo B, trọng số tiêu chí, mô hình DR |
| 5 | `docs/rfm_ket_qua.md` (mới) | số tổng hợp mục 6 của task |
| 6 | `src/run_all.py` (mới) | một lệnh chạy cả luồng |
| 6 | `docs/luong_he_thong.md`, `CLAUDE.md`, `requirements.txt` | cập nhật |

## 3. PROMETHEE: chuyển từ (phân khúc × gói) sang từng hộ

Code tuần 2 xếp hạng **30 phương án (phân khúc, gói)** rồi chọn 1 gói cho mỗi phân khúc. Tuần 3:
- **Gói không còn do PROMETHEE chọn** mà do RFM (mục 3.3 task): gói của hộ = gói của hạng. Nên chỉ còn một chiều phương án: **mỗi hộ một phương án** (2.500 hộ).
- Ma trận đánh giá n × 3: `uplift` (max, từ phần A), `S` (max, điểm RFM), `c_i` (min, chi phí kỳ vọng).
- Thư viện `promethee.py` giữ nguyên (`chay_promethee`), chỉ vector hóa hai ma trận quan hệ (đang lặp Python n² lần,
  với n = 2.500 là 6,25 triệu lần gọi). Ma trận P, π cỡ 2.500² ≈ 50 MB mỗi ma trận → chạy được.
- PROMETHEE I/III: không ghi mọi cặp (≈ 3,1 triệu cặp) ra file; ghi bảng tổng hợp số cặp P / I / R theo cặp hạng.
- φ (luồng ròng PROMETHEE II) của từng hộ đi vào LP.
- Hàm ưu tiên và trọng số đặt trong `config.py`, ngưỡng tính theo độ lệch chuẩn của từng tiêu chí (giống tuần 2).

## 4. Luồng mới

```
data/raw/dunnhumby ──► rfm.py (hạng, gói, c_i) ─────────────────────────┐
        │                                                               ▼
data/interim/hh_campaign.csv ──► features.py (+RFM tại START_DAY) ──► run.py (uplift từng hộ)
                                                                        ▼
                         alternatives.py (uplift, S, c_i) ──► rank_households.py (PROMETHEE, φ)
                                                                        ▼
                                              allocate.py (LP, B) ──► sensitivity.py
```
