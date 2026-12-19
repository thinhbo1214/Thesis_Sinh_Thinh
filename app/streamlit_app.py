"""Giao diện DSS phân bổ ưu đãi (bản cơ bản, Streamlit). Chạy từ gốc repo:

    .venv\\Scripts\\streamlit run app/streamlit_app.py      (hoặc bấm đúp run_app.bat)

File chính: cấu hình trang, thanh bên tham số (dùng chung cho mọi trang) và danh sách 7 trang trong app/trang/ (không đặt tên "pages" để Streamlit không bật chế độ đa trang cũ).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from app import common as cm  # noqa: E402

st.set_page_config(page_title="DSS phân bổ ưu đãi", page_icon="🎯", layout="wide")
cm.thanh_ben()

TRANG = Path(__file__).parent / "trang"
pg = st.navigation([
    st.Page(TRANG / "1_tong_quan.py", title="Tổng quan", icon="🏠", default=True),
    st.Page(TRANG / "2_phan_khuc_rfm.py", title="Phân khúc RFM", icon="👥"),
    st.Page(TRANG / "3_muc_uu_dai.py", title="Mức ưu đãi", icon="🏷️"),
    st.Page(TRANG / "4_promethee.py", title="PROMETHEE", icon="📊"),
    st.Page(TRANG / "5_phan_bo.py", title="Phân bổ", icon="💰"),
    st.Page(TRANG / "6_do_nhay.py", title="Độ nhạy", icon="📈"),
    st.Page(TRANG / "7_kiem_chung_rfm.py", title="Kiểm chứng RFM", icon="✅"),
])
pg.run()
