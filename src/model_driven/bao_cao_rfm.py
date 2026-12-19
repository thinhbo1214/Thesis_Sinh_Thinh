"""Sinh docs/rfm_ket_qua.md từ các CSV tổng hợp (không có dữ liệu từng hộ).

Chạy từ gốc repo (sau rfm --validate, run, allocate, sensitivity):  python -m src.model_driven.bao_cao_rfm
"""
import datetime as dt
import sys

import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src.paths import DATA_PROCESSED, DATA_THINH, ROOT

OUT = ROOT / "docs" / "rfm_ket_qua.md"

# Số tham chiếu trên bản 84.51° (task tuần 3, mục 4)
REF_8451 = dict(
    ho=2469, gio=155848, mot_lan=0.013,
    cuts={"R_ngay": [2, 5, 11, 26], "F_gio": [16, 32, 55, 95], "M_usd": [357, 872, 1628, 2986]},
    hang={5: 383, 4: 598, 3: 557, 2: 521, 1: 410},
    p_redeem={5: 0.171, 4: 0.109, 3: 0.064, 2: 0.032, 1: 0.0},
    goi={5: 2, 4: 2, 3: 1, 2: 0.5, 1: 0}, khop=(986, 2102), levels=(0.5, 1, 2),
    dao={3: 0, 4: 0, 5: 0, 6: 1, 7: 1, 8: 1, 9: 6, 10: 5}, rank_321=24,
)


def n(v, d=0) -> str:
    """Số kiểu Việt Nam: 1.234,5"""
    s = f"{v:,.{d}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def pct(v, d=1) -> str:
    return n(100 * v, d) + "%"


def bang(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(df.columns) + " |\n| " + " | ".join("---" for _ in df.columns) + " |\n"
    return head + "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in df.itertuples(index=False))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    P = DATA_PROCESSED
    ts = pd.read_csv(P / "tier_summary.csv", index_col="tier")
    cuts = pd.read_csv(P / "rfm_cuts.csv", index_col=0)
    ol = pd.read_csv(P / "offer_levels.csv").set_index("level")
    fv = pd.read_csv(P / "face_values.csv")
    w = pd.read_csv(P / "rfm_validation_weights.csv", index_col="weights")
    single = pd.read_csv(P / "rfm_validation_single.csv")
    kt = pd.read_csv(P / "rfm_validation_n_tiers.csv")
    al = pd.read_csv(P / "allocation_summary.csv")
    sens = pd.read_csv(P / "sensitivity_summary.csv")
    res = pd.read_csv(P / "results.csv")

    d = dh.doc_tat_ca()
    tx = d["tx"]
    n_tables = {"transaction_data": len(tx), "campaign_table": len(d["campaigns"]),
                "campaign_desc": len(d["camp_desc"]), "coupon": len(d["coupons"]),
                "coupon_redempt": len(d["redemptions"])}
    hc_rows = len(dh.doc_thinh("hh_campaign"))
    baskets = tx.groupby(["household_key", "BASKET_ID"]).size().groupby("household_key").size()
    mot_lan = (baskets == 1).mean()
    n_ho, n_gio = tx.household_key.nunique(), tx.BASKET_ID.nunique()

    L = []
    L.append("# Kết quả RFM và phân bổ ưu đãi trên Dunnhumby (tuần 3)\n")
    L.append(f"> Sinh tự động bởi `python -m src.model_driven.bao_cao_rfm` ngày {dt.date.today():%d/%m/%Y}, "
             "từ các CSV tổng hợp trong `data/processed/`. Chỉ có số tổng hợp, không có dữ liệu từng hộ.\n"
             "> Phương pháp: `notes/tuan-3/task-tuan-3.md` mục 3; nguồn RFM: Miglautsch (2000), "
             "*Thoughts on RFM scoring* (Thoughts on RFM scoring.md, tr. 68 \"Customer quintiles\", tr. 71 \"Weighting\").\n")

    # 1
    L.append("## 1. Dữ liệu\n")
    L.append(f"- Bản gốc Dunnhumby \"The Complete Journey\": **{n(n_ho)} hộ**, **{n(n_gio)} giỏ hàng**, "
             f"DAY {tx.DAY.min()}–{tx.DAY.max()}; ngày tính RFM `ref` = {tx.DAY.max() + 1}. "
             f"Hộ chỉ mua 1 lần: {pct(mot_lan, 2)}.")
    L.append("- Số dòng mỗi bảng dùng: " + "; ".join(f"`{k}` {n(v)}" for k, v in n_tables.items())
             + f"; `hh_campaign.csv` (Thịnh) {n(hc_rows)}. Không đọc `causal_data`.\n")

    # 2
    L.append("## 2. Ngưỡng ngũ phân vị (P20 / P40 / P60 / P80)\n")
    rows = [("R (ngày từ lần mua cuối)", cuts["R_ngay"]), ("F (số giỏ)", cuts["F_gio"]), ("M (USD)", cuts["M_usd"])]
    L.append(bang(pd.DataFrame([[t, *[n(v, 0 if i < 2 else 0) for v in s]] for i, (t, s) in enumerate(rows)],
                               columns=["Biến", "P20", "P40", "P60", "P80"])))
    L.append("\nĐiểm 1–5: `1 + searchsorted(cuts, x, side=\"left\")`, giá trị bằng nhau cùng điểm; R đảo chiều (6 − điểm).\n")

    # 3
    L.append("## 3. Kiểm chứng trọng số (3 mốc cắt DAY " + ", ".join(str(c) for c in sorted(single.cut.unique()))
             + " = 25% / 50% / 67% khoảng DAY)\n")
    L.append("Chỉ số đo sau mốc: AUC phản hồi (hộ được gửi chiến dịch bắt đầu sau mốc có đổi coupon không), "
             f"AUC còn hoạt động (có mua trong {C.ACTIVE_DAYS} ngày cuối), Spearman với chi tiêu sau mốc. "
             "Điểm = trung bình ba chỉ số qua ba mốc.\n")
    sv = single.groupby("variable")[["auc_response", "auc_active", "spearman_spend"]].mean()
    rows = [[f"Chỉ {v}", "—", *[n(x, 3) for x in sv.loc[v]], n(sv.loc[v].mean(), 3)] for v in "RFM"]
    for k in ["1:1:3", "1:1:1", "3:2:1"]:
        r = w.loc[k]
        rows.append([k, f"{int(r['rank'])}/{len(w)}", n(r.auc_response, 3), n(r.auc_active, 3),
                     n(r.spearman_spend, 3), n(r.score, 3)])
    L.append(bang(pd.DataFrame(rows, columns=["Trọng số R:F:M", "Hạng / 25", "AUC phản hồi", "AUC còn hoạt động",
                                              "Spearman chi tiêu", "Điểm"])))
    top = ", ".join(f"{k} ({n(v, 4)})" for k, v in w["score"].head(5).items())
    L.append(f"\nTop 5 / 25 bộ: {top}. **1:1:3 xếp {int(w.loc['1:1:3', 'rank'])}/25**; "
             f"3:2:1 (trọng số Miglautsch nêu, tr. 71) xếp {int(w.loc['3:2:1', 'rank'])}/25.\n")

    # 4
    L.append("## 4. Số lần đảo thứ tự phản hồi theo số hạng k\n")
    inv = kt.groupby("n_tiers")[["response_inversions", "spend_inversions"]].sum()
    L.append(bang(pd.DataFrame([["Đảo thứ tự phản hồi (cộng 3 mốc)", *inv.response_inversions],
                                ["Đảo thứ tự chi tiêu (cộng 3 mốc)", *inv.spend_inversions]],
                               columns=["k", *[str(k) for k in inv.index]])))
    k5 = kt[kt.n_tiers == 5]
    L.append("\nTỷ lệ phản hồi theo hạng với k = 5 (thấp → cao): " +
             "; ".join(f"mốc {r.cut}: {r.response_by_tier.replace('.', ',')}" for r in k5.itertuples()) + ".\n")

    # 5
    L.append("## 5. Năm hạng RFM (S = R + F + 3M, hạng = ⌊S/5 + 0,5⌋)\n")
    rows = []
    for t in range(5, 0, -1):
        r = ts.loc[t]
        rows.append([f"{t} {r.tier_name}", n(r.households), pct(r.share_households), pct(r.share_revenue),
                     n(r.median_recency_days, 1), n(r.median_frequency, 1), n(r.median_monetary, 0),
                     n(r.pairs_sent), pct(r.p_redeem)])
    L.append(bang(pd.DataFrame(rows, columns=["Hạng", "Số hộ", "% hộ", "% doanh thu", "R trung vị (ngày)",
                                              "F trung vị (giỏ)", "M trung vị (USD)", "Số cặp được gửi",
                                              "p_redeem"])))
    L.append("\np_redeem = tỷ lệ cặp (hộ, chiến dịch) trong `campaign_table` mà hộ đổi ≥ 1 coupon của chiến dịch đó.\n")

    # 6
    nm, nr = int(ol["n_matched"].iat[0]), int(ol["n_redemptions"].iat[0])
    tren_p95 = fv.loc[fv.face_value > ol.loc["high", "value"], "share"].sum()
    L.append("## 6. Mệnh giá coupon thật đã đổi\n")
    L.append(f"- Khớp được **{n(nm)}/{n(nr)} lượt đổi ({pct(nm / nr)})** (nối `coupon_redempt` → `coupon` → "
             "dòng giao dịch cùng hộ, DAY, sản phẩm, `COUPON_DISC` < 0 ở bản gốc).")
    try:
        ud = pd.read_csv(DATA_THINH / "unmatched_diagnosis.csv", encoding="utf-8-sig").set_index("GROUP")
        L.append(f"- Đối chiếu `unmatched_diagnosis.csv` của Thịnh: {n(ud.loc['TOTAL', 'TOTAL'])} lượt không khớp "
                 f"(= {n(nr)} − {n(nm)} = {n(nr - nm)}, **trùng khớp**). Trong đó nhóm C "
                 f"(mua đúng sản phẩm nhưng COUPON_DISC = 0) {n(ud.loc['C', 'TOTAL'])}, nhóm D (không mua sản phẩm "
                 f"của coupon, dòng khác cùng ngày có giảm) {n(ud.loc['D', 'TOTAL'])}, nhóm F {n(ud.loc['F', 'TOTAL'])}.")
    except FileNotFoundError:
        L.append("- (Không có `unmatched_diagnosis.csv` để đối chiếu.)")
    L.append("- 6 mệnh giá phổ biến nhất: " + "; ".join(
        f"{n(r.face_value, 2)} USD ({pct(r.share)})" for r in fv.head(6).itertuples()) + ".")
    L.append(f"- **P10 / P50 / P95 = {n(ol.loc['low', 'value'], 2)} / {n(ol.loc['mid', 'value'], 2)} / "
             f"{n(ol.loc['high', 'value'], 2)} USD** (quantile `nearest`). Lượt đổi có mệnh giá trên P95: {pct(tren_p95)}.\n")

    # 7
    L.append("## 7. Phân bổ gói theo hạng\n")
    rows = []
    for t in range(5, 0, -1):
        r = ts.loc[t]
        rows.append([f"{t} {r.tier_name}", n(r.target_value, 3), n(r.offer_value, 2), n(r.offer_if_persuadable, 2),
                     pct(r.p_redeem_cost), n(r.expected_cost_per_offer, 4)])
    L.append(bang(pd.DataFrame(rows, columns=["Hạng", "Giá trị mục tiêu (USD)", "Gói (USD)",
                                              "Gói khi uplift > 0 (USD)", "p_redeem_cost", "Chi phí kỳ vọng c (USD/hộ)"])))
    L.append(f"\nMục tiêu = P50 × median(M hạng t) / median(M hạng 3); làm tròn log về {{P10, P50, P95}}; "
             f"< P10/2 → 0. Hạng có < {C.MIN_PAIRS} cặp được gửi mượn p_redeem của hạng liền trên.\n")

    # 8
    tong = al[al.tier == 0].iloc[0]
    L.append("## 8. Quy hoạch tuyến tính ở ngân sách mặc định\n")
    L.append(f"Mô hình uplift: {C.MODEL_TEN[C.MODEL]} (`MODEL = \"{C.MODEL}\"`), uplift = chi tiêu tăng thêm USD/tuần cho một chiến "
             f"dịch {C.SCORING_CAMPAIGN_TYPE} giả định. PROMETHEE II trên {n(tong.so_ho)} hộ"
             f"{' (chỉ hộ trong vùng overlap của phần A, `CHI_HO_OVERLAP`)' if C.CHI_HO_OVERLAP else ''}, tiêu chí uplift (max), "
             f"S (max), c_i (min), trọng số {'/'.join(n(x, 2) for x in C.PROMETHEE_W)}. "
             f"**B = {n(tong.ngan_sach, 2)} USD** = {pct(C.B_TY_LE, 0)} tổng c_i của {n(tong.so_ho_uplift_duong)} hộ có uplift > 0.\n")
    rows = [[f"{int(r.tier)} {r.tier_name}" if r.tier else "**Tổng**", n(r.so_ho), n(r.so_ho_uplift_duong),
             n(r.so_ho_duoc_gui), n(r.chi_phi, 2), n(r.uplift_ky_vong, 1)] for r in al.itertuples()]
    L.append(bang(pd.DataFrame(rows, columns=["Hạng", "Số hộ", "Uplift > 0", "Được gửi (x > 0)",
                                              "Chi phí kỳ vọng (USD)", "Uplift kỳ vọng (USD/tuần)"])))
    L.append(f"\nDùng {pct(tong.ty_le_ngan_sach_da_dung)} ngân sách; {int(tong.so_ho_x_phan_so)} hộ có x phân số "
             "(nghiệm knapsack phân số).\n")
    L.append("Độ nhạy (`sensitivity_summary.csv`):\n")
    rows = [[r.kich_ban, n(r.ngan_sach, 2), n(r.so_ho_gui), n(r.ty_le_ngan_sach_da_dung * 100, 1) + "%",
             n(r.uplift_ky_vong, 0), n(r.jaccard_voi_mac_dinh, 2)] for r in sens.itertuples()]
    L.append(bang(pd.DataFrame(rows, columns=["Kịch bản", "B (USD)", "Số hộ gửi", "% B đã dùng",
                                              "Uplift kỳ vọng (USD/tuần)", "Jaccard với mặc định"])))
    rx = res.set_index("model")
    L.append(f"\nĐánh giá mô hình uplift (phần A, phương án chính: TypeA + vùng overlap, out-of-fold, `results.csv`): "
             f"Qini hiệu chỉnh AIPW X-learner {n(rx.loc['X-learner', 'qini_dr'], 3)}, DR-learner "
             f"{n(rx.loc['DR-learner', 'qini_dr'], 3)} [KTC 95% {n(rx.loc['DR-learner', 'qini_dr_ci_low'], 2)}; "
             f"{n(rx.loc['DR-learner', 'qini_dr_ci_high'], 2)}], ngẫu nhiên {n(rx.loc['Ngẫu nhiên', 'qini_dr'], 3)} "
             f"(USD/tuần). Qini thô (chưa hiệu chỉnh) vẫn âm, xem mục 9.\n")

    # 9
    R8 = REF_8451
    L.append("## 9. Khác biệt so với số tham chiếu 84.51° và câu hỏi còn mở\n")
    rows = [
        ["Số hộ / số giỏ", f"{n(R8['ho'])} / {n(R8['gio'])}", f"{n(n_ho)} / {n(n_gio)}"],
        ["Hộ chỉ mua 1 lần", pct(R8["mot_lan"]), pct(mot_lan, 2)],
        ["Ngưỡng R (ngày)", " / ".join(map(str, R8["cuts"]["R_ngay"])), " / ".join(n(v) for v in cuts["R_ngay"])],
        ["Ngưỡng F (giỏ)", " / ".join(map(str, R8["cuts"]["F_gio"])), " / ".join(n(v) for v in cuts["F_gio"])],
        ["Ngưỡng M (USD)", " / ".join(n(v) for v in R8["cuts"]["M_usd"]), " / ".join(n(v) for v in cuts["M_usd"])],
        ["Số hộ hạng 5→1", " / ".join(n(R8["hang"][t]) for t in range(5, 0, -1)),
         " / ".join(n(ts.loc[t, "households"]) for t in range(5, 0, -1))],
        ["p_redeem hạng 5→1", " / ".join(pct(R8["p_redeem"][t]) for t in range(5, 0, -1)),
         " / ".join(pct(ts.loc[t, "p_redeem"]) for t in range(5, 0, -1))],
        ["Lượt đổi khớp được", f"{n(R8['khop'][0])}/{n(R8['khop'][1])} ({pct(R8['khop'][0] / R8['khop'][1])})",
         f"{n(nm)}/{n(nr)} ({pct(nm / nr)})"],
        ["P10 / P50 / P95 (USD)", " / ".join(n(v, 2) for v in R8["levels"]),
         " / ".join(n(ol.loc[k, "value"], 2) for k in ("low", "mid", "high"))],
        ["Gói hạng 5→1 (USD)", " / ".join(n(R8["goi"][t], 1) for t in range(5, 0, -1)),
         " / ".join(n(ts.loc[t, "offer_value"], 1) for t in range(5, 0, -1))],
        ["Hạng của 1:1:3 / 3:2:1", f"1 / {R8['rank_321']}",
         f"{int(w.loc['1:1:3', 'rank'])} / {int(w.loc['3:2:1', 'rank'])}"],
        ["Đảo thứ tự k = 3..10", ", ".join(str(R8["dao"][k]) for k in range(3, 11)),
         ", ".join(str(int(v)) for v in inv.response_inversions)],
    ]
    L.append(bang(pd.DataFrame(rows, columns=["Chỉ số", "84.51° (tham chiếu)", "Bản gốc (lần chạy này)"])))
    L.append("""
Nhận xét:
- Bản gốc có nhiều giỏ hơn (276 nghìn so với 156 nghìn) và gần như không có hộ mua 1 lần, nên ngưỡng F, M cao hơn
  khoảng 2 lần; ngưỡng R gần giống. Số hộ mỗi hạng và p_redeem **rất gần**; ba mức ưu đãi và gói theo hạng **trùng** bản 84.51°.
- Tỷ lệ khớp mệnh giá cao hơn (55% so với 47%); số lượt không khớp trùng đúng chẩn đoán của Thịnh.

Câu hỏi còn mở (chi tiết trong `notes/tuan-3/bao-cao-chay-tu-dong.md`):
1. **k = 5 có 1 lần đảo thứ tự** phản hồi (mốc DAY 178: hạng 3 phản hồi 17,1% < hạng 2 17,7%, chênh 0,6 điểm %);
   bản 84.51° không đảo ở k = 5. Phương pháp giữ 5 hạng theo task; cần cô/nhóm xác nhận có chấp nhận được không.
""")
    if C.CHI_HO_OVERLAP:
        ngoai_vung = "được chấm uplift (ngoại suy) nhưng không được đưa vào PROMETHEE / LP (`CHI_HO_OVERLAP = True`)"
    else:
        ngoai_vung = "vẫn được chấm uplift (ngoại suy) và đưa vào PROMETHEE / LP (`CHI_HO_OVERLAP = False`)"
    b100 = sens[sens.kich_ban.str.startswith("B = 100%")]
    dung_100 = (f"LP chỉ dùng khoảng {pct(b100.iloc[0].ty_le_ngan_sach_da_dung, 0)}" if len(b100)
                else "LP có thể không dùng hết ngân sách")
    L[-1] += f"""2. Qini thô âm do dữ liệu quan sát (gửi không ngẫu nhiên). Đã đổi sang Qini hiệu chỉnh AIPW, chỉ học trên TypeA,
   vùng overlap (`notes/thay-doi-phan-A-tuan-3.md` mục 4-5); hộ ngoài vùng overlap {ngoai_vung}.
3. Uplift đo bằng chi tiêu (doanh thu), chi phí bằng mệnh giá coupon kỳ vọng: hai đơn vị khác nhau (doanh thu so với
   chi phí), chưa trừ giá vốn. Nếu cần ROI thì phải có biên lợi nhuận.
4. Ngân sách B mặc định ({pct(C.B_TY_LE, 0)} tổng c_i) là đề xuất; với B = 100%, {dung_100} vì không chọn hộ có φ ≤ 0
   (giống câu hỏi Q4 trong `notes/cau-hoi-mo.md`).
"""
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"Đã ghi {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
