"""Trang 3: Mức ưu đãi - phân phối mệnh giá coupon đã đổi (P10/P50/P95) và gói theo hạng."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402
from src import config as C  # noqa: E402

d = cm.khoi_tao()
cm.tieu_de("Mức ưu đãi", "Ba mức = P10 / P50 / P95 mệnh giá các coupon chiến dịch đã được đổi (nối lượt đổi → sản phẩm "
           "của coupon → dòng giao dịch có COUPON_DISC). Gói của hạng t: mục tiêu = P50 × M trung vị hạng t / M trung vị "
           "hạng 3, làm tròn theo thang log; dưới P10/2 → 0.")
cm.can_du_lieu_ho(d)
r = cm.ket_qua(can_phan_bo=False)
lv, ts, face = r["levels"], r["ts"].sort_index(ascending=False), d["face"]

meta = d["meta"]
c = st.columns(4)
if meta.get("so_luot_doi"):
    c[0].metric("Lượt đổi khớp được", f"{len(face):,} / {meta['so_luot_doi']:,}", f"{len(face) / meta['so_luot_doi']:.1%}",
                delta_color="off")
else:
    c[0].metric("Lượt đổi khớp được", f"{len(face):,}")
c[1].metric("P10 – mức thấp (USD)", f"{lv['low']:.2f}")
c[2].metric("P50 – mức chuẩn (USD)", f"{lv['mid']:.2f}")
c[3].metric("P95 – mức cao, trần (USD)", f"{lv['high']:.2f}")

vc = face.round(2).value_counts().sort_index()
fig = go.Figure(go.Bar(x=vc.index, y=100 * vc / vc.sum(), marker_color="#85c1e9",
                       hovertemplate="%{x:.2f} USD: %{y:.1f}% lượt đổi<extra></extra>"))
for k, ten, mau in [("low", "P10", "#f0b27a"), ("mid", "P50", "#1f4e79"), ("high", "P95", "#c0392b")]:
    fig.add_vline(x=lv[k], line_dash="dash", line_color=mau, annotation_text=f"{ten} = {lv[k]:g}",
                  annotation_position="top")
fig.update_layout(title="Phân phối mệnh giá coupon đã đổi", xaxis_title="Mệnh giá (USD)",
                  yaxis_title="% lượt đổi đã khớp", height=420, margin=dict(t=70, b=10))
fig.update_xaxes(range=[0, min(float(vc.index.max()) + 0.25, max(5.0, 2 * lv["high"]))])
st.plotly_chart(fig)
st.caption(f"Lượt đổi có mệnh giá trên P95: {(face.round(2) > lv['high']).mean():.1%}. "
           f"Trục ngang cắt ở {min(float(vc.index.max()) + 0.25, max(5.0, 2 * lv['high'])):g} USD.")

st.subheader("Hạng → giá trị mục tiêu → gói → chi phí kỳ vọng")
bang = pd.DataFrame({
    "Hạng": ts.index.map(cm.TEN_HANG), "M trung vị (USD)": ts["median_monetary"].round(0),
    "Giá trị mục tiêu (USD)": ts["target_value"].round(3), "Gói (USD)": ts["offer_value"],
    "Gói khi uplift > ngưỡng (USD)": ts["offer_if_persuadable"], "Số cặp được gửi": ts["pairs_sent"],
    "p_redeem (%)": (100 * ts["p_redeem"]).round(1), "p_redeem_cost (%)": (100 * ts["p_redeem_cost"]).round(1),
    "Chi phí kỳ vọng c (USD/hộ)": ts["expected_cost_per_offer"].round(4)})
st.dataframe(bang, hide_index=True)
st.caption(f"c = gói × p_redeem_cost. Hạng có dưới {C.MIN_PAIRS} cặp được gửi mượn p_redeem của hạng liền trên "
           "(để chi phí không bằng 0).")
