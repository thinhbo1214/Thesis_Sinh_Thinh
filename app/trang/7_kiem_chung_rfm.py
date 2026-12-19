"""Trang 7: Kiểm chứng RFM - so sánh 25 bộ trọng số và số lần đảo thứ tự theo số hạng (đọc từ file kiểm chứng)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402

d = cm.khoi_tao()
cm.tieu_de("Kiểm chứng RFM", "Ở 3 mốc cắt (25%, 50%, 67% khoảng DAY): RFM tính bằng giao dịch trước mốc, đo sau mốc "
           "AUC phản hồi (đổi coupon), AUC còn hoạt động (mua trong 30 ngày cuối), Spearman với chi tiêu. "
           "Kết quả đọc từ file do `python -m src.model_driven.rfm --validate` tạo.")
if d["weights"] is None or d["n_tiers"] is None:
    cm.chua_co("file kiểm chứng RFM (rfm_validation_*.csv)",
               ".venv\\Scripts\\python -m src.model_driven.rfm --validate\n.venv\\Scripts\\python -m src.model_driven.app_data")

wt = d["weights"].sort_values("score", ascending=False).reset_index(drop=True)
st.subheader("So sánh 25 bộ trọng số R:F:M")
noi_bat = {"1:1:3": "#1f4e79", "1:1:1": "#f0b27a", "3:2:1": "#c0392b"}
fig = go.Figure(go.Bar(x=wt["weights"], y=wt["score"], marker_color=[noi_bat.get(k, "#aed6f1") for k in wt["weights"]],
                       hovertemplate="%{x}: %{y:.4f}<extra></extra>"))
fig.update_layout(title="Điểm = trung bình (AUC phản hồi, AUC còn hoạt động, Spearman chi tiêu) qua 3 mốc",
                  xaxis_title="Trọng số R:F:M (xếp theo điểm giảm dần)", yaxis_title="Điểm (không đơn vị)",
                  height=400, margin=dict(t=60, b=10))
fig.update_yaxes(range=[float(wt["score"].min()) - 0.01, float(wt["score"].max()) + 0.005])
st.plotly_chart(fig)
st.caption("Xanh đậm: 1:1:3 (đã chốt); cam: 1:1:1; đỏ: 3:2:1 (trọng số Miglautsch nêu, tr. 71).")

hien = wt[wt["weights"].isin(noi_bat)].copy()
if d["single"] is not None:
    sv = d["single"].groupby("variable")[["auc_response", "auc_active", "spearman_spend"]].mean().reset_index()
    sv["weights"] = "chỉ " + sv["variable"]
    sv["score"] = sv[["auc_response", "auc_active", "spearman_spend"]].mean(axis=1)
    hien = pd.concat([hien, sv.drop(columns="variable")], ignore_index=True)
cols = {"weights": "Trọng số", "rank": "Hạng / 25", "auc_response": "AUC phản hồi", "auc_active": "AUC còn hoạt động",
        "spearman_spend": "Spearman chi tiêu", "score": "Điểm"}
st.dataframe(hien[[c for c in cols if c in hien.columns]].rename(columns=cols).round(4), hide_index=True)
with st.expander("Cả 25 bộ"):
    st.dataframe(wt.rename(columns=cols).round(4), hide_index=True)

st.subheader("Số lần đảo thứ tự theo số hạng k")
kt = d["n_tiers"]
inv = kt.groupby("n_tiers")[["response_inversions", "spend_inversions"]].sum().reset_index()
fig = go.Figure()
fig.add_bar(x=inv["n_tiers"], y=inv["response_inversions"], name="Đảo thứ tự tỷ lệ phản hồi", marker_color="#1f4e79")
fig.add_bar(x=inv["n_tiers"], y=inv["spend_inversions"], name="Đảo thứ tự chi tiêu", marker_color="#f0b27a")
fig.update_layout(barmode="group", height=380, xaxis_title="Số hạng k (chia S thành k nhóm bằng nhau theo rank)",
                  yaxis_title="Số cặp hạng liền kề bị đảo (cộng 3 mốc)", legend=dict(orientation="h", y=1.12),
                  margin=dict(t=60, b=10))
fig.update_xaxes(dtick=1)
st.plotly_chart(fig)
st.dataframe(kt.rename(columns={"cut": "Mốc DAY", "n_tiers": "k", "response_inversions": "Đảo phản hồi",
                                "spend_inversions": "Đảo chi tiêu", "response_by_tier": "Tỷ lệ phản hồi theo hạng (thấp → cao)"}),
             hide_index=True, height=300)
