"""Chạy lại toàn bộ luồng tuần 3 từ dữ liệu gốc Dunnhumby đến bảng phân bổ, theo thứ tự.

Chạy từ gốc repo:  python -m src.run_all            (~2 phút)
                   python -m src.run_all --tu 5     (bắt đầu từ bước 5, khi đã có kết quả các bước trước)

Mỗi bước chạy trong một tiến trình Python riêng (giống gõ tay từng lệnh), dừng ngay nếu một bước lỗi.
"""
import argparse
import subprocess
import sys
import time

from src.paths import ROOT

BUOC = [
    ("src.model_driven.rfm", ["--validate"], "Bước 5: RFM, mức ưu đãi, gói theo hạng, kiểm chứng"),
    ("src.data_driven.features", [], "Bước 2 (phần A): đặc trưng hộ-chiến dịch + RFM tại START_DAY"),
    ("src.data_driven.run", [], "Bước 3-4 (phần A): X-learner / DR-learner, Qini, uplift từng hộ"),
    ("src.model_driven.alternatives", [], "Bước 6: phương án = từng hộ"),
    ("src.model_driven.rank_households", [], "Bước 7: PROMETHEE I/II/III"),
    ("src.model_driven.allocate", [], "Bước 8: quy hoạch tuyến tính"),
    ("src.model_driven.sensitivity", [], "Bước 9: độ nhạy"),
    ("src.model_driven.bao_cao_rfm", [], "Sinh docs/rfm_ket_qua.md"),
    ("src.model_driven.app_data", [], "Xuất dữ liệu cho giao diện (data/processed/app/)"),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tu", type=int, default=1, help="bắt đầu từ bước thứ mấy trong danh sách (1..%d)" % len(BUOC))
    a = ap.parse_args()
    t0 = time.time()
    for i, (mod, args, mo_ta) in enumerate(BUOC, 1):
        if i < a.tu:
            continue
        print(f"\n{'=' * 100}\n[{i}/{len(BUOC)}] {mo_ta}\n    python -m {mod} {' '.join(args)}\n{'=' * 100}", flush=True)
        t = time.time()
        kq = subprocess.run([sys.executable, "-m", mod, *args], cwd=ROOT)
        if kq.returncode != 0:
            print(f"\nDỪNG: bước {i} ({mod}) lỗi, mã {kq.returncode}")
            sys.exit(kq.returncode)
        print(f"--> xong sau {time.time() - t:.0f} giây", flush=True)
    print(f"\nHoàn tất toàn bộ luồng sau {time.time() - t0:.0f} giây.")


if __name__ == "__main__":
    main()
