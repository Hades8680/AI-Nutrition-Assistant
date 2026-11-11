"""Bước 2: đo trích xuất, độ chính xác calo và thời gian phân tích.

Gửi HTML đã tải ở bước 1 vào đúng endpoint POST /api/recipes/analyze của
backend (chạy trong tiến trình, DB tạm, Macros-Calculator giả lập), rồi so với
data/reference.json.

Chỉ số đo được:
  - Tỷ lệ trích xuất thành công: có tên món và bóc được >= 90% số nguyên liệu
    so với đáp án.
  - Tỷ lệ nguyên liệu nhận diện được dinh dưỡng (calo > 0).
  - Sai số calo/khẩu phần so với số trang công bố: MAPE (%), trung vị, % món
    sai số <= 20%.
  - Thời gian phản hồi: trung bình, p50, p95.

Chế độ:
  --mode deterministic  (mặc định) chạy như khi không có khóa LLM: tra bảng thực
                        phẩm, nguyên liệu không tra được đi qua bộ ước lượng từ khóa
  --mode ai             dùng khóa GEMINI_API_KEY trong backend/.env cho các nguyên
                        liệu không tra được (tốn quota)

Chạy:  python evaluation/eval_analysis.py [--mode ai] [--repeat 3]
Kết quả: evaluation/results/analysis_<mode>.csv và analysis_<mode>.json
"""
import argparse
import asyncio
import csv
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent / "backend"
DATA = HERE / "data"
RESULTS = HERE / "results"


def percentile(values, p):
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def setup_app(mode: str):
    """Import app với DB tạm và Macros giả lập (không đụng DB thật)."""
    os.chdir(BACKEND)  # để pydantic đọc backend/.env
    tmp = tempfile.mkdtemp(prefix="nutrition_eval_")
    os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tmp, 'eval.db')}"
    if mode == "deterministic":
        os.environ["GEMINI_API_KEY"] = ""
        os.environ["OPENAI_API_KEY"] = ""
    sys.path.insert(0, str(BACKEND))
    sys.path.insert(0, str(BACKEND / "tests"))

    from fastapi.testclient import TestClient
    from app.main import app
    from app.core import macros_auth
    from app.services.macros_calculator.client import macros_calculator_client
    from conftest import FakeMacros  # bản giả lập Macros-Calculator dùng trong test

    fake = FakeMacros()
    FakeMacros.current = fake
    for name in ("verify_token", "get_settings", "get_targets",
                 "update_settings", "save_weight", "create_meal", "get_meals"):
        setattr(macros_calculator_client, name, getattr(fake, name))
    macros_auth.clear_caches()

    from app.services.gemini_nutrition_service import gemini_nutrition_service
    if mode == "deterministic":
        # The service also reads the key straight from backend/.env, so blanking the
        # environment is not enough: make every LLM call behave like "no key".
        async def _no_llm(*a, **k):
            return None
        gemini_nutrition_service._call_gemini_api = _no_llm
        gemini_nutrition_service._call_openai_api = _no_llm
    else:
        # Ghi lại lần gọi LLM có trả kết quả thật hay không (hết quota / lỗi mạng
        # thì service lặng lẽ rơi về heuristic, cần tách riêng khi thống kê).
        for attr in ("_call_gemini_api", "_call_openai_api"):
            original = getattr(gemini_nutrition_service, attr)

            def wrap(fn):
                async def _tracked(*a, **k):
                    result = await fn(*a, **k)
                    if result:
                        AI_CALLS_OK.append(True)
                    return result
                return _tracked
            setattr(gemini_nutrition_service, attr, wrap(original))

    token = fake.create_user("eval@example.com")
    return TestClient(app), {"Authorization": f"Bearer {token}"}


AI_CALLS_OK: list = []


def kcal_stats(rows):
    errors = [r["kcal_error_pct"] for r in rows if "kcal_error_pct" in r]
    return {
        "kcal_pages_with_reference": len(errors),
        "kcal_mape_pct": round(statistics.mean(errors), 1) if errors else None,
        "kcal_median_error_pct": round(statistics.median(errors), 1) if errors else None,
        "kcal_within_20pct": sum(1 for e in errors if e <= 20),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["deterministic", "ai"], default="deterministic")
    ap.add_argument("--repeat", type=int, default=1, help="số lần gọi mỗi món để đo thời gian")
    ap.add_argument("--delay", type=float, default=0, help="nghỉ giữa các lần gọi (giây), tránh vượt quota LLM")
    ap.add_argument("--ids", default="", help="chỉ chạy các id này, cách nhau dấu phẩy")
    args = ap.parse_args()

    refs = json.loads((DATA / "reference.json").read_text(encoding="utf-8"))
    if args.ids:
        wanted = set(args.ids.split(","))
        refs = [r for r in refs if r["id"] in wanted]
    client, headers = setup_app(args.mode)

    rows, latencies = [], []
    for ref in refs:
        page = DATA / "pages" / f"{ref['id']}.html"
        if not page.exists():
            continue
        payload = {"raw_html": page.read_text(encoding="utf-8"), "source_url": ref["url"]}
        resp, times = None, []
        ai_before = len(AI_CALLS_OK)
        for _ in range(max(1, args.repeat)):
            if args.delay:
                time.sleep(args.delay)
            t0 = time.perf_counter()
            resp = client.post("/api/recipes/analyze", json=payload, headers=headers)
            times.append(time.perf_counter() - t0)
        latencies.extend(times)

        row = {"id": ref["id"], "lang": ref["lang"], "url": ref["url"],
               "status": resp.status_code, "latency_s": round(statistics.mean(times), 3),
               "ai_used": len(AI_CALLS_OK) > ai_before}
        if resp.status_code == 200:
            body = resp.json()
            ings = body["nutrition"]["ingredients_detail"]
            found = len(ings)
            recognised = sum(1 for i in ings if (i.get("calories") or 0) > 0)
            exp = ref.get("expected_ingredients")
            kcal = body["nutrition"]["per_serving"]["calories"]
            row.update({
                "name": body["name"],
                "servings": body["servings"],
                "ingredients_found": found,
                "ingredients_expected": exp,
                "ingredients_recognised": recognised,
                "extract_ok": bool(body["name"]) and (exp is None or found >= 0.9 * exp),
                "kcal_per_serving": kcal,
                "ref_kcal": ref.get("ref_calories"),
                "ref_servings": ref.get("ref_servings"),
            })
            if ref.get("ref_calories"):
                row["kcal_error_pct"] = round(abs(kcal - ref["ref_calories"]) / ref["ref_calories"] * 100, 1)
        else:
            row.update({"extract_ok": False, "error": resp.text[:200]})
        rows.append(row)
        print(f"{row['id']:8} {row['status']} ok={row.get('extract_ok')} "
              f"ingr={row.get('ingredients_found')}/{row.get('ingredients_expected')} "
              f"kcal={row.get('kcal_per_serving')} ref={row.get('ref_kcal')} "
              f"err={row.get('kcal_error_pct')}% t={row['latency_s']}s")

    total_found = sum(r.get("ingredients_found", 0) for r in rows)
    total_rec = sum(r.get("ingredients_recognised", 0) for r in rows)
    summary = {
        "mode": args.mode,
        "pages": len(rows),
        "extract_success": sum(1 for r in rows if r.get("extract_ok")),
        "extract_success_pct": round(100 * sum(1 for r in rows if r.get("extract_ok")) / len(rows), 1),
        "ingredient_recognition_pct": round(100 * total_rec / total_found, 1) if total_found else None,
        **kcal_stats(rows),
        "latency_mean_s": round(statistics.mean(latencies), 3),
        "latency_p50_s": round(percentile(latencies, 50), 3),
        "latency_p95_s": round(percentile(latencies, 95), 3),
        "calls": len(latencies),
    }
    if args.mode == "ai":
        ai_rows = [r for r in rows if r.get("ai_used")]
        ai_lat = [r["latency_s"] for r in ai_rows]
        summary["ai_answered_pages"] = len(ai_rows)
        summary["ai_fallback_pages"] = len(rows) - len(ai_rows)
        summary["ai_only"] = {
            **kcal_stats(ai_rows),
            "latency_p50_s": round(percentile(ai_lat, 50), 3) if ai_lat else None,
            "latency_p95_s": round(percentile(ai_lat, 95), 3) if ai_lat else None,
        }

    RESULTS.mkdir(exist_ok=True)
    fields = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(RESULTS / f"analysis_{args.mode}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (RESULTS / f"analysis_{args.mode}.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== TỔNG HỢP ===")
    for k, v in summary.items():
        print(f"{k:28} {v}")


if __name__ == "__main__":
    main()
