"""Đánh giá EXTENSION bằng một lệnh và ghi báo cáo tổng hợp.

Các bước:
  1. node --test extension      -> số test đơn vị đạt / tổng, độ phủ dòng / nhánh / hàm
  2. eval_live.py               -> mở 29 trang thật trên Internet bằng extension thật:
                                   nhận ra công thức, bóc đủ nguyên liệu, tên, khẩu phần,
                                   widget, thời gian quét

Dữ liệu vào: 29 URL trong evaluation/data/recipe_urls.json (trang công thức thật), "đáp án"
trong evaluation/data/reference.json (lấy từ Schema.org của chính trang); test đơn vị dùng dữ
liệu mẫu viết trong extension/tests/*.test.js.

Chạy (đứng ở AI-Nutrition-Assistant/, cần `pip install -r evaluation/requirements-eval.txt`
và `playwright install chromium`):

    python evaluation/run_all.py
    python evaluation/run_all.py --skip-live          # chỉ test đơn vị, không cần Internet
    python evaluation/run_all.py --skip-tests         # chỉ đo trên trang thật
    python evaluation/run_all.py --fetch              # tải lại trang + "đáp án" trước khi đo

Kết quả: evaluation/results/summary.json và evaluation/results/BAO_CAO_TU_DONG.md
(kèm ngày giờ, so với mục tiêu). Với --strict, mã thoát là 1 nếu có tiêu chí không đạt.
Bước nào hỏng thì ghi "chưa đo", không lấy lại số của lần chạy trước.

Không tự chạy được: kiểm thử thủ công trong Chrome (extension/tests/TEST_CASES.md) và đo
thời gian ghi nhật ký với người thật (evaluation/user_timing/).
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = HERE / "results"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}

# Mục tiêu: (khóa, tên, so sánh, ngưỡng)
TARGETS = [
    ("extension_tests", "Test extension đạt 100%", "all_pass", None),
    ("extension_detected_pct", "Extension nhận ra công thức trên trang thật (%)", ">=", 85),
    ("extract_success_pct", "Bóc đủ tên + nguyên liệu trên trang thật (%)", ">=", 85),
    ("stable_pct", "Ổn định: 3 lần quét cho cùng kết quả (%)", ">=", 100),
    ("extension_errors_total", "Lỗi JavaScript phát sinh từ extension (số lỗi)", "<=", 0),
    ("dom_only_extract_success_pct", "Bóc đủ nguyên liệu khi gỡ Schema.org, chỉ đọc DOM (%)", ">=", 85),
]


def run(cmd, cwd, timeout=1800):
    print(f"\n$ {' '.join(map(str, cmd))}   (trong {cwd})", flush=True)
    p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    print(out[-1500:] if len(out) > 1500 else out)
    return p.returncode, out


def step_node():
    code, out = run(["node", "--test", "--experimental-test-coverage", *[str(p.relative_to(ROOT / "extension")) for p in
                                         sorted((ROOT / "extension" / "tests").glob("*.test.js"))]],
                    ROOT / "extension")
    g = lambda k: int((re.search(rf"ℹ {k} (\d+)", out) or [0, 0])[1])
    cov = re.search(r"all files\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)", out)
    res = {"passed": g("pass"), "failed": g("fail"), "total": g("tests"), "ok": code == 0 and g("pass") > 0}
    if cov:
        res.update({"coverage_line_pct": float(cov[1]), "coverage_branch_pct": float(cov[2]), "coverage_funcs_pct": float(cov[3])})
    return res


def step_script(name, extra=()):
    code, out = run([sys.executable, str(HERE / name), *extra], ROOT)
    return {"ok": code == 0}


def load(name):
    f = RESULTS / name
    return json.loads(f.read_text(encoding="utf-8"))["summary"] if f.exists() else None


def verdict(kind, value, thr):
    if value is None:
        return "chưa đo"
    if kind == "all_pass":
        return "đạt" if value["ok"] else "KHÔNG đạt"
    return "đạt" if (value >= thr if kind == ">=" else value <= thr) else "KHÔNG đạt"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--skip-live", action="store_true")
    ap.add_argument("--fetch", action="store_true", help="tải lại trang và đáp án (cần Internet)")
    ap.add_argument("--strict", action="store_true", help="thoát mã 1 nếu có tiêu chí không đạt")
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)
    res = {"run_at": dt.datetime.now().isoformat(timespec="seconds"), "steps": {}}

    if not args.skip_tests:
        res["extension_tests"] = step_node()
    if args.fetch:
        res["steps"]["fetch_pages"] = step_script("fetch_pages.py")
    if not args.skip_live:
        # Xóa kết quả cũ trước khi chạy: bước hỏng thì ghi "chưa đo" chứ không lấy lại số cũ.
        (RESULTS / "live_extension.json").unlink(missing_ok=True)
        res["steps"]["eval_live"] = step_script("eval_live.py")
        res["live"] = load("live_extension.json")

    live = res.get("live") or {}
    values = {
        "extension_tests": res.get("extension_tests"),
        "extension_detected_pct": live.get("extension_detected_pct"),
        "extract_success_pct": live.get("extract_success_pct"),
        "stable_pct": live.get("stable_pct"),
        "extension_errors_total": live.get("extension_errors_total"),
        "dom_only_extract_success_pct": live.get("dom_only_extract_success_pct"),
    }
    rows, failed = [], False
    for key, label, kind, thr in TARGETS:
        v = values[key]
        d = verdict(kind, v, thr)
        failed |= d == "KHÔNG đạt"
        shown = (f"{v['passed']}/{v['total']}" if isinstance(v, dict) else "—" if v is None else v)
        rows.append(f"| {label} | {'100%' if kind == 'all_pass' else f'{kind} {thr}'} | {shown} | {d} |")
    res["verdicts"] = {k: verdict(kd, values[k], t) for k, _, kd, t in TARGETS}
    (RESULTS / "summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    def block(title, s):
        if not s:
            return ""
        return f"\n### {title}\n\n```\n" + "\n".join(f"{k:28} {v}" for k, v in s.items() if v is not None) + "\n```\n"

    md = (f"# Báo cáo đánh giá extension (tự động)\n\nChạy lúc {res['run_at']}. Tạo bởi `evaluation/run_all.py`.\n\n"
          "| Tiêu chí | Mục tiêu | Kết quả | Đánh giá |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"
          + block("Độ phủ của test đơn vị (chỉ các module trong src/shared)",
                  {k: v for k, v in (res.get("extension_tests") or {}).items() if k.startswith("coverage_")})
          + block("Trang thật + extension thật (eval_live.py)", res.get("live"))
          + "\nKhông tự đo được: test thủ công trong Chrome (`extension/tests/TEST_CASES.md`) và thời gian "
            "ghi nhật ký với người thật (`evaluation/user_timing/`).\n")
    (RESULTS / "BAO_CAO_TU_DONG.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    print(f"Đã ghi {RESULTS / 'summary.json'} và {RESULTS / 'BAO_CAO_TU_DONG.md'}")
    if args.strict and failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
