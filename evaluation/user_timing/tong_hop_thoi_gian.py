"""Tổng hợp file ket_qua_do_thoi_gian.csv: thời gian TB mỗi cách và % tiết kiệm.

Cột `cach`: A = làm tay, B = extension.
Chạy:  python evaluation/user_timing/tong_hop_thoi_gian.py
"""
import csv
import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
path = Path(__file__).with_name("ket_qua_do_thoi_gian.csv")
rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
if not rows:
    sys.exit("Chưa có dữ liệu trong ket_qua_do_thoi_gian.csv")

by = {}
for r in rows:
    by.setdefault(r["cach"].strip().upper(), []).append(r)

for cach, items in sorted(by.items()):
    t = [float(r["thoi_gian_giay"]) for r in items]
    n = [float(r["so_thao_tac"]) for r in items if r.get("so_thao_tac")]
    print(f"Cách {cach}: {len(t)} lần đo | TB {statistics.mean(t):.0f} s | trung vị {statistics.median(t):.0f} s"
          + (f" | TB {statistics.mean(n):.0f} thao tác" if n else ""))

if "A" in by and "B" in by:
    a = statistics.mean(float(r["thoi_gian_giay"]) for r in by["A"])
    b = statistics.mean(float(r["thoi_gian_giay"]) for r in by["B"])
    print(f"\nExtension nhanh hơn làm tay: {100 * (a - b) / a:.0f}% (≈ {a / b:.1f} lần)")
