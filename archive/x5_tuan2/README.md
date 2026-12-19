# Lưu trữ: luồng X5 tuần 2 (không còn trong luồng chính)

Chuyển ra đây ngày 18/12/2026 (nhánh `tuan-3-dunnhumby`) vì cô không chấp nhận 10 phân khúc KMeans và 3 gói
5.000/10.000/20.000đ giả định. Luồng chính tuần 3 dùng Dunnhumby + RFM (xem `docs/luong_he_thong.md`).

- `src/` : code tuần 2 nguyên trạng tại commit `8aa9d31` (phần A của Thịnh trên X5; phần B, C của Sinh).
  Code này import `src.*` theo đường dẫn cũ nên **không chạy trực tiếp** từ đây; muốn chạy lại thì checkout `8aa9d31`.
- `processed/` : các CSV kết quả X5 đã commit ở tuần 2 (theo phân khúc, không có client_id).
- `figures/qini.png` : đường Qini X5.
- Dữ liệu X5 gốc vẫn nằm trong `data/raw/` (không commit, không xóa). Các file X5 trung gian chỉ có ở máy
  (`data/processed/features.parquet`, `predictions.csv`, `client_segments.csv`) cũng được giữ nguyên.
