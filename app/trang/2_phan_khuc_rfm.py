"""Trang 2: Phân khúc RFM - 5 hạng, % hộ / % doanh thu, tỷ lệ đổi, ngưỡng ngũ phân vị, tra cứu một hộ."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402
from src import config as C  # noqa: E402

d = cm.khoi_tao()
w = (st.session_state.rfm_R, st.session_state.rfm_F, st.session_state.rfm_M)
cm.tieu_de("Phân khúc RFM", f"Điểm 1–5 theo ngũ phân vị (giá trị bằng nhau cùng điểm, R đảo chiều); "
           f"S = {w[0]}R + {w[1]}F + {w[2]}M; hạng = ⌊S / {sum(w)} + 0,5⌋. Nguồn: Miglautsch (2000), "
           "Thoughts on RFM scoring, tr. 68 và 71.")
cm.can_du_lieu_ho(d)
if tuple(w) != tuple(C.WEIGHTS):
    st.info(f"Đang xem độ nhạy với trọng số RFM {w[0]}:{w[1]}:{w[2]} (phương pháp đã chốt là 1:1:3).")
r = cm.ket_qua(can_phan_bo=False)
ts, h = r["ts"].sort_index(ascending=False), r["h"]

st.subheader("Năm hạng")
bang = pd.DataFrame({
    "Hạng": ts.index.map(cm.TEN_HANG), "Số hộ": ts["households"], "% hộ": (100 * ts["share_households"]).round(1),
    "% doanh thu": (100 * ts["share_revenue"]).round(1), "R trung vị (ngày)": ts["median_recency_days"],
    "F trung vị (giỏ)": ts["median_frequency"], "M trung vị (USD)": ts["median_monetary"].round(0),
    "Số cặp được gửi": ts["pairs_sent"], "Tỷ lệ đổi p_redeem (%)": (100 * ts["p_redeem"]).round(1)})
st.dataframe(bang, hide_index=True)
st.caption("Tỷ lệ đổi = tỷ lệ cặp (hộ, chiến dịch) được gửi mà hộ đổi ≥ 1 coupon của chiến dịch đó.")

c1, c2 = st.columns(2)
fig = go.Figure()
fig.add_bar(x=bang["Hạng"], y=bang["% hộ"], name="% hộ", marker_color="#85c1e9")
fig.add_bar(x=bang["Hạng"], y=bang["% doanh thu"], name="% doanh thu", marker_color="#1f4e79")
fig.update_layout(barmode="group", title="% hộ và % doanh thu theo hạng", yaxis_title="%", height=380,
                  legend=dict(orientation="h", y=1.1), margin=dict(t=60, b=10))
c1.plotly_chart(fig)
fig = go.Figure(go.Bar(x=bang["Hạng"], y=bang["Tỷ lệ đổi p_redeem (%)"],
                       marker_color=[cm.MAU_HANG[t] for t in ts.index],
                       text=bang["Tỷ lệ đổi p_redeem (%)"].map(lambda v: f"{v:.1f}%"), textposition="outside"))
fig.update_layout(title="Tỷ lệ đổi coupon theo hạng", yaxis_title="Tỷ lệ đổi (%)", height=380, margin=dict(t=60, b=10))
c2.plotly_chart(fig)

st.subheader("Ngưỡng ngũ phân vị")
q = list(C.QUINTILES)
cuts = pd.DataFrame({f"P{int(100 * x)}": [h["recency_days"].quantile(x), h["frequency"].quantile(x),
                                          h["monetary"].quantile(x)] for x in q},
                    index=["R: số ngày từ lần mua cuối", "F: số giỏ", "M: tổng chi tiêu (USD)"]).round(2)
st.dataframe(cuts)

st.subheader("Tra cứu một hộ")
key = st.number_input("household_key", min_value=int(h["household_key"].min()),
                      max_value=int(h["household_key"].max()), value=int(h["household_key"].min()), step=1)
row = h[h["household_key"] == key]
if row.empty:
    st.warning(f"Không có hộ {key} trong dữ liệu.")
else:
    x = row.iloc[0]
    c = st.columns(5)
    c[0].metric("R (ngày) → điểm", f"{int(x.recency_days)} → {int(x.R)}")
    c[1].metric("F (giỏ) → điểm", f"{int(x.frequency)} → {int(x.F)}")
    c[2].metric("M (USD) → điểm", f"{x.monetary:,.0f} → {int(x.M)}")
    c[3].metric("S → hạng", f"{int(x.S)} → {cm.TEN_HANG[int(x.tier)]}")
    c[4].metric("Gói (USD) / c_i (USD)", f"{x.offer_value:g} / {x.expected_cost:.3f}",
                help="Gói của hạng; hạng có gói 0 chỉ nhận P10 khi uplift > ngưỡng. c_i = gói nếu được gửi × p_redeem_cost.")
    if cm.co_uplift(d):
        up = d["hh"].set_index("household_key").loc[key, cm.C.UPLIFT_COL[st.session_state.model]]
        st.caption(f"Uplift ({st.session_state.model}) của hộ {key}: {up:+.3f} USD/tuần.")
