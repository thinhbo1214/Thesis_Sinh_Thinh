"""Trang 5: Phân bổ - nghiệm quy hoạch tuyến tính với B hiện tại và so sánh với 2 cách chọn đơn giản."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402

d = cm.khoi_tao()
cm.tieu_de("Phân bổ", "Quy hoạch tuyến tính: max Σ φᵢ xᵢ, với Σ cᵢ xᵢ ≤ B, 0 ≤ xᵢ ≤ 1, xᵢ = 0 nếu uplift ≤ ngưỡng "
           "(scipy linprog, HiGHS). Hộ có φ ≤ 0 không bao giờ được chọn vì làm giảm mục tiêu.")
cm.can_uplift(d)
r = cm.ket_qua()
p, out, tt = r["p"], r["out"], r["tt"]
tong = tt.set_index("tier").loc[0]

c = st.columns(4)
c[0].metric("Hộ được chọn", f"{int(tong.so_ho_duoc_gui):,} / {int(tong.so_ho):,}",
            f"{int(tong.so_ho_x_phan_so)} hộ x phân số", delta_color="off")
c[1].metric("Tổng chi phí kỳ vọng (USD)", f"{tong.chi_phi:,.2f}",
            f"{tong.chi_phi / p['B']:.1%} của B = {p['B']:,.2f}" if p["B"] > 0 else "B = 0", delta_color="off")
c[2].metric("Tổng uplift kỳ vọng (USD/tuần)", f"{tong.uplift_ky_vong:,.1f}")
c[3].metric("Σ φ·x", f"{(out.phi * out.x).sum():.3f}")
if p["B"] > 0 and tong.chi_phi < 0.999 * p["B"]:
    st.info("Ngân sách chưa dùng hết: mọi hộ đủ điều kiện có φ > 0 đã được chọn; các hộ còn lại có φ ≤ 0 "
            "(xem notes/cau-hoi-mo.md Q4).")

bang = tt[tt.tier > 0]
fig = go.Figure()
fig.add_bar(x=bang["tier"].map(cm.TEN_HANG), y=bang["so_ho_duoc_gui"], name="Được chọn", marker_color="#1f4e79")
fig.add_bar(x=bang["tier"].map(cm.TEN_HANG), y=bang["so_ho"] - bang["so_ho_duoc_gui"], name="Không được chọn",
            marker_color="#d5dbdb")
fig.update_layout(barmode="stack", title="Số hộ được chọn / không được chọn theo hạng", yaxis_title="Số hộ",
                  height=380, legend=dict(orientation="h", y=1.12), margin=dict(t=70, b=10))
c1, c2 = st.columns([3, 2])
c1.plotly_chart(fig)
c2.dataframe(pd.DataFrame({"Hạng": bang["tier"].map(cm.TEN_HANG), "Được chọn": bang["so_ho_duoc_gui"],
                           "Chi phí (USD)": bang["chi_phi"].round(2),
                           "Uplift (USD/tuần)": bang["uplift_ky_vong"].round(1)}), hide_index=True)

st.subheader("So sánh với hai cách chọn đơn giản (cùng ngân sách B)")
ss = cm.so_sanh_cach_chon(cm.thu_muc_du_lieu(), p["w_rfm"], p["model"], p["nguong"], p["w_prom"], p["ham"], p["B"])
c1, c2 = st.columns([2, 3])
fig = go.Figure(go.Bar(x=ss["uplift_ky_vong"], y=ss["cach"], orientation="h",
                       marker_color=["#1f4e79", "#f0b27a", "#85c1e9"],
                       text=ss["uplift_ky_vong"].map(lambda v: f"{v:,.1f}"), textposition="auto"))
fig.update_layout(title="Tổng uplift kỳ vọng", xaxis_title="USD/tuần", height=300, margin=dict(t=50, b=10),
                  yaxis=dict(autorange="reversed"))
c1.plotly_chart(fig)
c2.dataframe(ss.rename(columns={"cach": "Cách chọn", "so_ho_gui": "Số hộ gửi (Σx)", "chi_phi": "Chi phí (USD)",
                                "uplift_ky_vong": "Uplift kỳ vọng (USD/tuần)", "tong_phi": "Σ φ·x",
                                "so_ho_uplift_am": "Hộ gửi có uplift ≤ ngưỡng"}).round(3), hide_index=True)
st.caption("(a) Lấy hộ theo hạng RFM giảm dần (trong hạng: S, rồi M giảm dần), mọi hộ kể cả uplift ≤ ngưỡng. "
           "(b) Lấy hộ đủ điều kiện theo uplift giảm dần. Cả hai: lấy lần lượt khi tổng chi phí còn ≤ B. "
           "LP tối đa Σφ (cân bằng uplift, S, chi phí) nên không nhất thiết có tổng uplift lớn nhất.")

st.subheader("Danh sách hộ được chọn")
chon = out[out["x"] > 0].copy()
show = pd.DataFrame({"household_key": chon["household_key"], "Hạng RFM": chon["tier"].map(cm.TEN_HANG),
                     "Gói (USD)": chon["goi"], "Uplift (USD/tuần)": chon["uplift"].round(3), "φ": chon["phi"].round(4),
                     "x": chon["x"].round(4), "Chi phí kỳ vọng (USD)": chon["chi_phi"].round(4)})
st.dataframe(show, hide_index=True, height=360)
st.download_button("⬇ Tải CSV hộ được chọn", show.to_csv(index=False).encode("utf-8-sig"),
                   file_name="ho_duoc_chon.csv", mime="text/csv")
