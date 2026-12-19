"""Cấu hình chung cho toàn luồng (tuần 3: Dunnhumby + RFM).

Mọi tham số của luồng chính đặt ở đây; script có thể ghi đè một số giá trị bằng tham số dòng lệnh.
Lý do chọn từng giá trị: notes/tuan-3/gia-dinh-va-cau-hoi.md.
"""

SEED = 42

# ---------------------------------------------------------------- RFM (mục 3.1, Miglautsch 2000)
WEIGHTS = (1, 1, 3)          # trọng số R : F : M; S = R + F + 3M (đã kiểm chứng, xem docs/rfm_ket_qua.md)
QUINTILES = (0.2, 0.4, 0.6, 0.8)
TIER_NAMES = {5: "Kim cương", 4: "Vàng", 3: "Bạc", 2: "Đồng", 1: "Ngủ đông"}

# ---------------------------------------------------------------- Mức ưu đãi (mục 3.2 - 3.3)
OFFER_QUANTILES = {"low": 0.10, "mid": 0.50, "high": 0.95}  # P10 / P50 / P95 mệnh giá coupon thật đã đổi
ANCHOR_TIER = 3              # hạng neo nhận mức P50
ZERO_BELOW_LOW_RATIO = 0.5   # mục tiêu < P10 * 0.5 -> gói 0 (không gửi)
MIN_PAIRS = 50               # hạng có ít hơn số cặp (hộ, chiến dịch) này mượn p_redeem của hạng liền trên

# ---------------------------------------------------------------- Kiểm chứng (mục 4)
VALIDATION_CUTS = (0.25, 0.50, 0.67)  # mốc cắt theo tỷ lệ khoảng DAY
ACTIVE_DAYS = 30                       # "còn hoạt động" = có mua trong 30 ngày cuối dữ liệu
WEIGHT_GRID = (1, 2, 3)                # lưới trọng số (1..3)^3, bỏ bộ là bội số -> 25 bộ
N_TIERS_RANGE = range(3, 11)           # số hạng k = 3..10

# ---------------------------------------------------------------- Phần A: uplift (Thịnh)
# Mô hình uplift dùng cho phần B, C: "x" = X-learner (cột uplift_x), "dr" = DR-learner (cột uplift_dr).
# Tuần 2 (X5) chốt X-learner. 19/12/2026 đổi sang DR-learner trên Dunnhumby: ở phương án chính của run.py
# (TypeA + vùng overlap), DR là mô hình duy nhất có Qini hiệu chỉnh AIPW > 0 với KTC không chứa 0
# (xem notes/thay-doi-phan-A-tuan-3.md mục 5, data/processed/results.csv).
MODEL = "dr"
MODEL_TEN = {"x": "X-learner", "dr": "DR-learner"}
UPLIFT_COL = {"x": "uplift_x", "dr": "uplift_dr"}
OUTCOME = "SPEND_PER_WEEK"   # kết quả Y: chi tiêu USD/tuần trong cửa sổ chiến dịch (REDEEMED của nhóm chứng luôn = 0)
PRE_WINDOW_DAYS = 56         # cửa sổ PRE_* của Thịnh (hh_campaign.csv)
# Chiến dịch GIẢ ĐỊNH dùng để chấm uplift cho từng hộ tại ngày ref = DAY lớn nhất + 1
SCORING_CAMPAIGN_TYPE = "TypeA"
SCORING_OTHER_ACTIVE = 0
# Phương án chính của run.py (19/12/2026): chỉ học trên chiến dịch cùng loại với chiến dịch chấm điểm, bỏ cặp ngoài
# vùng overlap, bootstrap theo hộ. `python -m src.data_driven.run --toan-bo` chạy lại mốc cũ (mọi chiến dịch,
# không cắt, min_propensity 0,02) để so sánh; mốc này không ghi hh_uplift.csv / promethee_matrix.csv.
UPLIFT_LOAI_CD = (SCORING_CAMPAIGN_TYPE,)  # loại chiến dịch dùng để học; None = mọi loại
UPLIFT_CAT_E = 0.05          # giữ cặp có propensity out-of-fold trong [0,05; 0,95]; None = không cắt
UPLIFT_MIN_PROPENSITY = 0.05 # min_propensity của DR-learner và mức cắt e trong Qini hiệu chỉnh
BOOTSTRAP_THEO_HO = True     # bootstrap lấy mẫu lại theo hộ (mỗi hộ nhiều dòng), không theo dòng

# Bước 6 (19/12/2026): chỉ hộ có trong_overlap = True trong hh_uplift.csv (propensity với chiến dịch giả định trong
# [UPLIFT_CAT_E; 1 - UPLIFT_CAT_E]) mới thành phương án cho PROMETHEE / LP; uplift của hộ ngoài vùng là ngoại suy.
# RFM, hạng, gói và p_redeem vẫn tính trên mọi hộ. False = dùng mọi hộ như trước.
CHI_HO_OVERLAP = True

# ---------------------------------------------------------------- Phần B: PROMETHEE trên từng hộ
PROMETHEE_CRITERIA = ["uplift", "S", "chi_phi"]
PROMETHEE_HUONG = ["max", "max", "min"]
PROMETHEE_W = [0.5, 0.25, 0.25]
# Hàm ưu tiên. Ngưỡng ghi dạng "x_std" = x lần độ lệch chuẩn của tiêu chí (tính lúc chạy), hoặc số tuyệt đối.
PROMETHEE_HAM = [
    {"loai": "linear", "q": "0.1_std", "p": "1_std"},  # uplift (USD/tuần)
    {"loai": "linear", "q": 1, "p": 5},                # S: lệch 1 điểm coi như ngang, 5 điểm (một hạng) = hơn hẳn
    {"loai": "v_shape", "p": "1_std"},                 # chi phí kỳ vọng c_i (USD)
]
ALPHA = 0.15                 # PROMETHEE III
KIEU_SIGMA = "n-1"

# ---------------------------------------------------------------- Phần C: quy hoạch tuyến tính
B_TY_LE = 0.5   # B mặc định = 50% tổng chi phí kỳ vọng nếu gửi mọi hộ có uplift > 0 (tính lúc chạy)
SENS_B_TY_LE = (0.1, 0.25, 0.5, 0.75, 1.0)
SENS_WEIGHTS = {  # kịch bản trọng số (uplift, S, chi_phi)
    "mặc định 0.5/0.25/0.25": (0.5, 0.25, 0.25),
    "bằng nhau": (1, 1, 1),
    "uplift 0.7": (0.7, 0.15, 0.15),
    "S 0.5": (0.25, 0.5, 0.25),
    "chi phí 0.5": (0.25, 0.25, 0.5),
    "chỉ uplift": (1, 0, 0),
}
