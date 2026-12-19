"""Trang 6: Độ nhạy - tổng uplift theo ngân sách; thay đổi top N khi mỗi trọng số PROMETHEE ±0,1."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402

from app import common as cm  # noqa: E402

d = cm.khoi_tao()
cm.tieu_de("Độ nhạy", "Chạy lại quy hoạch tuyến tính với nhiều mức ngân sách, và chạy lại PROMETHEE + LP khi tăng / "
           "giảm từng trọng số 0,1 (src/model_driven/sensitivity.py). Các tham số khác lấy theo thanh bên.")
cm.can_uplift(d)
r = cm.ket_qua()
p = r["p"]
tm = cm.thu_muc_du_lieu()

st.subheader("Tổng uplift kỳ vọng theo ngân sách B")
so_muc = st.slider("Số mức B", 10, 20, 15)
tong = r["tong_chi_phi_du"]
cac_B = tuple(float(round(v, 4)) for v in np.linspace(0, tong, so_muc))
with st.spinner("Đang giải LP ở các mức B..."):
    dn = cm.duong_ngan_sach(tm, p["w_rfm"], p["model"], p["nguong"], p["w_prom"], p["ham"], cac_B)
fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_scatter(x=dn["ngan_sach"], y=dn["uplift_ky_vong"], mode="lines+markers", name="Uplift kỳ vọng (USD/tuần)",
                line_color="#1f4e79")
fig.add_scatter(x=dn["ngan_sach"], y=dn["so_ho_gui"], mode="lines+markers", name="Số hộ được chọn",
                line=dict(color="#f0b27a", dash="dot"), secondary_y=True)
fig.add_vline(x=p["B"], line_dash="dash", line_color="#c0392b", annotation_text=f"B hiện tại = {p['B']:,.2f}")
fig.update_layout(height=420, xaxis_title="Ngân sách B (USD)", legend=dict(orientation="h", y=1.12),
                  margin=dict(t=60, b=10))
fig.update_yaxes(title_text="Uplift kỳ vọng (USD/tuần)", secondary_y=False)
fig.update_yaxes(title_text="Số hộ được chọn", secondary_y=True)
st.plotly_chart(fig)
st.caption(f"B chạy từ 0 đến {tong:,.2f} USD = tổng chi phí nếu gửi mọi hộ có uplift > ngưỡng. Đường đi ngang ở cuối: "
           "các hộ còn lại có φ ≤ 0 nên LP không chọn dù còn ngân sách.")
st.dataframe(dn.rename(columns={"ngan_sach": "B (USD)", "so_ho_gui": "Số hộ được chọn", "chi_phi": "Chi phí (USD)",
                                "uplift_ky_vong": "Uplift kỳ vọng (USD/tuần)", "tong_phi_x": "Σ φ·x"}).round(3),
             hide_index=True)

st.subheader("Khi mỗi trọng số PROMETHEE tăng / giảm 0,1")
top_n = st.number_input("Top N (theo φ)", min_value=10, max_value=len(r["rank"]), value=min(200, len(r["rank"])), step=50)
with st.spinner("Đang chạy lại PROMETHEE cho 6 kịch bản (mỗi kịch bản khoảng 1 giây)..."):
    dw = cm.do_nhay_trong_so(tm, p["w_rfm"], p["model"], p["nguong"], p["w_prom"], p["ham"], int(top_n), p["B"])
if dw.empty:
    st.info("Không có kịch bản nào (mọi trọng số đã ở biên).")
else:
    dw["kich_ban"] = dw["tieu_chi"].map(cm.TEN_NGAN) + " " + dw["thay_doi"]
    fig = go.Figure(go.Bar(x=dw["kich_ban"], y=dw["so_ho_top_n_thay_doi"], marker_color="#2e86c1",
                           text=dw["so_ho_top_n_thay_doi"], textposition="outside"))
    fig.update_layout(title=f"Số hộ trong top {int(top_n)} thay đổi so với trọng số hiện tại", yaxis_title="Số hộ",
                      height=380, margin=dict(t=60, b=10))
    st.plotly_chart(fig)
    st.dataframe(dw[["kich_ban", "trong_so", "so_ho_top_n_thay_doi", "jaccard_lp", "so_ho_gui", "uplift_ky_vong"]]
                 .rename(columns={"kich_ban": "Kịch bản", "trong_so": "Trọng số (uplift, S, chi phí) trước chuẩn hóa",
                                  "so_ho_top_n_thay_doi": f"Số hộ top {int(top_n)} thay đổi",
                                  "jaccard_lp": "Jaccard tập hộ LP chọn", "so_ho_gui": "Số hộ LP chọn",
                                  "uplift_ky_vong": "Uplift kỳ vọng (USD/tuần)"}).round(3), hide_index=True)
    st.caption("Jaccard = |giao| / |hợp| của tập hộ được chọn so với trọng số hiện tại (1 = giống hệt).")
