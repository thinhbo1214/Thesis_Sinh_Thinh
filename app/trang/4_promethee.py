"""Trang 4: PROMETHEE - bảng xếp hạng từng hộ, PROMETHEE I (φ+ theo φ−), φ theo hạng, khoảng PROMETHEE III."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402
from src import config as C  # noqa: E402

d = cm.khoi_tao()
cm.tieu_de("PROMETHEE", "Phương án = từng hộ; 3 tiêu chí: uplift (max), điểm RFM S (max), chi phí kỳ vọng c_i (min). "
           "Thư viện src/model_driven/promethee.py (PROMETHEE I, II, III; 6 hàm ưu tiên theo Table 5.3).")
cm.can_uplift(d)
r = cm.ket_qua(can_phan_bo=False)
rank, ham, w = r["rank"], r["ham"], r["w"]

st.subheader("Cấu hình đang dùng")
cfg = pd.DataFrame({
    "Tiêu chí": [cm.TEN_TIEU_CHI[c] for c in C.PROMETHEE_CRITERIA], "Hướng": C.PROMETHEE_HUONG,
    "Trọng số (đã chuẩn hóa)": [round(float(v), 3) for v in w],
    "Hàm ưu tiên": [cm.TEN_HAM[h["loai"]] for h in ham],
    "q": [round(h["q"], 4) if "q" in h else None for h in ham], "p": [round(h["p"], 4) if "p" in h else None for h in ham],
    "s": [round(h["s"], 4) if "s" in h else None for h in ham]})
st.dataframe(cfg, hide_index=True)

st.subheader("Bảng xếp hạng (PROMETHEE II)")
c1, c2, c3 = st.columns([2, 1, 1])
hang_chon = c1.multiselect("Lọc theo hạng RFM", list(range(5, 0, -1)), default=list(range(5, 0, -1)),
                           format_func=cm.TEN_HANG.get)
top_n = c2.number_input("Top N", min_value=1, max_value=len(rank), value=min(50, len(rank)), step=10)
chi_du = c3.checkbox("Chỉ hộ đủ điều kiện", value=False, help=f"uplift > {r['p']['nguong']:g} USD/tuần")
loc = rank[rank["tier"].isin(hang_chon)]
if chi_du:
    loc = loc[loc["du_dieu_kien"]]
loc = loc.sort_values("hang_II").head(int(top_n))
show = pd.DataFrame({
    "Thứ hạng": loc["hang_II"], "household_key": loc["household_key"], "Hạng RFM": loc["tier"].map(cm.TEN_HANG),
    "φ+": loc["phi_cong"].round(4), "φ−": loc["phi_tru"].round(4), "φ": loc["phi"].round(4),
    "Uplift (USD/tuần)": loc["uplift"].round(3), "S": loc["S"], "Chi phí c_i (USD)": loc["chi_phi"].round(4),
    "Gói (USD)": loc["goi"]})
st.dataframe(show, hide_index=True, height=min(420, 38 + 35 * len(show)))
st.caption(f"{len(loc):,} hộ hiển thị. Thứ hạng tính trên toàn bộ {len(rank):,} hộ (1 = φ lớn nhất).")

c1, c2 = st.columns(2)
ve = rank.assign(hang=rank["tier"].map(cm.TEN_HANG)).sort_values("tier", ascending=False)
fig = px.scatter(ve, x="phi_tru", y="phi_cong", color="hang",
                 color_discrete_map={cm.TEN_HANG[t]: m for t, m in cm.MAU_HANG.items()},
                 hover_data={"household_key": True, "phi": ":.3f", "hang": False},
                 labels={"phi_tru": "φ− (bị vượt trội, càng nhỏ càng tốt)", "phi_cong": "φ+ (vượt trội, càng lớn càng tốt)",
                         "hang": "Hạng RFM"}, opacity=0.6)
fig.update_traces(marker_size=5)
fig.update_layout(title="PROMETHEE I: φ+ theo φ−", height=440, margin=dict(t=60, b=10))
c1.plotly_chart(fig)
c1.caption("Đọc PROMETHEE I: hộ a hơn hộ b khi a có φ+ ≥ và φ− ≤ của b (a nằm phía trên-trái b). "
           "Hai hộ mà một bên hơn ở φ+, bên kia hơn ở φ− là không so sánh được (R).")
fig = go.Figure()
for t in range(5, 0, -1):
    fig.add_box(y=rank.loc[rank.tier == t, "phi"], name=cm.TEN_HANG[t], marker_color=cm.MAU_HANG[t], boxmean=True)
fig.update_layout(title="Phân phối φ theo hạng RFM", yaxis_title="φ (luồng ròng PROMETHEE II)", height=440,
                  showlegend=False, margin=dict(t=60, b=10))
c2.plotly_chart(fig)

st.subheader("Khoảng PROMETHEE III")
n3 = st.slider("Số hộ đứng đầu để vẽ", 5, min(60, len(rank)), min(25, len(rank)))
top = rank.nsmallest(n3, "hang_II").iloc[::-1]
fig = go.Figure(go.Scatter(
    x=top["phi"], y=top["household_key"].astype(str), mode="markers",
    marker=dict(color=[cm.MAU_HANG[t] for t in top["tier"]], size=8),
    error_x=dict(type="data", symmetric=False, array=top["can_tren"] - top["phi"], arrayminus=top["phi"] - top["can_duoi"]),
    hovertemplate="hộ %{y}: φ = %{x:.4f}<extra></extra>"))
fig.update_layout(height=max(300, 22 * n3), xaxis_title="φ và khoảng [φ − α·σ, φ + α·σ]", yaxis_title="household_key",
                  margin=dict(t=20, b=10))
st.plotly_chart(fig)
st.caption(f"α = {C.ALPHA}, kiểu σ = '{C.KIEU_SIGMA}' (σ tính trên n−1 phương án còn lại). Hai hộ có khoảng chồng nhau "
           "được coi là bàng quan (I) trong PROMETHEE III. Định nghĩa σ còn chờ đối chiếu bài gốc (cau-hoi-mo.md Q10).")
