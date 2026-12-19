"""Trang 1: Tổng quan - sơ đồ luồng và các chỉ số theo tham số hiện tại."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402

d = cm.khoi_tao()
cm.tieu_de("Tổng quan", "Hệ thống hỗ trợ ra quyết định phân bổ ưu đãi: RFM → học máy nhân quả (uplift) → "
           "PROMETHEE → quy hoạch tuyến tính. Dữ liệu: Dunnhumby \"The Complete Journey\". Tiền tệ: USD.")
cm.can_du_lieu_ho(d)
r = cm.ket_qua()

co = cm.co_uplift(d)
n_ho = len(r["h"])
if co:
    tt = r["tt"].set_index("tier")
    tong = tt.loc[0]
    nhan = [f"1. RFM\\n{n_ho:,} hộ → 5 hạng\\ngói P10/P50/P95 = "
            f"{r['levels']['low']:g}/{r['levels']['mid']:g}/{r['levels']['high']:g} USD",
            f"2. Uplift ({'X-learner' if r['p']['model'] == 'x' else 'DR-learner'})\\n"
            f"{int(tong.so_ho_uplift_duong):,} hộ uplift > {r['p']['nguong']:g}",
            f"3. PROMETHEE II\\nφ cho {n_ho:,} hộ\\n(uplift, S, chi phí)",
            f"4. Quy hoạch tuyến tính\\nB = {r['p']['B']:,.2f} USD\\n→ gửi {int(tong.so_ho_duoc_gui):,} hộ"]
else:
    nhan = [f"1. RFM\\n{n_ho:,} hộ → 5 hạng", "2. Uplift\\n(chưa có dữ liệu)", "3. PROMETHEE", "4. Quy hoạch tuyến tính"]
dot = ("digraph { rankdir=LR; node [shape=box, style=\"rounded,filled\", fillcolor=\"#eaf2fb\", fontname=\"Arial\"];\n"
       + "\n".join(f'n{i} [label="{t}"];' for i, t in enumerate(nhan))
       + "\nn0 -> n1 -> n2 -> n3; }")
st.graphviz_chart(dot)

if not co:
    cm.chua_co("uplift từng hộ của phần A", ".venv\\Scripts\\python -m src.data_driven.features\n"
               ".venv\\Scripts\\python -m src.data_driven.run\n.venv\\Scripts\\python -m src.model_driven.app_data")

c = st.columns(5)
c[0].metric("Tổng số hộ", f"{n_ho:,}")
c[1].metric("Hộ đủ điều kiện", f"{int(tong.so_ho_uplift_duong):,}", help=f"uplift > {r['p']['nguong']:g} USD/tuần")
c[2].metric("Hộ được chọn", f"{int(tong.so_ho_duoc_gui):,}",
            help=f"x > 0 trong nghiệm quy hoạch tuyến tính; {int(tong.so_ho_x_phan_so)} hộ có x phân số")
c[3].metric("Chi phí kỳ vọng / B (USD)", f"{tong.chi_phi:,.2f} / {r['p']['B']:,.2f}",
            f"{tong.chi_phi / r['p']['B']:.1%} ngân sách" if r["p"]["B"] > 0 else None, delta_color="off")
c[4].metric("Uplift kỳ vọng (USD/tuần)", f"{tong.uplift_ky_vong:,.1f}")

st.subheader("Số hộ được chọn theo hạng RFM")
bang = r["tt"][r["tt"].tier > 0].copy()
fig = go.Figure()
for cot, ten, mau in [("so_ho", "Tổng số hộ", "#d5dbdb"), ("so_ho_uplift_duong", "Đủ điều kiện (uplift > ngưỡng)", "#85c1e9"),
                      ("so_ho_duoc_gui", "Được chọn (x > 0)", "#1f4e79")]:
    fig.add_bar(x=bang["tier"].map(cm.TEN_HANG), y=bang[cot], name=ten, marker_color=mau)
fig.update_layout(barmode="group", height=360, yaxis_title="Số hộ", xaxis_title="Hạng RFM",
                  legend=dict(orientation="h", y=1.12), margin=dict(t=40, b=10))
st.plotly_chart(fig)
show = r["tt"].rename(columns={
    "tier": "Hạng", "tier_name": "Tên hạng", "so_ho": "Số hộ", "so_ho_uplift_duong": "Đủ điều kiện",
    "goi_khi_gui": "Gói khi gửi (USD)", "so_ho_duoc_gui": "Được chọn", "so_ho_x_phan_so": "x phân số",
    "tong_x": "Σx", "chi_phi": "Chi phí kỳ vọng (USD)", "uplift_ky_vong": "Uplift kỳ vọng (USD/tuần)",
    "ngan_sach": "B (USD)", "ty_le_ngan_sach_da_dung": "% B đã dùng"})
show["Hạng"] = show["Hạng"].map(lambda t: "Tổng" if t == 0 else cm.TEN_HANG[t])
st.dataframe(show.drop(columns=["Tên hạng"]).round(3), hide_index=True)
if d["meta"]:
    st.caption(f"Dữ liệu app tạo lúc {d['meta'].get('ngay_tao', '?')} (ngày tính RFM = DAY {d['meta'].get('ref', '?')}).")
